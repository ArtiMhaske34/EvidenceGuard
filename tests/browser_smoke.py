"""Playwright smoke test and screenshots against a running local server."""
import argparse
import io
import json
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from docx import Document


def browser_resume():
    document = Document()
    document.add_heading("Projects")
    document.add_paragraph("Built a Python assistant.")
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", default="msedge")
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    screenshots = args.screenshots or Path(__file__).resolve().parents[1] / "screenshots"
    screenshots.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        page = browser.new_page(viewport={"width": 1280, "height": 940}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url)
        page.screenshot(path=screenshots / "candidate-desktop.png")
        page.locator("#file").set_input_files(
            {"name": "resume.docx", "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
             "buffer": browser_resume()})
        expect(page.get_by_text("resume.docx", exact=False).first).to_be_visible()
        handle = page.evaluate_handle("""() => {
          const payload = new DataTransfer();
          payload.items.add(new File(["Required:\\nPython"], "role.txt", {type:"text/plain"}));
          return payload;
        }""")
        page.locator("#job-drop").dispatch_event("drop", {"dataTransfer": handle})
        expect(page.locator("#job-file-name")).to_contain_text("role.txt")
        page.get_by_role("button", name="Preview job description").click()
        expect(page.get_by_label("Job description text")).to_have_value("Required:\nPython")
        page.get_by_role("button", name="Preview résumé").click()
        expect(page.get_by_label("Resume text")).to_have_value(re.compile("Built a Python assistant"))
        page.locator("#inputs").screenshot(path=screenshots / "candidate-uploads.png")
        page.get_by_role("button", name="Remove job description").click()
        expect(page.locator("#job-file-summary")).to_be_hidden()
        page.get_by_role("button", name="Load example").click()
        page.screenshot(path=screenshots / "application-input.png")
        page.get_by_role("button", name="Analyze application").click()
        expect(page.get_by_text("Application analysis ready.")).to_be_visible()
        expect(page.locator('[data-stage="understand"]')).to_have_attribute("aria-current", "step")
        expect(page.get_by_text("Where have you used playwright", exact=False)).to_be_visible()
        page.get_by_label("Specific example").fill("Wrote checkout browser tests.")
        page.get_by_role("button", name="Confirm and update").click()
        expect(page.get_by_text("playwright — Wrote checkout browser tests.", exact=False).first).to_be_visible()
        page.get_by_role("button", name="Verify rewrite").click()
        expect(page.get_by_text("Ready for approval")).to_be_visible()
        with page.expect_download() as download:
            page.get_by_role("button", name="Approve and export").click()
        assert Path(download.value.path()).read_text().startswith("Developed a retrieval-augmented")
        page.get_by_label("Editable rewrite").fill("Deployed a production RAG assistant.")
        expect(page.get_by_role("button", name="Approve and export")).to_be_disabled()
        page.get_by_role("button", name="Verify rewrite").click()
        page.get_by_role("button", name="Use source wording").click()
        expect(page.locator("#draft")).to_have_value(page.locator("#original").inner_text())
        expect(page.locator("#approve")).to_be_disabled()
        page.get_by_role("button", name="Restore suggestion").click()
        expect(page.get_by_label("Editable rewrite")).to_have_value("Developed a retrieval-augmented generation assistant using Python and FAISS.")
        page.get_by_label("Editable rewrite").fill("Deployed a production RAG assistant.")
        page.get_by_role("button", name="Verify rewrite").click()
        expect(page.get_by_text("Unsupported change detected")).to_be_visible()
        expect(page.get_by_text("Compare changed wording")).to_be_visible()
        page.locator("#review").screenshot(path=screenshots / "evidence-review.png")
        page.get_by_role("button", name="Reject", exact=True).click()
        expect(page.get_by_text("Rewrite rejected.")).to_be_visible()
        page.get_by_label("Rating").select_option("no")
        page.get_by_label("Reason (optional)").select_option("unclear")
        page.get_by_label("Save this feedback locally").check()
        page.get_by_role("button", name="Save feedback").click()
        expect(page.get_by_text("Feedback saved.")).to_be_visible()
        page.goto(args.url + "/developer")
        expect(page.get_by_text("unclear · 1")).to_be_visible()
        page.get_by_role("button", name="Confirm reproduced failure").click()
        expect(page.get_by_role("button", name="Failure confirmed")).to_be_disabled()
        page.get_by_role("link", name="Application review").click()
        page.get_by_role("button", name="Delete my saved feedback").click()
        expect(page.get_by_text("Deleted feedback records: 1")).to_be_visible()
        page.get_by_role("button", name="Load example").click()
        page.get_by_role("button", name="Analyze application").click()
        expect(page.get_by_text("Application analysis ready.")).to_be_visible()
        page.get_by_label("Job description text").fill("Different job")
        expect(page.get_by_role("heading", name="Eligibility")).to_be_hidden()
        page.get_by_role("link", name="Engineering Lab", exact=True).click()
        expect(page.get_by_role("heading", name="Engineering Lab")).to_be_visible()
        page.get_by_role("link", name="Evaluation Library").click()
        saved = json.loads((Path(__file__).resolve().parents[1] / "evaluation/lab.results.json").read_text(encoding="utf8"))
        experiment = next(item for item in saved["experiments"] if item["id"] == "c-heldout")
        matrix = experiment["arms"][1]["matrix"]
        tp, fn = matrix["tp"], matrix["fn"]
        expect(page.locator("#measures")).to_contain_text(f"{tp}/{tp + fn}")
        page.get_by_role("button", name=f"Local verification FN · {fn} cases").click()
        expect(page.locator("#case-picker option")).to_have_count(fn)
        page.get_by_role("button", name="Clear matrix filter").click()
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=screenshots / "engineering-lab-desktop.png")
        page.get_by_label("Filter by case, input, or category").fill("H05")
        expect(page.get_by_label("Case", exact=True)).to_have_value("H05")
        expect(page.get_by_text("Operated a staging service.", exact=True).first).to_be_visible()
        with page.expect_download() as result_export:
            page.get_by_role("link", name="Export results").click()
        assert "Resume stability" in Path(result_export.value.path()).read_text(encoding="utf-8")
        page.get_by_label("Experiment").select_option("c-live")
        expect(page.get_by_text("Measurements pending")).to_be_visible()
        page.get_by_label("Experiment").select_option("a")
        expect(page.get_by_role("heading", name="Cross-format consistency")).to_be_visible()
        page.get_by_label("Experiment").select_option("e")
        expect(page.get_by_role("heading", name="Regression pass rate")).to_be_visible()
        page.get_by_label("Experiment").select_option("meta-heldout")
        expect(page.get_by_role("heading", name="Meaning-change detection")).to_be_visible()
        if page.get_by_label("Experiment").locator('option[value="forms-heldout"]').count():
            page.get_by_label("Experiment").select_option("forms-heldout")
            expect(page.get_by_role("heading", name="Unsafe fills per field")).to_be_visible()
            page.screenshot(path=screenshots / "form-benchmark-desktop.png")
        page.get_by_label("Experiment").select_option("routing")
        expect(page.get_by_text("Measurements pending")).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_label("Experiment").select_option("c-heldout")
        page.screenshot(path=screenshots / "engineering-lab-mobile.png")
        page.get_by_role("link", name="Candidate workspace").click()
        page.screenshot(path=screenshots / "candidate-mobile.png")
        assert page.locator("body").evaluate("element => element.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()
    print("Browser smoke passed. Captured application input and evidence review screenshots.")


if __name__ == "__main__":
    main()
