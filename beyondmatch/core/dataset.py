"""Reproducible synthetic fixtures and external record validation."""
from dataclasses import asdict, fields
import csv
import io
import json
import math

from core.matching import Candidate, Job

DOMAINS = (
    ("Applied AI Engineer", "python,rag,fastapi", "Build grounded document assistants and serve retrieval endpoints"),
    ("Analytics Engineer", "sql,dbt,pandas", "Transform warehouse data into trustworthy metrics"),
    ("Platform Engineer", "linux,docker,terraform", "Automate container infrastructure and deployment"),
    ("Frontend Engineer", "typescript,react,css", "Build accessible browser experiences and design systems"),
    ("Test Engineer", "python,pytest,playwright", "Automate regression tests and release checks"),
    ("Data Engineer", "python,sql,spark", "Maintain batch pipelines and partitioned data"),
)
MODES = ("Remote", "Hybrid", "On-site")
LOCATIONS = ("Pune", "Mumbai", "Bengaluru")
STAGES = ("Startup", "Scale-up", "Enterprise")
VERSION = "synthetic-1"


def demo():
    candidates, jobs = [], []
    for domain, (title, skills, description) in enumerate(DOMAINS):
        essential = tuple(skills.split(","))
        preferred = ("git", "documentation")
        for level in range(5):
            index = domain*5 + level
            toolkit = essential + (preferred if level in (0, 1, 3) else ())
            if level == 4:
                toolkit = (essential[0], "excel")
            candidates.append(Candidate(
                f"C{index+1:02}", ("Mira Rao", "Kabir Sen", "Tara Das", "Noor Shah", "Dev Iyer")[level]
                + ("" if domain == 0 else f" · {title}"),
                description if level != 4 else f"Coordinated teams who {description.lower()}",
                toolkit, "Electronics" if level == 1 else "Computer Science",
                (3, 0, 4, 2, 5)[level], (1, 2.5, 0, 1, 0)[level],
                (2021, 2025, 2018, None, 2019)[level],
                (9, 8, 14, None, 7)[level], LOCATIONS[level % 3] if level != 3 else None,
                MODES[level % 3] if level != 3 else None, STAGES[(level+domain) % 3] if level != 1 else None,
                f"Grow into {title.lower()} work", "Technical writing",
            ))
            jobs.append(Job(f"J{index+1:02}", title + ("", " · Product", " · Platform",
                            " · Delivery", " · Studio")[level], description, essential, preferred,
                            ("Computer Science",), (2, 1, 3, 2, 1)[level], (10, 12, 15, 9, 11)[level],
                            LOCATIONS[level % 3], MODES[level % 3], STAGES[(level+domain) % 3],
                            flexible=("budget", "equivalents", "projects")))
    return candidates, jobs


def import_records(raw, extension, schema):
    if len(raw) > 2_000_000:
        raise ValueError("Dataset limit is 2 MB.")
    text = raw.decode("utf-8-sig")
    rows = json.loads(text) if extension == "json" else list(csv.DictReader(io.StringIO(text)))
    if not isinstance(rows, list) or len(rows) > 500:
        raise ValueError("Expected a list of up to 500 records.")
    records = []
    ids = set()
    tuples = {"skills", "essentials", "preferred", "degrees", "equivalents", "flexible", "evidence", "dealbreakers"}
    numbers = {"years", "project_years", "graduation", "salary", "budget"}
    allowed = {field.name for field in fields(schema)}
    for index, row in enumerate(rows, 1):
        try:
            if not isinstance(row, dict) or set(row) - allowed:
                raise ValueError("Record contains unsupported fields.")
            values = dict(row)
            for key in tuples & values.keys():
                raw_value = values[key]
                values[key] = tuple(item.strip() for item in
                                    (raw_value.split("|") if isinstance(raw_value, str) else raw_value)
                                    if item.strip())
                if key in {"skills", "essentials", "preferred", "evidence"}:
                    values[key] = tuple(item.casefold() for item in values[key])
            for key in numbers & values.keys():
                value = values[key]
                values[key] = float(value) if value not in ("", None) else None
                if values[key] is not None and (not math.isfinite(values[key]) or values[key] < 0):
                    raise ValueError(f"{key} must be finite and nonnegative.")
                if key == "graduation" and values[key] is not None:
                    if values[key] % 1 or not 1900 <= values[key] <= 2200:
                        raise ValueError("Enter a valid graduation year.")
                    values[key] = int(values[key])
                if values[key] is None and key in {"years", "project_years", "budget"}:
                    raise ValueError(f"{key} is required.")
            if "projects" in values and isinstance(values["projects"], str):
                if values["projects"].lower() not in {"true", "false", ""}:
                    raise ValueError("projects must be true or false.")
                values["projects"] = values["projects"].lower() == "true"
            for field in allowed - tuples - numbers - {"projects"}:
                if field in values and values[field] is not None and not isinstance(values[field], str):
                    raise ValueError(f"{field} must be text.")
                if field in {"mode", "stage", "location"} and schema is Candidate:
                    values[field] = values.get(field) or None
            record = schema(**values)
            if not isinstance(record.id, str) or not record.id.strip() or record.id in ids:
                raise ValueError("IDs must be nonempty and unique.")
            if not isinstance(record.description, str) or not isinstance(
                record.name if schema is Candidate else record.title, str
            ):
                raise ValueError("Description and name/title must be text.")
            ids.add(record.id)
            records.append(record)
        except (TypeError, ValueError, AttributeError) as error:
            raise ValueError(f"Row {index}: {error}") from error
    return records


def export_records(records):
    return json.dumps([asdict(record) for record in records], indent=2)

