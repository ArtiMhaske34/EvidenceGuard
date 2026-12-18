"""PNG and JPEG stress test. Requires local OCR and the bundled ReportLab Vera font."""
from io import BytesIO
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import reportlab
from documents import extract
from evidenceguard import normalize


def run():
    font = ImageFont.truetype(str(Path(reportlab.__file__).parent/"fonts/Vera.ttf"),32)
    lines = ["Projects", "Built a Python service.", "Tested a SQL pipeline.", "Processed 120 files."]
    page = Image.new("RGB",(850,360),"white")
    draw = ImageDraw.Draw(page)
    for i,line in enumerate(lines):
        draw.text((36,35+i*70),line,font=font,fill="black")
    cases = []
    for variant,image,format in [("clean",page,"PNG"),("compressed",page,"JPEG"),
                                 ("small",page.resize((300,127)),"PNG"),
                                 ("tilt",page.rotate(4,expand=True,fillcolor="white"),"PNG")]:
        buf = BytesIO()
        image.save(buf,format,quality=36)
        try:
            result = extract("test."+format.lower(),buf.getvalue(),ocr=True)
            recovered = result["text"].splitlines()
        except ValueError as exc:
            if "No readable text" not in str(exc):
                raise
            recovered = []
        actual = {normalize(t) for t in recovered}
        cases.append(dict(variant=variant,format=format,recovered=recovered,
                          exact=sum(normalize(t) in actual for t in lines)))
    return dict(engine="Tesseract" if os.getenv("EVIDENCEGUARD_TESSDATA") else "RapidOCR",
                expected=lines, checks=len(cases)*len(lines), exact=sum(c["exact"] for c in cases),cases=cases)


if __name__ == "__main__":
    report = run()
    from report_paths import rerun
    destination = rerun(Path("evaluation/image-ocr.json"))
    destination.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(report["exact"],report["checks"])
