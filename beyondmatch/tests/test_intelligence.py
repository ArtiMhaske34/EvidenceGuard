from dataclasses import replace

import pytest

from core.dataset import demo
from core.economics import funnel, inference
from core.intelligence import DEMO_ARTIFACT, evidence_graph, next_questions, read_artifact


def test_adaptive_questions_and_skips():
    candidates, jobs = demo()
    candidate = replace(candidates[0], mode=None, location=None, stage=None)
    questions = next_questions(candidate, jobs, (.55,.2,.2,.05))
    assert {q["field"] for q in questions} == {"mode", "location", "stage"}
    assert questions[0]["impact"] >= questions[-1]["impact"]
    assert len(next_questions(candidate,jobs,(.55,.2,.2,.05),("mode",))) == 2


def test_evidence_and_bad_uploads():
    rows = evidence_graph(("fastapi", "arcface", "onnx"), DEMO_ARTIFACT, ("arcface",))
    assert [row["status"] for row in rows] == ["Supported", "Self-reported", "Insufficient information"]
    assert rows[0]["matches"][0]["line"] == 3
    assert evidence_graph(("fastapi",), {"bad.py":"from fastapi import FastAPI"})[0]["status"] == "Partially supported"
    with pytest.raises(ValueError):
        read_artifact("script.exe", b"abc")
    with pytest.raises(UnicodeError):
        read_artifact("source.txt", b"\xff")


def test_funnel_zero_and_demand_limits():
    assert funnel(0,100,.5,.5,.5,.5,10,100,.1,10,0,0)["Cost / placement"] is None
    values = funnel(2,100,.5,.5,.5,.5,2,100,.1,3,2,.1)
    assert values["Placements"] == 2
    assert values["Contribution"] == pytest.approx(13)
    with pytest.raises(ValueError):
        funnel(2,100,1.1,.5,.5,.5,2,100,.1,3,2,.1)


def test_inference_costs():
    rows = inference(100,10,1000,100,50,1,2,0,.5,10,20)
    llm = next(r for r in rows if r["route"] == "LLM only" and r["cached"])
    assert llm["monthly"] == 30
    assert llm["cache_savings"] == 10
    assert rows[0]["monthly"] == 20
