"""Optional OCR for scanned (image-only) PDFs.

Needs two things on the computer that runs the app:
  1. Python packages:  pip install pytesseract pillow      (PyMuPDF is already used to draw the pages)
  2. The Tesseract program itself (Windows installer: https://github.com/UB-Mannheim/tesseract/wiki).

If either is missing, ocr_status() says so and the upload page shows a friendly message instead of crashing.
"""
import io
import os
import statistics
from functools import lru_cache

_WINDOWS_DEFAULT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


class OCRError(Exception):
    """OCR could not be completed."""


def _resolve_cmd(cmd):
    """Use TESSERACT_CMD if set, else the usual Windows install path if it exists, else rely on PATH."""
    if cmd:
        return cmd
    if os.name == "nt" and os.path.exists(_WINDOWS_DEFAULT):
        return _WINDOWS_DEFAULT
    return None


@lru_cache(maxsize=4)
def _status(cmd):
    try:
        import pytesseract
        from PIL import Image  # noqa: F401
    except ImportError:
        return False, "Install the Python packages with: pip install pytesseract pillow"
    resolved = _resolve_cmd(cmd)
    if resolved:
        pytesseract.pytesseract.tesseract_cmd = resolved
    try:
        pytesseract.get_tesseract_version()
    except Exception:
        return False, ("Install the Tesseract program (Windows: github.com/UB-Mannheim/tesseract/wiki) and restart the app, "
                       "or set TESSERACT_CMD in your .env file to the path of tesseract.exe.")
    return True, ""


def ocr_status(cmd=None):
    """(True, '') when OCR can run, otherwise (False, 'what to install')."""
    return _status(cmd or "")


def _render_pages(path, dpi, max_pages):
    """Draw each PDF page as a PIL image (PyMuPDF does the drawing)."""
    import fitz
    from PIL import Image
    with fitz.open(path) as doc:
        for index, page in enumerate(doc):
            if index >= max_pages:
                break
            if page.rect.width * page.rect.height * (dpi / 72) ** 2 > 20_000_000:
                raise OCRError("the page is too large to render")
            pix = page.get_pixmap(dpi=dpi)
            yield Image.open(io.BytesIO(pix.tobytes("png")))


def ocr_pdf(path, max_pages=4, dpi=200, lang="eng", cmd=None, timeout=45):
    """Read text from the first `max_pages` pages of a scanned PDF."""
    import pytesseract
    resolved = _resolve_cmd(cmd)
    if resolved:
        pytesseract.pytesseract.tesseract_cmd = resolved
    chunks = []
    try:
        for image in _render_pages(path, dpi, max_pages):
            chunks.append(pytesseract.image_to_string(image.convert("L"), lang=lang, timeout=timeout))
    except OCRError:
        raise
    except RuntimeError as exc:                      # pytesseract raises RuntimeError on timeout
        raise OCRError("it took too long to read a page") from exc
    except pytesseract.TesseractError as exc:
        raise OCRError("Tesseract could not read this page") from exc
    except Exception as exc:
        raise OCRError(f"the pages could not be processed ({exc.__class__.__name__})") from exc
    return "\n".join(chunks)


def ocr_image(path, lang="eng", cmd=None, timeout=45):
    """OCR a single image and return text with mean word confidence (0..100)."""
    import pytesseract
    from PIL import Image, ImageOps, ImageEnhance
    resolved = _resolve_cmd(cmd)
    if resolved:
        pytesseract.pytesseract.tesseract_cmd = resolved
    try:
        with Image.open(path) as source:
            if source.width * source.height > 25_000_000:
                raise OCRError("the image is too large to process")
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((2600, 2600), Image.Resampling.LANCZOS)
            image = ImageOps.autocontrast(image.convert("L"))
            image = ImageEnhance.Contrast(image).enhance(1.15)
            data = pytesseract.image_to_data(image, lang=lang, config="--oem 3 --psm 3", timeout=timeout,
                                             output_type=pytesseract.Output.DICT)
            text = pytesseract.image_to_string(image, lang=lang, config="--oem 3 --psm 3", timeout=timeout)
            confidences = [float(c) for c, word in zip(data.get("conf", []), data.get("text", []))
                           if word.strip() and str(c).strip() not in {"", "-1"} and float(c) >= 0]
            return text, (round(statistics.mean(confidences), 1) if confidences else None)
    except OCRError:
        raise
    except RuntimeError as exc:
        raise OCRError("it took too long to read the image") from exc
    except Exception as exc:
        raise OCRError("the image could not be processed") from exc


def ocr_pdf_pages(path, indices, dpi=200, lang="eng", cmd=None, timeout=45):
    """OCR selected zero-based PDF pages, returning index to extracted text."""
    import fitz
    import pytesseract
    from PIL import Image
    resolved = _resolve_cmd(cmd)
    if resolved:
        pytesseract.pytesseract.tesseract_cmd = resolved
    output = {}
    try:
        with fitz.open(path) as doc:
            for index in indices:
                page = doc[index]
                if page.rect.width * page.rect.height * (dpi / 72) ** 2 > 20_000_000:
                    raise OCRError("a page is too large to render")
                pix = page.get_pixmap(dpi=dpi)
                with Image.open(io.BytesIO(pix.tobytes("png"))) as image:
                    output[index] = pytesseract.image_to_string(image.convert("L"), lang=lang, timeout=timeout)
    except OCRError:
        raise
    except RuntimeError as exc:
        raise OCRError("it took too long to read a page") from exc
    except Exception as exc:
        raise OCRError("a page could not be processed") from exc
    return output
