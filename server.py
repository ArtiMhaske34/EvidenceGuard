"""HTTP boundary and local feedback storage."""
import base64
import hashlib
import time
from collections import Counter
from threading import Lock, BoundedSemaphore
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from documents import MAX_FILE, MAX_TEXT, extract
from evidenceguard import configured_model, analyze, evidence_profile
from hybrid import hybrid as verify
from recruitment import DEFAULT_EVIDENCE_WEIGHT, DEMO, DEMO_JOB, Profile, rank_profiles, synthetic_opportunities


ROOT = Path(__file__).parent
app = FastAPI(title="EvidenceGuard", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
SIGNING_KEY = secrets.token_bytes(32)


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class Confirmation(Model):
    category: Literal["project", "academic-project", "personal-project", "industry-project",
                      "employment", "internship", "learning", "none", "unsure"]
    example: str = Field(min_length=1, max_length=600, pattern=r"\S")


class CandidateEvidence(Model):
    resume: str = Field(min_length=1, max_length=MAX_TEXT, pattern=r"\S")
    confirmed: list[Confirmation] = Field(default_factory=list, max_length=12)
    extraction_token: str = Field(default="", max_length=200_000)


class Inputs(CandidateEvidence):
    job: str = Field(min_length=1, max_length=12_000, pattern=r"\S")


class Review(Inputs):
    draft: str = Field(min_length=1, max_length=1000, pattern=r"\S")
    source_id: str = Field(pattern=r"^[EC]\d{1,5}$")
    allow_model: bool = False


class OpportunityRequest(CandidateEvidence):
    mode: Literal["Remote", "Hybrid", "On-site"] | None = None
    stage: Literal["Startup", "Scale-up", "Enterprise"] | None = None
    location: Literal["Pune", "Mumbai", "Bengaluru"] | None = None
    skipped: list[Literal["mode", "stage", "location"]] = Field(default_factory=list, max_length=3)
    expanded: bool = False
    strategy: Literal["adaptive","fixed"] = "adaptive"


class Conditions(Model):
    years: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    budget: float | None = Field(default=None, ge=0, le=1e12, allow_inf_nan=False)


class RoleConditions(Conditions):
    mode: str = Field(default="", max_length=60)
    location: str = Field(default="", max_length=60)
    stage: str = Field(default="", max_length=60)


class PersonConditions(Conditions):
    exclusions: str = Field(default="", max_length=500)


class RecruiterCandidate(CandidateEvidence):
    conditions: PersonConditions = Field(default_factory=PersonConditions)
    qualification: str = Field(default="", max_length=100)
    artifact: str = Field(default="", max_length=12000)
    samples: list[str] = Field(default_factory=list, max_length=3)
    id: str = Field(min_length=1, max_length=40, pattern=r"\S")


class RecruiterRequest(Model):
    context: str = Field(default="", max_length=2000)
    role: RoleConditions = Field(default_factory=RoleConditions)
    prioritize: bool = False
    qualification: str = Field(default="", max_length=100)
    alternative: str = Field(default="", max_length=100)
    job: str = Field(min_length=1, max_length=12_000, pattern=r"\S")
    candidates: list[RecruiterCandidate] = Field(min_length=1, max_length=12)
    method: Literal["lexical", "semantic", "hybrid", "evidence"] = "evidence"
    evidence_weight: float = Field(default=DEFAULT_EVIDENCE_WEIGHT, ge=0, le=1)


class Approval(Model):
    review: Review
    token: str = Field(pattern=r"^[0-9a-f]{64}$")


class Feedback(Model):
    session: str = Field(pattern=r"^[0-9a-f-]{36}$")
    suggestion: str = Field(pattern=r"^[EC]\d{1,5}$")
    useful: bool
    reason: Literal["", "incorrect", "missing context", "irrelevant", "unclear", "formatting", "other"] = ""
    comment: str = Field(default="", max_length=280)
    verdict: Literal["SUPPORTED", "CONTRADICTED", "INSUFFICIENT EVIDENCE", "UNCERTAIN"]
    correction_status: Literal["unreviewed", "approved", "rejected"]
    mode: Literal["rules", "model"]
    consent: Literal[True]


METRICS = Counter()
METRICS_LOCK = Lock()
HEAVY_REQUESTS = BoundedSemaphore(4)


def access_denied(request):
    roles = ("candidate", "recruiter", "admin")
    passwords = {name: os.getenv("EVIDENCEGUARD_" + name.upper() + "_PASSWORD") for name in roles}
    if not any(passwords.values()):
        return None  # Existing single-user loopback mode
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    try:
        name, _, supplied = base64.b64decode(token, validate=True).decode().partition(":")
    except (UnicodeError, ValueError):
        name, supplied = "", ""
    secret = passwords.get(name)
    if scheme.lower() != "basic" or not secret or not secrets.compare_digest(secret.encode(), supplied.encode()):
        return JSONResponse({"detail": "Local sign-in required."}, 401,
                            headers={"WWW-Authenticate": 'Basic realm="EvidenceGuard"'})
    path = request.url.path
    if name != "admin" and (path.startswith(("/api/developer", "/developer", "/static/developer"))
                            or (path.startswith(("/api/recruiter", "/recruiter", "/static/recruiter"))
                                and name != "recruiter" and path != "/api/recruiter/experiment")):
        return JSONResponse({"detail": "This role cannot access that workspace."}, 403)
    return None


@app.get("/api/developer/metrics")
def local_metrics():
    with METRICS_LOCK:
        return dict(METRICS)


@app.middleware("http")
async def local_requests(request: Request, call_next):
    host = request.headers.get("host", "").split(":")[0]
    origin = request.headers.get("origin")
    if host not in {"localhost", "127.0.0.1", "testserver"} or (
        origin and origin not in {f"http://{request.headers.get('host')}", f"https://{request.headers.get('host')}"}
    ):
        return JSONResponse({"detail": "Use the local application address."}, status_code=403)
    denied = access_denied(request)
    if denied is not None:
        return denied
    if request.method in {"POST", "PUT", "PATCH"} and "content-length" not in request.headers:
        return JSONResponse({"detail": "Content length required."}, status_code=411)
    length = request.headers.get("content-length", "0")
    if len(length) > 12 or not length.isdecimal() or int(length) > MAX_FILE + 65536:
        return JSONResponse({"detail": "Request is too large."}, status_code=413)
    started = time.perf_counter()
    heavy = request.url.path.rstrip("/") in {"/api/extract", "/api/verify", "/api/recruiter/rank", "/api/opportunities"}
    if heavy and not HEAVY_REQUESTS.acquire(blocking=False):
        with METRICS_LOCK:
            METRICS["busy"] += 1
        return JSONResponse({"detail": "Server busy. Try again shortly."},429,headers={"Retry-After":"2"})
    try:
        response = await call_next(request)
    finally:
        if heavy:
            HEAVY_REQUESTS.release()
    with METRICS_LOCK:
        METRICS["requests"] += 1
        METRICS[f"http_{response.status_code}"] += 1
        METRICS["total_ms"] += round(1000 * (time.perf_counter()-started), 2)
    response.headers.update({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                             "Content-Security-Policy": "default-src 'self'; object-src 'none'; frame-ancestors 'none'"})
    return response


def signature(text):
    return hmac.new(SIGNING_KEY, text.encode(), hashlib.sha256).hexdigest()


def signed_references(inputs):
    token = inputs.extraction_token
    if not token:
        return {}
    digest, _, payload = token.partition(".")
    if not digest.isascii() or not hmac.compare_digest(digest, signature(inputs.resume + "\0" + payload)):
        return {}
    return json.loads(payload)


def evidence_args(inputs):
    return [item.model_dump() for item in inputs.confirmed], signed_references(inputs)


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/overview")
def overview():
    return FileResponse(ROOT / "static/overview.html")


@app.get("/api/lab/recruitment/{report}")
def recruitment_report(report: Literal["catalog", "onnx", "workflow"]):
    paths = {"catalog": "beyondmatch/data/expanded/experiment.json",
             "onnx": "evaluation/unified-ranking-onnx.json",
             "workflow": "evaluation/workflow.json"}
    return FileResponse(ROOT / paths[report], media_type="application/json")


@app.get("/api/lab/validation/{name}")
def validation_report(name: Literal["v5", "ocr-v5", "ranking-v5", "heldout.baseline.v1", "heldout.results",
                                    "verifier-stress-3", "gemini-flash-lite", "context-ranking", "verifier-stress-4", "image-ocr", "scale", "scale-augmented", "scan-results", "scan-tesseract",
                                    "reliability-v3", "preference-stress", "load-local"]):
    return FileResponse(ROOT / "evaluation" / (name + ".json"), media_type="application/json")


@app.get("/developer")
def developer():
    return FileResponse(ROOT / "static" / "developer.html")


@app.get("/lab")
def engineering_lab():
    return FileResponse(ROOT / "static" / "lab.html")


@app.get("/recruiter")
def recruiter_studio():
    return FileResponse(ROOT / "static" / "recruiter.html")


@app.get("/api/recruiter/demo")
def recruiter_demo():
    candidates = [dict(row) for row in DEMO]
    candidates[0].update(qualification="Computer Science", artifact="from fastapi import FastAPI")
    candidates[1].update(qualification="Information Technology", artifact=(
        'from fastapi import FastAPI\napp = FastAPI()\n@app.get("/")\ndef index():\n    return {"ok": True}'
    ))
    return {"job": DEMO_JOB + "\nFastAPI", "candidates": candidates,
            "qualification": "Computer Science", "alternative": "Information Technology"}


@app.post("/api/recruiter/rank")
def recruiter_rank(inputs: RecruiterRequest):
    if len({candidate.id for candidate in inputs.candidates}) != len(inputs.candidates):
        raise HTTPException(422, "Candidate labels must be unique.")
    profiles = []
    for candidate in inputs.candidates:
        confirmed, references = evidence_args(candidate)
        artifacts = {"sample.py": candidate.artifact} if candidate.artifact.strip() else {}
        for i, sample in enumerate(candidate.samples, 1):
            if len(sample) > 12000:
                raise HTTPException(422, "Each code example is limited to 12,000 characters.")
            artifacts[f"attachment-{i}.py"] = sample
        exclusions = [part.strip().casefold() for part in candidate.conditions.exclusions.split(",") if part.strip()]
        conditions = candidate.conditions.model_dump(exclude={"exclusions"})
        conditions.update(dict.fromkeys(("mode","location","stage"), exclusions or None))
        profiles.append(Profile(candidate.id, candidate.resume, tuple(confirmed), references,
                                candidate.qualification, artifacts, conditions))
    try:
        return rank_profiles(inputs.job, profiles, inputs.method, inputs.evidence_weight,
                             inputs.qualification, inputs.alternative,
                             context=inputs.context.strip(), prioritize=inputs.prioritize,
                             role={k: v.strip().casefold() if isinstance(v,str) else v
                                   for k,v in inputs.role.model_dump().items()
                                   if not isinstance(v,str) or v.strip()})
    except RecursionError as error:
        raise HTTPException(422, "Simplify deeply nested Python examples.") from error


@app.get("/api/recruiter/experiment")
def recruiter_experiment():
    return FileResponse(ROOT / "evaluation" / "unified-ranking.json", media_type="application/json")


@app.get("/api/lab/results")
def lab_results():
    result = ROOT / "evaluation" / "lab.results.json"
    if not result.is_file():
        return {"experiments": []}
    return FileResponse(result, media_type="application/json")


@app.post("/api/extract")
def extract_resume(file: UploadFile = File(), kind: Literal["resume", "job"] = "resume"):
    try:
        filename = file.filename or ""
        data = file.file.read(MAX_FILE + 1)
        if kind == "job" and filename.casefold().endswith(".txt"):
            if len(data) > MAX_FILE:
                raise ValueError("Choose a text file no larger than 4 MiB.")
            text = data.decode("utf-8-sig")
            if "\x00" in text:
                raise ValueError("Save the job description as UTF-8 text.")
            result = {"text": text, "warnings": []}
        else:
            result = extract(filename, data)
        if kind == "job":
            if not result["text"].strip() or len(result["text"]) > 12_000:
                raise ValueError("The job description must contain between 1 and 12,000 characters.")
            return {"text": result["text"], "warnings": result["warnings"]}
        payload = json.dumps(result["references"], separators=(",", ":"))
        result["token"] = signature(result["text"] + "\0" + payload) + "." + payload
        return result
    except UnicodeDecodeError as error:
        raise HTTPException(422, "Save the job description as UTF-8 text.") from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except Exception as error:
        raise HTTPException(422, "The document could not be read. Try exporting it again.") from error
    finally:
        file.file.close()


@app.post("/api/analyze")
def analyze_resume(inputs: Inputs):
    return analyze(inputs.resume, inputs.job, *evidence_args(inputs))


@app.post("/api/opportunities")
def candidate_opportunities(inputs: OpportunityRequest):
    confirmed, references = evidence_args(inputs)
    return synthetic_opportunities(Profile("candidate", inputs.resume, tuple(confirmed), references),
                                   inputs.model_dump(include={"mode", "stage", "location"}),
                                   inputs.skipped, inputs.expanded, strategy=inputs.strategy)


@app.post("/api/verify")
def verify_rewrite(review: Review):
    result = verify(review.draft, evidence_profile(review.resume, *evidence_args(review)),
                    review.source_id, review.allow_model)
    if result["verdict"] == "SUPPORTED":
        result["approval_token"] = signature(review.model_dump_json())
    with METRICS_LOCK:
        METRICS["verification_" + result["mode"]] += 1
        if result["mode"] == "model" and result["verdict"] == "UNCERTAIN":
            METRICS["model_review_required"] += 1
    return result


@app.post("/api/approve")
def approve_rewrite(approval: Approval):
    if not hmac.compare_digest(approval.token, signature(approval.review.model_dump_json())):
        raise HTTPException(409, "Verify the current inputs and draft before approval.")
    return {"text": approval.review.draft}


def feedback_db():
    db = sqlite3.connect(os.getenv("EVIDENCEGUARD_DB", str(ROOT / "feedback.sqlite3")))
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY, session TEXT, suggestion TEXT, useful INTEGER,
        reason TEXT, comment TEXT, verdict TEXT, correction TEXT, prompt TEXT,
        model TEXT, confirmed INTEGER DEFAULT 0, timestamp TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    days = os.getenv("EVIDENCEGUARD_RETENTION_DAYS")
    if days:
        if not days.isdecimal() or not 1 <= int(days) <= 3650:
            db.close()
            raise HTTPException(503, "Invalid feedback retention setting.")
        db.execute("DELETE FROM feedback WHERE timestamp < datetime('now', ?)", (f"-{int(days)} days",))
        db.commit()
    return db


@app.post("/api/feedback", status_code=201)
def add_feedback(item: Feedback):
    from evidenceguard import PROMPT_VERSION

    model = configured_model() if item.mode == "model" else "local"
    with closing(feedback_db()) as db, db:
        db.execute("""INSERT INTO feedback
            (session,suggestion,useful,reason,comment,verdict,correction,prompt,model)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (item.session, item.suggestion, item.useful, item.reason, item.comment, item.verdict,
             item.correction_status, PROMPT_VERSION, model))
    return {"saved": True}


@app.delete("/api/feedback/{session}")
def delete_feedback(session: str):
    with closing(feedback_db()) as db, db:
        count = db.execute("DELETE FROM feedback WHERE session=?", (session,)).rowcount
    return {"deleted": count}


@app.get("/api/developer/feedback")
def list_feedback():
    with closing(feedback_db()) as db:
        groups = list(db.execute("SELECT reason, COUNT(*) AS count FROM feedback WHERE useful=0 GROUP BY reason"))
        reports = list(db.execute("""SELECT id, suggestion, reason, comment, verdict, correction,
                                    prompt, model, confirmed, timestamp FROM feedback
                                    WHERE useful=0 ORDER BY id DESC LIMIT 100"""))
    return {"groups": [dict(row) for row in groups], "reports": [dict(row) for row in reports]}


@app.post("/api/developer/feedback/{report_id}/confirm")
def confirm_feedback(report_id: int):
    with closing(feedback_db()) as db, db:
        if not db.execute("UPDATE feedback SET confirmed=1 WHERE id=? AND useful=0", (report_id,)).rowcount:
            raise HTTPException(404, "Feedback was not found.")
    return {"confirmed": True}


@app.post("/api/developer/feedback/{report_id}/dismiss")
def dismiss_feedback(report_id: int):
    with closing(feedback_db()) as db, db:
        if not db.execute("UPDATE feedback SET confirmed=-1 WHERE id=? AND useful=0", (report_id,)).rowcount:
            raise HTTPException(404, "Feedback was not found.")
    return {"dismissed": True}
