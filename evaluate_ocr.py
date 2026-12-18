"""Compare the preserved synthetic PDF/DOCX layouts with and without local scan recognition."""
import json
import os
from research_lab import ROOT, diverse_layouts, layout_arm


if __name__ == "__main__":
    cases = diverse_layouts(json.loads((ROOT/"layout-profiles.v2.json").read_text(encoding="utf8")))
    report = {"backend": "Tesseract" if os.getenv("EVIDENCEGUARD_TESSDATA") else "RapidOCR"}
    for key, enabled in (("native", False), ("ocr", True)):
        arm = layout_arm(cases, True, ocr=enabled)
        report[key] = dict(metrics=arm["metrics"], scans=[r for r in arm["cases"] if r["category"]=="scan"])
        print(key,arm["metrics"]["Fact recall"])
    if not any("used OCR" in row["reason"] for row in report["ocr"]["scans"]):
        raise RuntimeError("OCR did not process any scans")
    from report_paths import rerun
    destination = rerun((ROOT/("scan-tesseract.json" if report["backend"] == "Tesseract" else "scan-results.json")))
    destination.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
