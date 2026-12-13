from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_guided_flow():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Start guided demo").click().run()
    assert not app.exception
    app.multiselect[0].set_value(["equivalents", "projects"]).run()
    assert not app.exception
    scenario = next(w for w in app.selectbox if w.label == "Scenario to inspect")
    scenario.set_value(3).run()
    assert app.metric[1].value == "3"
    next(b for b in app.button if b.label == "Continue to Opportunity DNA").click().run()
    assert not app.exception
    assert app.selectbox[0].value == "C02"
    next(b for b in app.button if b.label == "Continue to EvidenceGraph").click().run()
    assert not app.exception
    next(b for b in app.button if b.label == "Apply supported evidence to candidate ranking").click().run()
    assert "fastapi" in app.session_state.candidates[1].evidence
    next(b for b in app.button if b.label == "Continue to Evaluation Lab").click().run()
    next(b for b in app.button if b.label == "Run benchmark").click().run()
    assert not app.exception
    assert app.session_state.experiment["results"]


def test_business_pages():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    for page in ("Growth Intelligence", "AI Economics", "Competitor Intelligence", "Engineering Journal",
                 "Strategic Roadmap"):
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
