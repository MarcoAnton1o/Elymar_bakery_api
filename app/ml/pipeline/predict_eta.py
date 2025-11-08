from pathlib import Path
import joblib
import pandas as pd

from app.infra.mongo.repos.eta_repo import log_prediction

BASE = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE / "models" / "eta_xgb_pipeline.joblib"


def load_pipeline():
    return joblib.load(MODEL_PATH)


def predict_dicts(dict_rows):
    """
    dict_rows: lista de dicts con las mismas claves que las features de entrenamiento.
    Devuelve una Serie con ETA (minutos).
    """
    pipe = load_pipeline()
    X = pd.DataFrame(dict_rows)
    yhat = pipe.predict(X)

    # log_prediction(
    #     order_id=order_id,
    #     driver_id=driver_id,
    #     features=payload,               # lo que pasaste al pipeline
    #     y_hat_min=float(y_hat),
    #     model=ModelRef(version="2025-10-08_01", hash="sha256:..."),
    #     context={"source": "api/v1"}
    # )
    return pd.Series(yhat)


if __name__ == "__main__":
    # ejemplo mínimo
    samples = [{
        "distance_km": 3.2,
        "prep_time_min": 12,
        "order_hour": 13,
        "order_day_of_week": 5,
        "is_weekend": 1,
        "traffic_density_encoded": 2,
        "is_festival": 0,
        "is_bad_weather": 0,
        "delivery_person_age_scaled": 0.4,
        "lat_diff": 0.01,
        "lon_diff": -0.02,
        "weather_simplified": "cloudy",  # si usas categóricas
    }]
    preds = predict_dicts(samples)
    print("ETA (min):", preds.round(2).tolist())
