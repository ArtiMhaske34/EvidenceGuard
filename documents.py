"""In-memory extractors. References map editable text lines to source locations."""
import io
import os
import re
import zipfile

from docx import Document
from docx.table import Table
from pypdf import PdfReader


MAX_FILE = 4 * 1024 * 1024
MAX_TEXT = 32_000


def pdf_rows(data, warnings, ocr=False):
    document = PdfReader(io.BytesIO(data))
    if document.is_encrypted or len(document.pages) > 20:
        raise ValueError("Use an unlocked PDF of at most 20 pages.")
    page_rows = []
    scans = 0
    original_pages = []
    for number, page in enumerate(document.pages, 1):
        content = page.get_contents()
        if content is not None and len(content.get_data()) > 4 * MAX_FILE:
            raise ValueError("A PDF page has too much decoded content.")
        original_page = page.extract_text(extraction_mode="layout", layout_mode_space_vertically=False)
        original_pages.append(original_page)
        lines = original_page.splitlines()
        rows = [(i, re.split(r" {8,}", line.strip(), maxsplit=1))
                for i, line in enumerate(lines, 1) if line.strip()]
        aligned = sum(len(parts) == 2 for _, parts in rows)
        if aligned >= 2:
            warnings.append(f"Page {number} may contain columns or a table. Verify the reading order.")
            # Recover right-only continuation lines from the observed column starts.
            starts = [lines[i-1].rfind(parts[1]) for i, parts in rows if len(parts) == 2]
            edge = sorted(starts)[len(starts)//2]
            rows = [(i, ["", parts[0]] if len(parts) == 1 and
                     len(lines[i-1]) - len(lines[i-1].lstrip()) >= edge - 2 else parts)
                    for i, parts in rows]
            left = [(parts[0], dict(page=number, layout_line=i, column=1), True)
                    for i, parts in rows if parts[0]]
            right = [(parts[1], dict(page=number, layout_line=i, column=2), True)
                     for i, parts in rows if len(parts) == 2]
            page_rows.extend(left + right)
        else:
            page_rows.extend((line, dict(page=number, layout_line=i), True)
                             for i, line in enumerate(lines, 1) if line.strip())
        if not rows and ocr:
            from scan_reader import read_page
            scans += 1
            if scans > 5:
                raise ValueError("Split the PDF into documents with at most five scanned pages.")
            try:
                recognized = read_page(data, number)
            except ImportError as exc:
                raise ValueError("Install requirements-ocr.txt to enable scan recognition.") from exc
            page_rows.extend(recognized)
            original_pages[-1] = "\n".join(line for line, _, _ in recognized)
            warnings.append(f"Page {number} used OCR. Check every word, number and heading before use."
                            if recognized else f"Page {number} could not be read. Check the original.")
        elif not rows:
            warnings.append(f"Page {number} has no extractable text. OCR is disabled.")
    return page_rows, "\n\f\n".join(original_pages)


def docx_rows(data, warnings):
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        entries = package.infolist()
        if (len(entries) > 500 or sum(entry.file_size for entry in entries) > 24 * 1024 * 1024
                or "word/document.xml" not in package.namelist()):
            raise ValueError("The DOCX package is invalid or too large.")
    document = Document(io.BytesIO(data))
    rows = []
    for block_number, block in enumerate(document.iter_inner_content(), 1):
        if isinstance(block, Table):
            warnings.append(f"Table {block_number} was read row by row. Verify its context.")
            seen = []
            for row_number, row in enumerate(block.rows, 1):
                for cell_number, cell in enumerate(row.cells, 1):
                    if cell._tc in seen:
                        continue
                    seen.append(cell._tc)
                    rows.extend((line, dict(block=block_number, row=row_number, cell=cell_number), True)
                                for line in cell.text.splitlines())
        else:
            rows.extend((line, dict(paragraph=block_number, style=block.style.name), True)
                        for line in block.text.splitlines())
    return rows


def extract(filename, data, *, ocr=None):
    suffix = filename.rsplit(".", 1)[-1].casefold() if "." in filename else ""
    if not data or len(data) > MAX_FILE:
        raise ValueError("Upload a nonempty file of at most 4 MB.")
    warnings = []
    enabled = os.getenv("EVIDENCEGUARD_OCR") == "1" if ocr is None else ocr
    if suffix in {"jpg","jpeg","png"}:
        if not enabled:
            raise ValueError("Image uploads require local OCR. Enable it or paste reviewed text.")
        from scan_reader import read_image
        rows = read_image(data)
        original = "\n".join(line for line, _, _ in rows)
        warnings.append("OCR image. Check every line against the original before confirming.")
    elif suffix == "pdf" and data.startswith(b"%PDF-"):
        rows, original = pdf_rows(data, warnings, enabled)
    elif suffix == "docx" and data.startswith(b"PK\x03\x04"):
        rows = docx_rows(data, warnings)
        original = "\n".join(line for line, _, _ in rows)
    else:
        raise ValueError("Upload a valid PDF or DOCX.")
    editable = [(line, ref) for line, ref, use in rows if use and line.strip()]
    if not editable:
        raise ValueError("No readable text was found. Paste resume text or upload a text-based document.")
    if len(original) > MAX_TEXT:
        raise ValueError("The extracted document exceeds 32,000 characters.")
    return dict(text="\n".join(line for line, _ in editable), original=original,
                references={str(i): ref for i, (_, ref) in enumerate(editable, 1)}, warnings=warnings)
