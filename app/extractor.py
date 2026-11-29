from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from dateutil import parser as date_parser

from .models import FieldConfidence, InvoiceFields

ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

LABELS = {
    "invoice_number": ["invoice number", "invoice no", "invoice #", "رقم الفاتورة", "رقم فاتورة"],
    "invoice_date": ["invoice date", "date", "تاريخ الفاتورة", "التاريخ"],
    "seller": ["seller", "vendor", "supplier", "from", "البائع", "المورد", "من"],
    "customer": ["customer", "bill to", "client", "العميل", "الزبون", "إلى"],
    "subtotal": ["subtotal", "sub total", "المجموع الفرعي", "الإجمالي قبل الضريبة"],
    "tax": ["tax", "vat", "ضريبة", "ضريبة القيمة المضافة"],
    "total": ["total", "amount due", "grand total", "الإجمالي", "المبلغ المستحق"],
}


def normalize_text(text: str) -> str:
    return text.translate(ARABIC_INDIC).replace("\u200f", "").replace("\u200e", "")


def _label_pattern(labels: list[str]) -> re.Pattern:
    escaped = "|".join(re.escape(x) for x in sorted(labels, key=len, reverse=True))
    return re.compile(rf"(?:^|[|\n\r])\s*(?:{escaped})\s*[:#-]?\s*(.+?)\s*$", re.I | re.M)


def _value_after_label(text: str, labels: list[str]) -> tuple[str | None, str | None]:
    match = _label_pattern(labels).search(text)
    if match:
        return match.group(1).strip(), match.group(0).strip()
    # OCR often joins labels and values with spaces rather than newlines.
    inline = re.compile(rf"(?:{'|'.join(re.escape(x) for x in labels)})\s*[:#-]?\s+([^\n|]+)", re.I)
    match = inline.search(text)
    return (match.group(1).strip(), match.group(0).strip()) if match else (None, None)


def _parse_amount(value: str | None) -> Decimal | None:
    if not value:
        return None
    value = normalize_text(value).replace(",", "")
    matches = re.findall(r"\(?\s*\d+(?:\.\d{1,2})?\s*\)?", value)
    if not matches:
        return None
    raw = matches[-1].replace("(", "-").replace(")", "").replace(" ", "")
    try:
        amount = Decimal(raw)
        return amount if amount >= 0 else None
    except InvalidOperation:
        return None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date_parser.parse(normalize_text(value), dayfirst=False, fuzzy=True).date()
    except (ValueError, OverflowError):
        return None


def _confidence(value: str | None, source: str | None, *, numeric=False) -> FieldConfidence:
    if value is None:
        return FieldConfidence()
    confidence = "high" if source and len(source) <= len(value) + 30 else "medium"
    if numeric and not re.search(r"\d", value):
        confidence = "low"
    return FieldConfidence(value=value, confidence=confidence, source=source)


def extract_fields(text: str) -> tuple[InvoiceFields, dict[str, FieldConfidence], list[str]]:
    clean = normalize_text(text)
    raw: dict[str, tuple[str | None, str | None]] = {key: _value_after_label(clean, labels) for key, labels in LABELS.items()}
    number, number_src = raw["invoice_number"]
    date_raw, date_src = raw["invoice_date"]
    seller, seller_src = raw["seller"]
    customer, customer_src = raw["customer"]
    subtotal_raw, subtotal_src = raw["subtotal"]
    tax_raw, tax_src = raw["tax"]
    total_raw, total_src = raw["total"]

    fields = InvoiceFields(
        invoice_number=number,
        invoice_date=_parse_date(date_raw),
        seller=seller,
        customer=customer,
        subtotal=_parse_amount(subtotal_raw),
        tax=_parse_amount(tax_raw),
        total=_parse_amount(total_raw),
    )
    confidences = {
        "invoice_number": _confidence(number, number_src),
        "invoice_date": _confidence(date_raw, date_src),
        "seller": _confidence(seller, seller_src),
        "customer": _confidence(customer, customer_src),
        "subtotal": _confidence(str(fields.subtotal) if fields.subtotal is not None else None, subtotal_src, numeric=True),
        "tax": _confidence(str(fields.tax) if fields.tax is not None else None, tax_src, numeric=True),
        "total": _confidence(str(fields.total) if fields.total is not None else None, total_src, numeric=True),
    }
    warnings: list[str] = []
    required = ("invoice_number", "invoice_date", "seller", "customer", "total")
    missing = [name.replace("_", " ") for name in required if getattr(fields, name) is None]
    if missing:
        warnings.append("Missing fields: " + ", ".join(missing))
    if fields.subtotal is not None and fields.tax is not None and fields.total is not None:
        if abs(fields.subtotal + fields.tax - fields.total) > Decimal("0.02"):
            warnings.append("Subtotal + tax does not reconcile with total.")
    if fields.total is not None and fields.total == 0:
        warnings.append("Total is zero; please review the extracted value.")
    return fields, confidences, warnings
