# Pennywise — AI Finance Dashboard

A responsive personal finance dashboard built with **Python, Flask, SQLite, HTML, CSS and JavaScript**. It tracks income and expenses, summarizes monthly cash flow, breaks expenses down by category, estimates the remaining balance, and provides rule-based financial guidance.

> The guidance is educational and based only on the transactions entered. It is not professional financial advice and does not connect to bank accounts.

## Features

- Monthly income, expenses, estimated savings and savings-rate summary
- Add, edit and delete income/expense transactions
- Expense categories and category-wise breakdown
- Six-month cash-flow chart
- Rule-based savings guidance
- SQLite persistence (data remains after restarting the app)
- Responsive dark UI with orange accents
- CSV export for the selected month
- JSON summary endpoint at `/api/summary`
- Health check at `/health`

## Requirements

- Python 3.10 or newer (Python 3.14 is also supported)
- pip

## Run on Windows (PowerShell)

1. Extract the ZIP file.
2. Open PowerShell in the extracted `ai-finance-dashboard` folder.
3. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
pip install -r requirements.txt
```

5. Start the app:

```powershell
python app.py
```

6. Open this address in your browser:

```text
http://127.0.0.1:5000
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that PowerShell window, then activate again. You can also skip activation and run `python -m pip install -r requirements.txt` followed by `python app.py`.

## Run on macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then visit `http://127.0.0.1:5000`.

## Deploy on Render

This repository includes a Render Blueprint in `render.yaml`. To deploy it, sign in to [Render](https://render.com), create a new Blueprint from this GitHub repository, and select the `main` branch. Render will install the dependencies, run the app with Gunicorn, generate a `SECRET_KEY`, and provide a public `onrender.com` URL after the first deployment finishes.

The free web service uses an ephemeral filesystem, so SQLite transactions may reset when the service restarts or redeploys. The app also has no sign-in or per-user data isolation: treat the hosted version as a public demo and do not enter real or sensitive financial information.

## Project structure

```text
ai-finance-dashboard/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── app.js
```

The SQLite database (`finance.db`) is created automatically on first run and seeded with clearly illustrative sample transactions. Delete `finance.db` if you want to reset the local demo data; it will be recreated on the next run.

## Notes before deployment

- Set a strong secret key using an environment variable before public deployment.
- Turn off Flask debug mode in production.
- Add authentication and per-user data isolation before using this for real personal financial records.
- This starter app stores data locally in SQLite and is not a banking or payment application.
