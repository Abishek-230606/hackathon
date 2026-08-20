"""
main.py
-------
FastAPI backend for the Curtailment Forecasting & Flexibility Dispatch System.

Run with:
    uvicorn main:app --reload --port 8000

Then open frontend/index.html in a browser (it calls http://localhost:8000).
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from forecasting import GenerationForecaster, FEEDER_CAPACITY_MW, PLANT_RATED_CAPACITY_MW
from dispatch import evaluate_hour

app = FastAPI(title="Curtailment Forecasting & Flexibility Dispatch API")

# Allow the frontend (opened as a local file or dev server) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Model is trained once at startup, not per-request.
forecaster = GenerationForecaster()


@app.get("/")
def root():
    return {
        "status": "ok",
        "feeder_capacity_mw": FEEDER_CAPACITY_MW,
        "plant_rated_capacity_mw": PLANT_RATED_CAPACITY_MW,
    }


@app.get("/api/forecast")
def get_forecast(start_hour: float = Query(6.0, ge=0, le=24), n_hours: int = Query(12, ge=1, le=24)):
    """Raw generation forecast only — no risk/dispatch logic."""
    return forecaster.forecast_next_hours(start_hour=start_hour, n_hours=n_hours)


@app.get("/api/simulate")
def simulate(start_hour: float = Query(6.0, ge=0, le=24), n_hours: int = Query(12, ge=1, le=24)):
    """
    Full pipeline for the demo: forecast generation for each hour, check curtailment
    risk against feeder capacity, and (if at risk) match flexible loads to absorb it.
    This is the single endpoint your dashboard should call.
    """
    forecast = forecaster.forecast_next_hours(start_hour=start_hour, n_hours=n_hours)
    timeline = []
    total_curtailed_without_system_mwh = 0.0
    total_saved_mwh = 0.0

    for point in forecast:
        result = evaluate_hour(point["predicted_generation_mw"])
        timeline.append({**point, **result})

        if result["at_risk"]:
            total_curtailed_without_system_mwh += result["excess_mw"]
            saved = result["excess_mw"] - result["unresolved_mw"]
            total_saved_mwh += saved

    return {
        "feeder_capacity_mw": FEEDER_CAPACITY_MW,
        "timeline": timeline,
        "summary": {
            "total_at_risk_mwh": round(total_curtailed_without_system_mwh, 2),
            "total_saved_mwh": round(total_saved_mwh, 2),
            "total_unresolved_mwh": round(total_curtailed_without_system_mwh - total_saved_mwh, 2),
        },
    }
