"""Local CPU OCR for image-only PDF pages. Never send the image to a provider."""
from contextlib import closing
from functools import lru_cache
from threading import Lock
import io
import json
import os
from pathlib import Path
import subprocess

lock = Lock()


@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


def read_page(data, number):
    import pypdfium2 as pdf

    # PDFium requires serialized calls. Limit memory before allocating the bitmap.
    with lock, closing(pdf.PdfDocument(data)) as doc:
        page = doc[number-1]
        width, height = page.get_size()
        if min(width, height) < 1 or max(width, height) > 3000:
            raise ValueError("Unsupported scan dimensions.")
        bitmap = page.render(scale=min(3, 2600/max(width, height)))
        image = bitmap.to_pil().convert("RGB")
        return recognize(image,number)


def read_image(data):
    from PIL import Image, ImageOps
    with lock, Image.open(io.BytesIO(data), formats=("JPEG", "PNG")) as im:
        if im.width*im.height > 12000000 or max(im.size)>6000 or getattr(im,"n_frames",1)>1:
            raise ValueError("Choose a single image under 12 megapixels and 6,000 pixels per side.")
        im = ImageOps.exif_transpose(im).convert("RGBA")
        im.thumbnail((2600,2600))
        background = Image.new("RGB", im.size, "white")
        background.paste(im, mask=im.getchannel("A"))
        return recognize(background,1)


def recognize(image,number):
    from PIL import ImageChops, Image
    box = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
    if not box:
        return []
    cropped = image.crop(box)
    # Increase sampling resolution on small scans without inventing text.
    if max(cropped.size) < 700:
        from PIL import ImageOps
        scale = min(3, 1100 / max(cropped.size))
        cropped = ImageOps.autocontrast(cropped.resize(
            tuple(round(n * scale) for n in cropped.size), Image.Resampling.LANCZOS))
    padded = Image.new("RGB", (cropped.width+48, cropped.height+48), "white")
    padded.paste(cropped, (24,24))
    if os.environ.get("EVIDENCEGUARD_TESSDATA"):
        png = io.BytesIO()
        padded.save(png, format="PNG")
        try:
            result = subprocess.run(["node", str(Path(__file__).with_name("scan.cjs"))],
                                    input=png.getvalue(), capture_output=True, timeout=30, check=True)
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("Offline Tesseract failed. Check Node and local English data.") from exc
        return [(line, dict(page=number, ocr_line=i), True)
                for i, line in enumerate(json.loads(result.stdout).splitlines(), 1) if line.strip()]
    records, _ = engine()(padded, use_cls=False)
    return [(text.strip(), dict(page=number, ocr_line=i, ocr_score=round(float(conf),3)), True)
            for i, (_, text, conf) in enumerate(records or [],1) if text.strip()]
