from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response

from .exports import results_excel, results_json
from .extractor import extract_fields
from .models import ExtractionResponse, InvoiceResult
from .ocr import extract_text

app = FastAPI(title="AI Document Intelligence", version="0.1.0", description="Arabic and English invoice extraction without paid APIs.")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


async def process(file: UploadFile) -> InvoiceResult:
    data = await file.read()
    result_id = uuid.uuid4().hex[:12]
    try:
        text, engine, pages = extract_text(data, file.filename or "invoice")
        fields, confidences, warnings = extract_fields(text)
        status = "success" if not warnings else "partial"
        return InvoiceResult(id=result_id, filename=file.filename or "invoice", status=status, fields=fields, confidences=confidences, extracted_text=text, warnings=warnings, ocr_engine=engine, pages=pages)
    except Exception as exc:
        return InvoiceResult(id=result_id, filename=file.filename or "invoice", status="error", error=str(exc), warnings=["Review the file type and OCR installation."])


@app.post("/extract", response_model=ExtractionResponse)
async def extract(files: Annotated[list[UploadFile], File(description="PDF, JPG, JPEG, or PNG invoices")]) -> ExtractionResponse:
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one invoice.")
    return ExtractionResponse(results=[await process(file) for file in files])


@app.post("/export/json")
async def export_json(payload: ExtractionResponse) -> Response:
    return Response(results_json(payload.results), media_type="application/json", headers={"Content-Disposition": "attachment; filename=invoices.json"})


@app.post("/export/excel")
async def export_excel(payload: ExtractionResponse) -> Response:
    return Response(results_excel(payload.results), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=invoices.xlsx"})
