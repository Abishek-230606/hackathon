# Curtailment Forecasting & Flexibility Dispatch System — 30% MVP

## Tech stack

| Layer | Tech | What it does |
|---|---|---|
| AI / Forecasting | Python, scikit-learn (LinearRegression), numpy | Trained regression model: solar irradiance → predicted generation (MW) |
| Backend | FastAPI (Python) | Serves `/api/forecast` and `/api/simulate`; runs curtailment-risk + load-matching logic |
| Frontend | Vanilla HTML/JS + Chart.js | Live dashboard: generation-vs-capacity chart, risk badges, dispatch results |
| Database | *(not yet wired for 30% — see below)* | Planned: PostgreSQL, to store historical runs and real feeder data |
| Cloud | *(not yet deployed for 30% — see below)* | Planned: AWS / Vercel for a hosted demo |

**What's real AI vs. what's simplified logic (say this explicitly to judges):**
- **Real ML:** `forecasting.py` trains an actual scikit-learn regression model on solar-irradiance-to-generation data (synthetic for this stage — a real weather API swaps in without changing the model code).
- **Simplified logic (intentional, labeled roadmap item):** `dispatch.py` uses threshold + greedy priority-order allocation, not a full optimization solver yet.

## How to run it

**Backend:**
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend:**
Just open `frontend/index.html` in a browser (double-click it, or use a simple local
server). It calls `http://localhost:8000` automatically — make sure the backend is
running first.

## What to demo

1. Show the dashboard loading — the green line (predicted generation) rises through
   the morning, and the gray dashed line is the feeder's safe capacity.
2. Point out where the green line crosses the gray line — that's a real curtailment
   event about to happen.
3. Point to the hourly table / summary stats — show the system automatically
   assigning that excess to Battery Storage / EV Charging Hub, and the "Redirected
   to Flexible Loads" stat updating.
4. Say the one-liner: *"This is the exact moment India currently just throws this
   power away — our system catches it before that happens."*

## Immediate next steps (mention as roadmap, don't over-promise as done)

- Swap synthetic training data for a real weather API (Open-Meteo / NASA POWER)
- Replace greedy load matching with a proper optimization layer
- Add PostgreSQL to persist historical runs and real feeder/DISCOM data
- Deploy backend + frontend to the cloud for a live shareable link
