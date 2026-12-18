"""Compare model routing on fixed, labelled synthetic drafts."""
import argparse
import json
import math
import os
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, TypeAdapter

from evaluate import ROOT, metrics, run
from evidenceguard import (PROMPT_VERSION, configured_model, evidence_profile, gemini_claim_response,
                           validate_claims, verify)


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str
    evidence_id: str
    quote: str
    verdict: Literal["SUPPORTED", "CONTRADICTED", "INSUFFICIENT EVIDENCE", "UNCERTAIN"]
    reason: str
    risk: str
    correction: str


CLAIMS = TypeAdapter(list[Claim])
STRATEGIES = ("always-strong", "always-light", "adaptive")


def model_verdict(draft, source, model, provider, calls):
    record = dict(requested_model=model, status="failed")
    calls.append(record)
    try:
        raw, usage, version = provider(draft, [
            {"id": source.id, "quote": source.quote, "category": source.category}
        ], model=model)
        record.update(usage=usage, reported_version=version)
        claims = [claim.model_dump() for claim in CLAIMS.validate_python(raw)]
        claims = validate_claims(claims, draft, {source.id: source})
        record.update(status="validated", claims=claims)
        return next((verdict for verdict in ("CONTRADICTED", "INSUFFICIENT EVIDENCE", "UNCERTAIN")
                     if any(claim["verdict"] == verdict for claim in claims)), "SUPPORTED")
    except (ValueError, OSError, KeyError, IndexError, TypeError) as exc:
        record["error"] = type(exc).__name__
        return "UNCERTAIN"


def route_case(case, strategy, light, strong, provider=gemini_claim_response):
    if strategy not in STRATEGIES:
        raise ValueError("Unknown routing strategy.")
    started = time.perf_counter()
    evidence = evidence_profile("Projects\n" + case["source"])
    draft = case["draft"]
    calls = []
    local = verify(draft, evidence, "E2")
    if strategy == "adaptive" and local["verdict"] != "UNCERTAIN":
        actual, reason = local["verdict"], "Decisive local check"
    elif strategy == "always-strong" or (strategy == "adaptive"
                                         and local["claims"][0]["risk"] in {"negation", "quantity"}):
        actual = model_verdict(draft, evidence[0], strong, provider, calls)
        reason = "Strong model"
    else:
        actual = model_verdict(draft, evidence[0], light, provider, calls)
        reason = "Light model"
        if strategy == "adaptive" and actual == "UNCERTAIN":
            actual = model_verdict(draft, evidence[0], strong, provider, calls)
            reason = "Light model escalated once to strong model"
    return dict(case, actual=actual, reason=reason, latency_ms=(time.perf_counter() - started) * 1000,
                calls=calls)


def usage_summary(calls, rates):
    usage = [(call["requested_model"], call["usage"]) for call in calls if call.get("usage")]
    if not calls:
        return dict(calls=0, usage_reports=0, tokens=0, estimated_usd=0)
    tokens = sum(item.get("totalTokenCount", 0) for _, item in usage)
    complete = len(usage) == len(calls) and all(
        "promptTokenCount" in item and model in rates for model, item in usage)
    cost = sum((data["promptTokenCount"] * rates[model]["input"]
                + (data.get("candidatesTokenCount", 0) + data.get("thoughtsTokenCount", 0))
                * rates[model]["output"]) / 1_000_000 for model, data in usage) if complete else None
    return dict(calls=len(calls), usage_reports=len(usage), tokens=tokens if usage else None, estimated_usd=cost)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", required=True, choices=("development", "heldout"))
    parser.add_argument("--light", default=os.getenv("EVIDENCEGUARD_LIGHT_MODEL"))
    parser.add_argument("--strong", default=configured_model())
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--rates", type=Path, help="USD per million input/output tokens, indexed by requested model.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not os.getenv("GEMINI_API_KEY") or not args.light or not args.strong or args.light == args.strong:
        parser.error("Configure GEMINI_API_KEY and two distinct Gemini models.")
    if not 1 <= args.limit <= 30:
        parser.error("--limit must be between 1 and 30")
    rates = json.loads(args.rates.read_text(encoding="utf-8")) if args.rates else {}
    for config in rates.values():
        if any(not isinstance(config.get(key), (int, float)) or not math.isfinite(config[key])
               or config[key] < 0 for key in ("input", "output")):
            parser.error("Prices must be finite nonnegative input/output rates.")
    cases = run(args.split)["cases"][:args.limit]
    with args.output.open("x", encoding="utf-8") as stream:
        report = []
        for strategy in STRATEGIES:
            rows = [route_case(case, strategy, args.light, args.strong) for case in cases]
            quality = metrics(rows)
            for key in ("network_calls", "provider_tokens", "provider_cost"):
                quality.pop(key)
            report.append(dict(strategy=strategy, quality=quality,
                               usage=usage_summary([call for row in rows for call in row["calls"]], rates),
                               escalations=sum(len(row["calls"]) == 2 for row in rows), cases=rows))
        json.dump(dict(split=args.split, prompt_version=PROMPT_VERSION, light=args.light, strong=args.strong,
                       rates=rates, results=report), stream, indent=2)


if __name__ == "__main__":
    main()
