"""Optional, bounded recheck of the seven unresolved synthetic pilot cases."""
import json
import os
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from evaluate import run
from evidenceguard import configured_model, gemini_claim_response
from fixed_draft_gemini import compare

PENDING = ("H03","H05","H06","H08","H19","H22","H29")


def recheck(model, provider=gemini_claim_response, pause=sleep):
    cases = {row["id"]:row for row in run("heldout")["cases"]}
    rows = []
    failures = 0
    for key in PENDING:
        error = None

        def call(*args, **kwargs):
            nonlocal error
            try:
                return provider(*args, **kwargs)
            except HTTPError as exc:
                error = exc.code
                raise

        trial = compare([cases[key]],model,call)
        arms = trial["arms"]
        response = arms["gemini"][0]["provider"]
        rows.append(dict(id=key,expected=cases[key]["expected"],status=response["status"],
                         error=error or response.get("error"),tokens=trial["summary"]["gemini"]["provider_tokens"],
                         latency_ms=arms["gemini"][0]["latency_ms"],
                         **{name:items[0]["actual"] for name,items in arms.items()}))
        failures = failures+1 if response["status"]!="validated" else 0
        if error in (400,401,403,404,429) or failures >= 2:
            break
        if key != PENDING[-1]:
            pause(5)
    return dict(model=model, trials=rows,unattempted=list(PENDING[len(rows):]))


if __name__ == "__main__":
    if not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("Set credentials for this optional live run.")
    os.environ["EVIDENCEGUARD_RETRIES"]="0"
    report = recheck(configured_model())
    Path("evaluation/live-recheck.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print([(row["id"],row["status"],row["error"]) for row in report["trials"]])
