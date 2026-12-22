#!/bin/bash
cd "$(dirname "$0")"
[ -d venv ] || python -m venv venv
source venv/Scripts/activate 2>/dev/null || source venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
