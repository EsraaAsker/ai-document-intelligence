from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_multi_invoice_extraction(monkeypatch):
    def fake_extract(data, filename):
        return "Invoice Number: X\nInvoice Date: 2025-01-01\nSeller: A\nCustomer: B\nTotal: 10", "fake", 1

    monkeypatch.setattr("app.api.extract_text", fake_extract)
    response = client.post("/extract", files=[("files", ("one.png", b"x", "image/png")), ("files", ("two.jpg", b"y", "image/jpeg"))])
    assert response.status_code == 200
    assert len(response.json()["results"]) == 2
    assert response.json()["results"][0]["fields"]["invoice_number"] == "X"


def test_export_json():
    payload = {"results": [{"id": "1", "filename": "a.png", "status": "success", "fields": {"invoice_number": "X"}, "confidences": {}, "extracted_text": "", "warnings": [], "error": None, "ocr_engine": "test", "pages": 1}]}
    response = client.post("/export/json", json=payload)
    assert response.status_code == 200
    assert b'"invoice_number": "X"' in response.content
