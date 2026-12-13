"""Conservative static evidence checks. Uploaded code is never executed."""
import ast
import re


def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = dotted(node.value)
        if prefix:
            return f"{prefix}.{node.attr}"
    return ""


def python_signals(source):
    """Return import lines, reference symbols, and corroborated implementation symbols."""
    try:
        root = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return set(), {}, {}

    imports, aliases, references, implementations = set(), {}, {}, {}
    nodes = list(ast.walk(root))
    rebound = {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))}
    rebound.update(n.arg for n in nodes if isinstance(n, ast.arg))
    rebound.update(n.name for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
    rebound.update(n.name for n in nodes if isinstance(n, ast.ExceptHandler) and n.name)
    rebound.update(alias.asname or alias.name.split(".")[0] for n in nodes
                   if isinstance(n, (ast.Import, ast.ImportFrom)) and n not in root.body
                   for alias in n.names)
    for node in root.body:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        for alias in node.names:
            if isinstance(node, ast.ImportFrom):
                if node.level or not node.module or alias.name == "*":
                    continue
                target = f"{node.module}.{alias.name}"
                bound = alias.asname or alias.name
            else:
                bound = alias.asname or alias.name.split(".")[0]
                target = alias.name if alias.asname else bound
            imports.update(range(node.lineno, node.end_lineno+1))
            references.setdefault(node.lineno, set()).add(target)
            if bound not in rebound:
                aliases[bound] = target if bound not in aliases else ""

    def resolved(node):
        name = dotted(node)
        head, _, tail = name.partition(".")
        module = aliases.get(head)
        return (module + "." + tail).rstrip(".") if module else ""

    def calls(node):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.Raise, ast.Assert)):
            return
        if isinstance(node, ast.If):
            if isinstance(node.test, ast.Constant):
                branch = node.body if node.test.value else node.orelse
                for child in branch:
                    yield from calls(child)
                return
            if dotted(node.test) in {"TYPE_CHECKING", "typing.TYPE_CHECKING"}:
                return
        if isinstance(node, ast.Call):
            yield node
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef)):
            for child in node.body:
                yield from calls(child)
                if isinstance(child, (ast.Return, ast.Raise)):
                    break
            return
        for child in ast.iter_child_nodes(node):
            yield from calls(child)

    route_builders = set()
    for node in root.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            if resolved(node.value.func) == "fastapi.FastAPI":
                route_builders.update(t.id for t in node.targets if isinstance(t, ast.Name))
    routes = set()
    for node in root.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        has_result = any(isinstance(n, ast.Return) and n.value is not None and
                         not (isinstance(n.value, ast.Constant) and n.value.value in (None, Ellipsis))
                         for n in ast.walk(node) if n is not node)
        stub = any(isinstance(n, ast.Raise) and
                   dotted(n.exc.func if isinstance(n.exc, ast.Call) else n.exc) == "NotImplementedError"
                   for n in ast.walk(node))
        if has_result and not stub:
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call):
                    obj, _, method = dotted(decorator.func).partition(".")
                    if obj in route_builders and method in {"get", "post", "put", "delete", "patch"}:
                        routes.add(node.lineno)
    for node in calls(root):
        path = resolved(node.func)
        if path:
            if (path == "fastapi.FastAPI" and not routes) or (
                path != "fastapi.FastAPI" and path.rsplit(".",1)[-1][:1].isupper()
            ):
                references.setdefault(node.lineno, set()).add(path)
            else:
                implementations.setdefault(node.lineno, set()).add(path)
    for line in routes:
        implementations.setdefault(line, set()).add("fastapi.FastAPI")
    return imports, references, implementations


def symbol_matches(claim, symbols):
    normalize = lambda text: re.sub(r"[^\w]", "", text.casefold().replace("_", ""))
    key = normalize(claim)
    return bool(key) and any(key == normalize(part) for symbol in symbols for part in symbol.split("."))
