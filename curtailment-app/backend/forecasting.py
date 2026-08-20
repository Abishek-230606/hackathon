"""
forecasting.py
--------------
Generation forecasting model for the Curtailment Forecasting & Flexibility
Dispatch System.

WHAT THIS IS (be upfront about this in your pitch):
  - This is a genuine trained ML regression model (scikit-learn), not hardcoded output.
  - It's trained on SYNTHETIC solar irradiance -> generation data for the MVP/30% stage,
    built from realistic solar-curve physics (bell curve peaking at solar noon).
  - Swapping in real historical irradiance data (e.g. from Open-Meteo or NASA POWER)
    later only requires replacing `generate_training_data()` — the model code doesn't change.
    Mention this explicitly to judges: "the pipeline is real, the training data is
    simulated for now."

HOW IT WORKS:
  1. We simulate a day's worth of solar irradiance (W/m^2) as a bell curve peaking
     at solar noon (hour 12), with realistic cloud-cover noise.
  2. We simulate the corresponding plant generation (MW) as approximately linear
     in irradiance, with a capacity ceiling (a real solar plant maxes out at its
     rated capacity even in full sun) and a small amount of noise.
  3. We train a simple linear regression: irradiance -> generation.
  4. To forecast, we generate a forward-looking irradiance forecast (a stand-in for
     a real weather API call) and feed it through the trained model.
"""

import numpy as np
from sklearn.linear_model import LinearRegression

# ---- Plant / feeder assumptions (tweak these to match your pitch's numbers) ----
PLANT_RATED_CAPACITY_MW = 12.0   # max the solar plant can physically generate
FEEDER_CAPACITY_MW = 8.0         # max the transmission feeder can safely carry
                                  # -> anything generated above this = curtailment risk


def _solar_irradiance_curve(hour: float, cloud_noise_scale: float = 40.0, seed: int | None = None) -> float:
    """
    Returns simulated solar irradiance (W/m^2) for a given hour of day (0-24).
    Bell curve peaking at hour 12 (solar noon), zero at night.
    """
    rng = np.random.default_rng(seed)
    if hour < 6 or hour > 18:
        base = 0.0
    else:
        # bell curve: peak ~1000 W/m^2 at solar noon
        base = 1000.0 * np.exp(-((hour - 12) ** 2) / (2 * 3.2 ** 2))
    noise = rng.normal(0, cloud_noise_scale) if base > 0 else 0.0
    return max(0.0, base + noise)


def generate_training_data(n_samples: int = 500, seed: int = 42):
    """
    Builds synthetic (irradiance -> generation) training pairs across a full day,
    repeated across many simulated days with weather variation.
    """
    rng = np.random.default_rng(seed)
    hours = rng.uniform(0, 24, n_samples)
    irradiance = np.array([_solar_irradiance_curve(h, seed=int(rng.integers(0, 1_000_000))) for h in hours])

    # generation ~ linear in irradiance, capped at rated capacity, plus small plant noise
    raw_generation = (irradiance / 1000.0) * PLANT_RATED_CAPACITY_MW
    plant_noise = rng.normal(0, 0.3, n_samples)
    generation = np.clip(raw_generation + plant_noise, 0, PLANT_RATED_CAPACITY_MW)

    X = irradiance.reshape(-1, 1)
    y = generation
    return X, y


class GenerationForecaster:
    """Trained once at server startup; call .forecast_next_hours() for predictions."""

    def __init__(self):
        X, y = generate_training_data()
        self.model = LinearRegression()
        self.model.fit(X, y)

    def predict_generation(self, irradiance: float) -> float:
        pred = self.model.predict(np.array([[irradiance]]))[0]
        return float(np.clip(pred, 0, PLANT_RATED_CAPACITY_MW))

    def forecast_next_hours(self, start_hour: float, n_hours: int = 6, seed: int | None = None):
        """
        Returns a list of {hour, irradiance, predicted_generation_mw} for the
        next n_hours starting at start_hour. `irradiance` here stands in for a
        real weather-API forecast call.
        """
        results = []
        for i in range(n_hours):
            hour = (start_hour + i) % 24
            irr = _solar_irradiance_curve(hour, seed=seed)
            gen = self.predict_generation(irr)
            results.append({
                "hour": round(hour, 2),
                "irradiance_w_m2": round(irr, 1),
                "predicted_generation_mw": round(gen, 2),
            })
        return results
