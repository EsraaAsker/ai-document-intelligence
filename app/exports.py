from __future__ import annotations

import io
import json

import pandas as pd

from .models import InvoiceResult


def results_json(results: list[InvoiceResult]) -> bytes:
    payload = [result.model_dump(mode="json") for result in results]
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def results_excel(results: list[InvoiceResult]) -> bytes:
    rows = []
    for result in results:
        row = result.fields.model_dump(mode="json")
        row.update({"id": result.id, "filename": result.filename, "status": result.status, "ocr_engine": result.ocr_engine, "warnings": " | ".join(result.warnings)})
        rows.append(row)
    frame = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Invoices")
    return output.getvalue()
