from decimal import Decimal

from app.extractor import extract_fields


def test_english_invoice_extraction():
    text = """Invoice Number: INV-1042\nInvoice Date: 2025-01-15\nSeller: Acme Trading LLC\nCustomer: Northwind Retail\nSubtotal: 1,000.00 USD\nVAT: 150.00\nTotal: 1,150.00"""
    fields, confidence, warnings = extract_fields(text)
    assert fields.invoice_number == "INV-1042"
    assert str(fields.invoice_date) == "2025-01-15"
    assert fields.seller == "Acme Trading LLC"
    assert fields.subtotal == Decimal("1000.00")
    assert fields.total == Decimal("1150.00")
    assert confidence["total"].confidence in {"high", "medium"}
    assert warnings == []


def test_arabic_invoice_extraction_and_indic_digits():
    text = """رقم الفاتورة: INV-٧٧\nتاريخ الفاتورة: 2025/02/03\nالبائع: شركة النور\nالعميل: مؤسسة السلام\nالمجموع الفرعي: ١٠٠٠\nضريبة القيمة المضافة: ١٥٠\nالإجمالي: ١١٥٠"""
    fields, _, warnings = extract_fields(text)
    assert fields.invoice_number == "INV-77"
    assert fields.seller == "شركة النور"
    assert fields.tax == Decimal("150")
    assert fields.total == Decimal("1150")
    assert warnings == []


def test_missing_and_reconciliation_warnings_are_safe():
    fields, _, warnings = extract_fields("Invoice Number: 9\nTotal: 99")
    assert fields.invoice_number == "9"
    assert fields.customer is None
    assert any("Missing fields" in warning for warning in warnings)

    _, _, warnings = extract_fields("Subtotal: 10\nTax: 2\nTotal: 99")
    assert any("does not reconcile" in warning for warning in warnings)
