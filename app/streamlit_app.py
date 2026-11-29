from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="AI Document Intelligence", page_icon="▦", layout="wide")

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #f7f9fc; }
.hero { background: linear-gradient(120deg,#11233f,#1d4d73); color: white; padding: 2rem; border-radius: 18px; margin-bottom: 1.5rem; }
.hero h1 { margin: 0 0 .35rem 0; font-size: 2.2rem; }
.rtl { direction: rtl; text-align: right; font-family: Arial, sans-serif; }
.badge { display:inline-block; padding:.2rem .55rem; border-radius:999px; font-size:.8rem; background:#e8eef7; }
</style>
<div class="hero"><h1>AI Document Intelligence</h1><div>Intelligent Arabic & English invoice extraction · OCR-first, reviewable, export-ready</div></div>
""", unsafe_allow_html=True)

API_URL = st.sidebar.text_input("Backend URL", "http://localhost:8000")
files = st.file_uploader("Upload invoices", type=["pdf", "jpg", "jpeg", "png"], accept_multiple_files=True, help="You can review several invoices in one session.")

if "results" not in st.session_state:
    st.session_state.results = []

if st.button("Extract invoice data", type="primary", disabled=not files):
    with st.spinner("Running OCR and validating fields…"):
        try:
            response = requests.post(f"{API_URL}/extract", files=[("files", (file.name, file.getvalue(), file.type)) for file in files], timeout=180)
            response.raise_for_status()
            st.session_state.results = response.json()["results"]
        except requests.RequestException as exc:
            st.error(f"Backend unavailable: {exc}")

results = st.session_state.results
if results:
    st.success(f"Processed {len(results)} invoice(s). Review values before exporting.")
    for index, result in enumerate(results):
        fields = result.get("fields", {})
        with st.expander(f"{result['filename']} · {result['status'].upper()} · {result.get('ocr_engine', 'n/a')}", expanded=index == 0):
            if result.get("error"):
                st.error(result["error"])
                continue
            if result.get("warnings"):
                for warning in result["warnings"]:
                    st.warning(warning)
            left, right = st.columns([1.1, 1])
            with left:
                st.markdown("**Extracted text**")
                st.text_area("OCR output", result.get("extracted_text", ""), height=310, key=f"text-{result['id']}", label_visibility="collapsed")
            with right:
                st.markdown("**Review and edit fields**")
                values = {}
                for field, label in [("invoice_number", "Invoice number"), ("invoice_date", "Invoice date"), ("seller", "Seller"), ("customer", "Customer"), ("subtotal", "Subtotal"), ("tax", "Tax"), ("total", "Total")]:
                    current = fields.get(field)
                    if field == "invoice_date" and current:
                        try: current = date.fromisoformat(current)
                        except ValueError: current = None
                    values[field] = st.date_input(label, current, key=f"{field}-{result['id']}") if field == "invoice_date" else st.text_input(label, "" if current is None else str(current), key=f"{field}-{result['id']}")
                    confidence = result.get("confidences", {}).get(field, {}).get("confidence", "unknown")
                    st.caption(f"Confidence: {confidence}")
                result["fields"].update({k: (v.isoformat() if isinstance(v, date) else v) or None for k, v in values.items()})

    st.divider()
    export_col1, export_col2 = st.columns(2)
    payload = {"results": results}
    with export_col1:
        st.download_button("Download JSON", json.dumps(results, ensure_ascii=False, indent=2), "invoices.json", "application/json", use_container_width=True)
    with export_col2:
        try:
            excel_response = requests.post(f"{API_URL}/export/excel", json=payload, timeout=30)
            st.download_button("Download Excel", excel_response.content, "invoices.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        except requests.RequestException:
            st.info("Run the FastAPI backend to enable Excel export.")
else:
    st.info("Upload one or more invoices to begin. The app keeps missing fields empty and surfaces validation warnings instead of guessing.")
