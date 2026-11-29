from __future__ import annotations

import io
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


def _preprocess(image: Image.Image) -> Image.Image:
    rgb = np.array(image.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    gray = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
    threshold = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11)
    return Image.fromarray(threshold)


def _pdf_pages(data: bytes) -> list[Image.Image]:
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(data)
    pages: list[Image.Image] = []
    for index in range(len(pdf)):
        bitmap = pdf[index].render(scale=2.2)
        pages.append(bitmap.to_pil().convert("RGB"))
    return pages


def _paddle_text(images: list[Image.Image]) -> tuple[str, str]:
    from paddleocr import PaddleOCR  # type: ignore

    engine = PaddleOCR(use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False, lang="arabic")
    lines: list[str] = []
    for image in images:
        result = engine.predict(np.array(image))
        for page in result:
            for item in page.get("rec_texts", []):
                if item:
                    lines.append(str(item))
    return "\n".join(lines), "PaddleOCR"


def _tesseract_text(images: list[Image.Image]) -> tuple[str, str]:
    import pytesseract

    command = os.getenv("TESSERACT_CMD")
    if command:
        pytesseract.pytesseract.tesseract_cmd = command
    language = os.getenv("OCR_LANGUAGES", "ara+eng")
    try:
        text = "\n".join(pytesseract.image_to_string(_preprocess(page), lang=language) for page in images)
    except pytesseract.TesseractError:
        # Minimal installations often have English only; keep the app usable.
        text = "\n".join(pytesseract.image_to_string(_preprocess(page), lang="eng") for page in images)
    return text, "Tesseract"


def extract_text(data: bytes, filename: str) -> tuple[str, str, int]:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {suffix or 'unknown'}")
    images = _pdf_pages(data) if suffix == ".pdf" else [Image.open(io.BytesIO(data)).convert("RGB")]
    try:
        return (*_paddle_text(images), len(images))
    except (ImportError, ModuleNotFoundError, Exception):
        return (*_tesseract_text(images), len(images))
