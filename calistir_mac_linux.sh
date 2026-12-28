#!/usr/bin/env bash
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { echo "Sanal ortam oluşturuluyor..."; python3 -m venv .venv; }
source .venv/bin/activate
if ! python -c "import streamlit, pandas, plotly, reportlab" 2>/dev/null; then
    echo "Paketler yükleniyor..."
    python -m pip install -r requirements.txt || { echo "Kurulum başarısız."; exit 1; }
fi
streamlit run app.py
