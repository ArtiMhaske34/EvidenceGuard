"""Render the accompanying three-section Markdown report to PDF."""
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate


ROOT = Path(__file__).resolve().parent
GREEN = colors.HexColor("#174337")
INK = colors.HexColor("#23332d")
MUTED = colors.HexColor("#52695e")
STYLES = {
    "title": ParagraphStyle("Title", fontName="Times-Bold", fontSize=36, leading=40,
                            textColor=GREEN, spaceAfter=10),
    "section": ParagraphStyle("Section", fontName="Times-Bold", fontSize=26, leading=30,
                              textColor=GREEN, spaceBefore=12, spaceAfter=14, keepWithNext=True),
    "subsection": ParagraphStyle("Subsection", fontName="Helvetica-Bold", fontSize=12,
                                 leading=16, textColor=GREEN, spaceBefore=10, spaceAfter=6,
                                 keepWithNext=True),
    "body": ParagraphStyle("Body", fontName="Helvetica", fontSize=11.5, leading=17,
                           textColor=INK, spaceAfter=10),
}


def frame(canvas, document):
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#b8c9bf"))
    canvas.setLineWidth(.6)
    canvas.line(59, height - 49, width - 59, height - 49)
    canvas.line(59, 51, width - 59, 51)
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(MUTED)
    canvas.drawString(59, height - 37, "EVIDENCEGUARD  /  INDEPENDENT ENGINEERING REPORT")
    canvas.drawString(59, 34, "December 2026")
    canvas.drawRightString(width - 59, 34, f"{document.page} / 3")


def main():
    source = (ROOT / "docs" / "ENGINEERING_REPORT.md").read_text(encoding="utf-8")
    target = ROOT / "output" / "pdf" / "EvidenceGuard-Engineering-Report.pdf"
    target.parent.mkdir(parents=True, exist_ok=True)
    story = []
    sections = 0
    for line in source.splitlines():
        if not line.strip():
            continue
        prefix, _, content = line.partition(" ")
        style = {"#": "title", "##": "section", "###": "subsection"}.get(prefix, "body")
        if style == "section":
            if sections:
                story.append(PageBreak())
            sections += 1
        story.append(Paragraph(escape(line if style == "body" else content), STYLES[style]))
    document = SimpleDocTemplate(str(target), pagesize=A4, leftMargin=53, rightMargin=53,
                                 topMargin=69, bottomMargin=67, title="EvidenceGuard | Engineering Report")
    document.build(story, onFirstPage=frame, onLaterPages=frame)


if __name__ == "__main__":
    main()
