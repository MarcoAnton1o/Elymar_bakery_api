# app/ml/jobs/retrain_eta.py
from __future__ import annotations
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
import pandas as pd
from pymongo import DESCENDING

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score

# Reutilizamos tu pipeline
from app.ml.pipeline.train_eta import build_preprocess, build_model, NUM_FEATURES, CAT_FEATURES, TARGET
from app.infra.mongo.client import get_db
from app.infra.mongo.models import ModelRegistry
from app.infra.mongo.repos.model_repo import register_model, get_active, set_active

BASE = Path(__file__).resolve().parents[2]
DATA_CSV = BASE / "ml" / "data" / "delivery-dataset.csv"
OUT_DIR = BASE / "ml" / "models"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = "xgb_eta"

# -------- Helpers de datos --------


def _flatten_features_rows(docs: list[dict]) -> pd.DataFrame:
    """Convierte documentos de eta_predictions -> DataFrame (features + target)."""
    rows = []
    for d in docs:
        feats = d.get("features", {}) or {}
        # Conserva solo columnas que el pipeline conoce
        row = {k: feats.get(k, None) for k in (NUM_FEATURES + CAT_FEATURES)}
        row[TARGET] = float(d["final_real_min"])
        rows.append(row)
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=(NUM_FEATURES + CAT_FEATURES + [TARGET]))


def load_from_mongo(since_days: int = 30, limit: Optional[int] = None) -> pd.DataFrame:
    """Recoge ejemplos nuevos etiquetados del último período."""
    db = get_db()
    since = datetime.now(timezone.utc) - timedelta(days=since_days)
    query = {
        "final_real_min": {"$exists": True},
        "created_at": {"$gte": since},
    }
    cursor = db.eta_predictions.find(query).sort("created_at", DESCENDING)
    if limit:
        cursor = cursor.limit(limit)
    docs = list(cursor)
    return _flatten_features_rows(docs)


def load_from_csv(path: Path = DATA_CSV) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    # seguridad: coerción numérica
    for c in NUM_FEATURES:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
    return df.dropna(subset=[TARGET])


def merge_datasets(base_csv: bool, since_days: int, limit: Optional[int]) -> pd.DataFrame:
    df_parts = []
    if base_csv and DATA_CSV.exists():
        df_parts.append(load_from_csv(DATA_CSV)[
                        NUM_FEATURES + CAT_FEATURES + [TARGET]])

    df_new = load_from_mongo(since_days=since_days, limit=limit)
    if not df_new.empty:
        df_parts.append(df_new)

    if not df_parts:
        return pd.DataFrame(columns=(NUM_FEATURES + CAT_FEATURES + [TARGET]))

    df = pd.concat(df_parts, ignore_index=True)
    # Limpieza básica
    for c in NUM_FEATURES:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=[TARGET])
    return df


# -------- Entrenamiento / Evaluación --------

def evaluate(y_true: pd.Series, y_pred: np.ndarray) -> dict:
    eps = 1e-6
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(root_mean_squared_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
        "mape": float((np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), eps))).mean() * 100),
        "pct_<=3": float((np.abs(y_true - y_pred) <= 3).mean() * 100),
        "pct_<=5": float((np.abs(y_true - y_pred) <= 5).mean() * 100),
        "pct_<=10": float((np.abs(y_true - y_pred) <= 10).mean() * 100),
    }


def train_with_data(df: pd.DataFrame) -> tuple[object, dict]:
    X = df[NUM_FEATURES + CAT_FEATURES].copy()
    y = df[TARGET].copy()
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42)

    preprocess = build_preprocess()
    model = build_model()

    from sklearn.pipeline import Pipeline
    pipe = Pipeline(steps=[("preprocess", preprocess), ("model", model)])
    pipe.fit(Xtr, ytr)

    ypred = pipe.predict(Xte)
    metrics = evaluate(yte, ypred)
    return pipe, metrics


def load_active_metrics() -> Optional[dict]:
    reg = get_active(MODEL_NAME)
    if not reg:
        return None
    return reg.metrics


def is_improved(new_metrics: dict, current_metrics: Optional[dict], min_improvement_pct: float) -> bool:
    """
    Compara por MAE (menor es mejor). Mejora mínima relativa (porcentaje).
    """
    if not current_metrics:
        return True
    old = float(current_metrics.get("mae", 1e9))
    new = float(new_metrics.get("mae", 1e9))
    if old <= 0:
        return True
    rel = (old - new) / old
    return rel >= min_improvement_pct


# -------- Persistencia (modelo + registry) --------

def save_artifacts(pipe: object, metrics: dict) -> ModelRegistry:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    version = ts
    path = OUT_DIR / f"eta_xgb_pipeline_{version}.joblib"
    joblib.dump(pipe, path)

    reg = ModelRegistry(
        name=MODEL_NAME,
        version=version,
        path=str(path),
        created_at=datetime.now(timezone.utc),
        metrics=metrics,
        training={
            "rows": int(getattr(pipe, "n_rows_", 0))  # opcional
        },
        status="staging",
        notes="Auto retrain job",
    )
    register_model(reg)
    return reg


# -------- Entry point --------

def run_retrain(
    *,
    use_base_csv: bool = True,
    since_days: int = 30,
    limit_new: Optional[int] = None,
    min_improvement_pct: float = 0.03,
    auto_activate: bool = True,
) -> dict:
    df = merge_datasets(base_csv=use_base_csv,
                        since_days=since_days, limit=limit_new)
    if df.empty:
        return {"status": "no_data", "message": "No hay filas para entrenar"}

    pipe, metrics = train_with_data(df)

    current = load_active_metrics()
    improved = is_improved(
        metrics, current, min_improvement_pct=min_improvement_pct)

    reg = save_artifacts(pipe, metrics)

    if auto_activate and improved:
        set_active(MODEL_NAME, reg.version)

    return {
        "status": "ok",
        "version": reg.version,
        "metrics": metrics,
        "improved": improved,
        "activated": bool(auto_activate and improved),
    }


if __name__ == "__main__":
    # Modo CLI simple (puedes cambiar por argparse si quieres)
    result = run_retrain(
        use_base_csv=True,
        since_days=30,
        limit_new=None,
        min_improvement_pct=0.03,
        auto_activate=True,
    )
    print(json.dumps(result, indent=2))
