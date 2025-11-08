import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor
import joblib


BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "delivery-dataset.csv"
OUT_DIR = BASE / "models"

OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "time_taken_min"

NUM_FEATURES = [
    "distance_km", "prep_time_min",
    "order_hour", "order_day_of_week", "is_weekend",
    "traffic_density_encoded", "festival", "is_bad_weather",
    "delivery_person_age",
    "lat_diff", "lon_diff", "time_diff_order_pickup",
    "order_day_of_week_sin", "order_day_of_week_cos", "bearing_deg",
    "weather_traffic_interaction", "weekend_traffic_interaction"
]

CAT_FEATURES = [
    "weatherconditions",
    "order_hour_range"
]

# Velocidades base (km/h) por densidad de tráfico codificada
SPEED_BY_TRAFFIC = {0: 24, 1: 18, 2: 12, 3: 8}


def baseline_eta_min(row: pd.Series) -> float:
    v = SPEED_BY_TRAFFIC.get(int(row.get("traffic_density_encoded", 1)), 18)
    v = max(float(v), 1e-6)
    distance = float(row.get("distance_km", 0.0))
    travel_min = (distance / v) * 60.0
    prep_min = max(float(row.get("prep_time_min", 0.0)), 0.0)
    return prep_min + travel_min


def load_data(path: Path):
    df = pd.read_csv(path, low_memory=False)

    # Coerción segura a numérico en las features numéricas
    for c in NUM_FEATURES:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # Target
    y = pd.to_numeric(df[TARGET], errors="coerce")
    X = df[NUM_FEATURES + CAT_FEATURES].copy()

    # Filtra filas sin target
    mask = y.notna()
    X = X.loc[mask].copy()
    y = y.loc[mask].copy()

    # Baseline determinista (NO se usa como feature, solo para definir el residual)
    X["_baseline_min"] = X.apply(baseline_eta_min, axis=1)

    return X, y


def build_preprocess():
    num_pipe = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler(with_mean=False)),
    ])
    if CAT_FEATURES:
        cat_pipe = Pipeline(steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=True)),
        ])
        pre = ColumnTransformer(
            transformers=[
                ("num", num_pipe, NUM_FEATURES),
                ("cat", cat_pipe, CAT_FEATURES),
            ],
            remainder="drop",
        )
    else:
        pre = ColumnTransformer(
            transformers=[("num", num_pipe, NUM_FEATURES)],
            remainder="drop",
        )
    return pre


def build_model():
    # Usamos pérdida robusta (MAE) para alinearnos con la métrica objetivo
    return XGBRegressor(
        n_estimators=500,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        reg_lambda=1.0,
        objective="reg:absoluteerror",  # <- clave para MAE
        random_state=42,
        n_jobs=-1,
    )


def tune_and_get_best_model(Xtr, ytr, preprocess) -> Pipeline:
    base = XGBRegressor(
        objective="reg:absoluteerror",
        random_state=42,
        n_jobs=-1,
    )
    # Grid pequeño para no alargar entrenamiento
    param_grid = {
        "model__n_estimators": [400, 700],
        "model__max_depth": [4, 6],
        "model__learning_rate": [0.05, 0.1],
        "model__subsample": [0.8, 1.0],
        "model__colsample_bytree": [0.8, 1.0],
        "model__reg_lambda": [1.0, 2.0],
    }

    pipe = Pipeline(steps=[
        ("preprocess", preprocess),
        ("model", base),
    ])

    grid = GridSearchCV(
        pipe,
        param_grid=param_grid,
        scoring="neg_mean_absolute_error",
        cv=3,
        n_jobs=-1,
        refit=True,
        verbose=0,
    )
    print("[INFO] Buscando mejores hiperparámetros (GridSearchCV)…")
    grid.fit(Xtr, ytr)

    best_pipe: Pipeline = grid.best_estimator_
    best_params = grid.best_params_
    best_mae = -grid.best_score_

    print("[OK] Best model (por MAE cv):")
    for k, v in best_params.items():
        print(f"    {k} = {v}")
    print(f"[OK] MAE CV (promedio folds): {best_mae:.3f} min")

    return best_pipe


def show_results(y_true, y_pred):
    mae = mean_absolute_error(y_true, y_pred)
    rmse = root_mean_squared_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)

    # MAPE con protección
    eps = 1e-6
    mape = (np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), eps))).mean() * 100

    def pct_within(k):
        return float((np.abs(y_true - y_pred) <= k).mean() * 100)

    print(f"[OK] MAE:  {mae:.3f} min")
    print(f"[OK] RMSE: {rmse:.3f} min")
    print(f"[OK] R2:   {r2:.3f}")
    print(f"[OK] MAPE: {mape:.2f}%")
    print(f"[OK] ≤3 min:  {pct_within(3):.1f}%")
    print(f"[OK] ≤5 min:  {pct_within(5):.1f}%")
    print(f"[OK] ≤10 min: {pct_within(10):.1f}%")

    return mae, rmse


def main():
    print(f"[INFO] Cargando: {DATA}")
    X, y = load_data(DATA)

    # Filtra colas extremas para estabilizar (ajusta percentiles si lo ves necesario)
    p_low, p_hi = y.quantile([0.01, 0.995])
    keep = y.between(p_low, p_hi)
    X, y = X.loc[keep].copy(), y.loc[keep].copy()

    # Split temporal/aleatorio: mantenemos aleatorio para compatibilidad
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42)

    # Objetivo residual (Δ) = y_real - baseline
    ytr_resid = ytr - Xtr["_baseline_min"]
    yte_base = Xte["_baseline_min"]  # para reconstruir ETA final

    # Preprocess + modelo
    preprocess = build_preprocess()
    model = build_model()
    pipe = Pipeline(steps=[("preprocess", preprocess), ("model", model)])

    # Entrena (o activa tuner si quieres exprimir un poco más)
    print("[INFO] Entrenando XGBoost (objetivo: residual MAE)…")
    # pipe.fit(Xtr, ytr_resid)
    pipe = tune_and_get_best_model(Xtr, ytr_resid, preprocess)

    # Predicción del residual y reconstrucción de ETA final
    resid_pred = pipe.predict(Xte)
    yhat = yte_base + resid_pred

    # Métricas sobre ETA final
    mae, rmse = show_results(yte, yhat)

    # Percentil 80 del error absoluto (útil para rangos P80 en producción)
    abs_err = np.abs(yte - yhat)
    q80 = float(np.quantile(abs_err, 0.80))

    # Guarda pipeline (predice Δ) y manifest
    joblib.dump(pipe, OUT_DIR / "eta_xgb_pipeline.joblib")

    meta = {
        "mode": "baseline+residual",
        "target": TARGET,
        "num_features": NUM_FEATURES,
        "cat_features": CAT_FEATURES,
        "metrics": {"mae": float(mae), "rmse": float(rmse), "p80_abs_error": q80},
        "speed_by_traffic": SPEED_BY_TRAFFIC,
    }
    (OUT_DIR / "meta.json").write_text(json.dumps(meta, indent=2))
    print(f"[OK] Guardado: {OUT_DIR/'eta_xgb_pipeline.joblib'}")


if __name__ == "__main__":
    main()
