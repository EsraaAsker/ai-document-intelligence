# AI Document Intelligence

A portfolio-ready, OCR-first invoice extraction application for Arabic and English documents. Upload PDF, JPG, or PNG invoices, inspect OCR text, review/edit extracted fields, and export a multi-invoice session to JSON or Excel.

## Architecture

```text
Streamlit UI  →  FastAPI /extract  →  PDF/image preprocessing (OpenCV)
                                  →  PaddleOCR (optional) / Tesseract fallback
                                  →  deterministic bilingual parser + Pydantic validation
                                  →  JSON/Excel export
```

The core path does not call an LLM or require a paid API. PaddleOCR is optional because its installation is platform-specific; if unavailable, Tesseract is used. The parser intentionally returns `null`/empty values and warnings rather than inventing missing data.

## Features

- Multiple PDF, JPG, JPEG, and PNG uploads in one session.
- Arabic and English OCR routing with PaddleOCR when installed, Tesseract fallback otherwise.
- OpenCV denoising and adaptive threshold preprocessing.
- Extraction of invoice number, date, seller, customer, subtotal, tax, total, and currency when present.
- Pydantic validation, reconciliation warnings, per-field confidence heuristics, and safe missing values.
- Review/edit UI with extracted text alongside structured fields.
- JSON and `.xlsx` export using Pandas/OpenPyXL.
- FastAPI backend, Streamlit frontend, modular tests.

## Installation

```bash
git clone https://github.com/EsraaAsker/ai-document-intelligence.git
cd ai-document-intelligence
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

For production-quality Arabic OCR, install PaddleOCR/PaddlePaddle according to your operating system and hardware. A Tesseract installation with `ara` and `eng` language packs is the lightest fallback. The app still starts without either OCR engine; tests cover the parser and API independently.

## Run locally

Terminal 1:

```bash
uvicorn app.api:app --reload --port 8000
```

Terminal 2:

```bash
streamlit run app/streamlit_app.py
```

Open the Streamlit URL printed by the command. The backend can also be checked at `http://localhost:8000/health` and its OpenAPI docs at `/docs`.

## Testing

```bash
pytest -q
```

The included suite uses synthetic, original text fixtures (no third-party invoice images) and verifies English and Arabic-indic-digit parsing, missing-field safety, arithmetic reconciliation warnings, multi-file API processing, and JSON export. It does not claim OCR accuracy because OCR performance depends on scan quality, language packs, layout, and engine installation.

## Screenshots / demo

The application is designed for a clean two-column review workflow: OCR text on the left, editable fields and confidence labels on the right. To create a local screenshot/demo, start both processes, upload a licensed invoice or your own document, and capture the Streamlit page. No copyrighted sample invoices are bundled.

Live demo captures using an original synthetic Arabic/English invoice:

![Invoice upload screen](screenshots/01-upload-screen.webp)

![OCR text and editable extracted fields](screenshots/02-review-screen.webp)

![Validated numeric fields and JSON/Excel export](screenshots/03-export-controls.webp)

## Limitations

- OCR quality is not guaranteed; low-resolution, skewed, handwritten, or complex table invoices may need manual review.
- Confidence is a transparent heuristic based on label/value matching, not a calibrated probability.
- Currency is currently preserved only when explicitly added to the parser labels; line-item extraction is out of scope for this MVP.
- Tesseract Arabic support requires the `ara` language data; PaddleOCR is recommended for stronger bilingual coverage.
- This project does not store uploads or provide authentication; add access controls before deploying publicly.

## License

MIT. The project contains no third-party invoice documents; sample text in tests is synthetic.
