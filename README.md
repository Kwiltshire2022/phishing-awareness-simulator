# Phishing Awareness Simulator (Flask)

SOC-style phishing simulator with 3 difficulties (8 emails each).
Actions: Report, Ignore, Reply, Open Link (if present). Scoring occurs after Submit.
Includes SOC Dashboard with metrics and top missed red flags.

## Setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

## Run
python3 app.py
Open: http://127.0.0.1:5000
