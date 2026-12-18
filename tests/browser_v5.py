"""Playwright verification of saved counts and mobile layout. Requires a local V5 server."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def run(url, folder):
    folder.mkdir(exist_ok=True, parents=True)
    data = json.loads((Path(__file__).resolve().parents[1]/"evaluation/v5.json").read_text(encoding="utf8"))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1366, "height": 930}, reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url+"/overview")
        expect(page.locator("#finding")).to_contain_text("17 of 20")
        page.screenshot(path=folder / "overview-v5.png", full_page=True)
        page.goto(url+"/lab")
        expect(page.locator("#headline")).to_contain_text("17 of 20")
        page.screenshot(path=folder / "lab-v5.png")
        for i, arm in enumerate(data["frozen"].values()):
            metrics = arm["metrics"]
            row = page.locator("#snapshot progress").nth(i)
            assert int(row.get_attribute("value")) == metrics["counts"]["tp"]
            assert int(row.get_attribute("max")) == metrics["recall"]["denominator"]
        page.locator('[href="#verification"]').first.click()
        for i, arm in enumerate(data["frozen"].values()):
            cells = page.locator("#five table").first.locator("tbody tr").nth(i).locator("td")
            assert [int(x) for x in cells.all_text_contents()] == [30] + [
                arm["metrics"]["counts"][k] for k in ("tp","fn","unsafe","false_block")]
        page.locator('.rail [href="#evolution"]').click()
        expect(page.locator("#history tbody tr")).to_have_count(5)
        expect(page.locator("#history .plot").first).to_contain_text("9/22")
        page.locator("#cohort").select_option("stress")
        expect(page.locator("#history tbody tr")).to_have_count(3)
        page.locator("#measure").select_option("fn")
        page.locator("#timeline button").first.click()
        expect(page.locator("#release")).to_contain_text("13 missed")
        page.locator('.rail [href="#failures"]').click()
        page.locator("#fail-set").select_option("regression")
        page.locator("#fail-arm").select_option("V1")
        expect(page.locator("#trace tbody tr")).to_have_count(5)
        page.locator("#hypothesis").fill("Conducted an inventory audit independently.")
        page.locator("#sandbox button").click()
        expect(page.locator("#trial")).to_contain_text("NLI")
        page.locator('.rail [href="#documents"]').click()
        expect(page.locator("#scan-bars")).to_contain_text("16/16")
        page.locator('.rail [href="#ranking"]').click()
        expect(page.locator("#recruitment-data")).to_contain_text("MiniLM")
        page.set_viewport_size({"width":390, "height":844})
        for link in page.locator(".rail a").all():
            link.click()
            chapter = link.get_attribute("href")
            expect(page.locator(chapter)).to_be_visible()
            assert page.evaluate("document.body.scrollWidth <= innerWidth"), chapter
        page.goto(url+"/overview")
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()
        print("V5 browser checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8766")
    parser.add_argument("--folder", type=Path, default=Path("../v5-browser"))
    args = parser.parse_args()
    run(args.url, args.folder)
