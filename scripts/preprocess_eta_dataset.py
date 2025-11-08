import unicodedata
import re

import numpy as np
import pandas as pd

raw_dataset_path = "./app/ml/data/raw/raw-delivery-dataset.csv"
processed_dataset_path = "./app/ml/data/delivery-dataset.csv"

date_columns = [
    "order_date",
    "time_orderd",
    "time_order_picked",
]

time_taken_column = "time_taken_min"

location_columns = [
    "restaurant_latitude",
    "restaurant_longitude",
    "delivery_location_latitude",
    "delivery_location_longitude",
]

age_column = "delivery_person_age"  # reemplazar nulos por promedio

# Los ids no aportan valor predictivo
# vehicle_condition tiene muchos nulos y no aporta valor
# type_of_order y type_of_vehicle tienen muchos nulos y no aportan valor
# multiple_deliveries no es relevante para el contexto actual
# city no aporta valor predictivo
columns_to_drop = [
    "id",
    "delivery_person_id",
    "delivery_person_ratings",
    "vehicle_condition",
    "type_of_order",
    "type_of_vehicle",
    "multiple_deliveries",
    "city"
]

_BAD_WEATHER = ("cloudy", "windy", "fog", "stormy", "sandstorm")

_TRAFFIC_MAP = {"low": 0, "medium": 1, "high": 2, "jam": 3}

_HOUR_RANGES = {
    (0, 4): "late_night",
    (4, 8): "early_morning",
    (8, 12): "morning",
    (12, 16): "afternoon",
    (16, 20): "evening",
    (20, 24): "night",
}


def to_snake_case(text) -> str:
    # quitar tildes
    text = "".join(c for c in unicodedata.normalize(
        "NFKD", text) if not unicodedata.combining(c))
    # reemplazar separadores/ruido por guiones bajos
    text = re.sub(r"[^0-9a-zA-Z]+", "_", text).strip("_")
    return text.lower()


# Calcular distancia entre dos puntos geográficos usando la fórmula de Haversine
def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0

    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = np.sin(dlat / 2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    return R * c


def combine_date_time(date_series, time_series):
    if date_series is None or time_series is None:
        return pd.NaT

    # asegura datetime en ambos
    d = pd.to_datetime(date_series, errors="coerce")
    t = pd.to_datetime(time_series, errors="coerce")

    # si t trae una fecha dummy, nos quedamos con la parte de hora
    tt = t.dt.time
    out = pd.to_datetime(d.dt.date.astype(str) + " " +
                         tt.astype(str), errors="coerce")
    return out


def fill_missing_time_ordered(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    valid_mask = x["time_orderd"].notna() & x["time_order_picked"].notna()

    if valid_mask.any():
        avg_prep_time = (
            x.loc[valid_mask, "time_order_picked"] -
            x.loc[valid_mask, "time_orderd"]
        ).dt.total_seconds().mean() / 60

        if pd.isna(avg_prep_time):
            avg_prep_time = 15.0
    else:
        avg_prep_time = 15.0

    mask = x["time_orderd"].isna()
    x.loc[mask, "time_orderd"] = (
        x.loc[mask, "time_order_picked"] -
        pd.to_timedelta(avg_prep_time, unit="s")
    )

    x["time_orderd"] = x["time_orderd"].dt.floor("min")
    x["time_order_picked"] = x["time_order_picked"].dt.floor("min")

    return x


def normalize_weather_condition(weather_series: pd.Series):
    x = weather_series.copy()

    x = x.fillna("unknown")

    x = x.astype(str).str.lower().str.strip()
    x = x.str.replace(r"\s+", " ", regex=True)
    x = x.str.replace("conditions", "", regex=False).str.replace(
        "condition", "", regex=False).str.strip()

    x = x.str.replace("nan", "unknown", regex=False)

    return x


def is_bad_weather(weather_series: pd.Series) -> pd.Series:
    x = weather_series.astype(str).str.lower()

    return x.apply(lambda w: int(any(bw in w for bw in _BAD_WEATHER)))


def encode_traffic(traffic_series: pd.Series) -> pd.Series:
    x = traffic_series.astype(str).str.lower().str.strip()
    return x.map(_TRAFFIC_MAP).fillna(-1).astype(int)


def normalize_festival(festival_series: pd.Series) -> pd.Series:
    x = festival_series.astype(str).str.lower().str.strip()
    return x.map({"yes": 1, "no": 0}).fillna(0).astype(int)


def min_max_scale(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")

    min_val = s.min(skipna=True)
    max_val = s.max(skipna=True)

    if pd.isna(min_val) or pd.isna(max_val) or min_val == max_val:
        return pd.Series(np.nan, index=s.index)

    return (s - min_val) / (max_val - min_val)


def main():
    print("[INFO] Loading raw dataset...")
    df = pd.read_csv(raw_dataset_path, low_memory=False,
                     na_values=["NaN", "nan", "None", ""])

    # 1. Normalizar encabezados
    df.columns = [to_snake_case(col) for col in df.columns]
    print(f"[OK] Columnas normalizadas ({len(df.columns)})")

    # 2. Eliminar columnas innecesarias si existen
    cols_before = len(df.columns)
    df.drop(columns=[c for c in columns_to_drop if c in df.columns],
            inplace=True, errors="ignore")
    print(f"[OK] Columnas eliminadas: {cols_before - len(df.columns)}")

    # 3. Convertir columnas de fecha/hora
    df["order_date"] = pd.to_datetime(
        df["order_date"], format="%d-%m-%Y", errors="coerce", utc=True)

    df["time_orderd"] = pd.to_datetime(
        df["time_orderd"], format="%H:%M:%S", errors="coerce", utc=True)

    df["time_order_picked"] = pd.to_datetime(
        df["time_order_picked"], format="%H:%M:%S", errors="coerce", utc=True)

    print("[OK] Columnas de fecha/hora convertidas")

    # 4. Convertir columna de minutos a numérico
    if time_taken_column in df.columns:
        df["time_taken_min"] = (
            df[time_taken_column]
            .astype(str)
            .str.extract(r"(-?\d+(?:[.,]\d+)?)")[0]
            .str.replace(",", ".")
            .astype(float)
        )
        print("[OK] Columna 'time_taken_min' creada y normalizada")

    # 5. Convertir coordenadas a numéricas
    for col in location_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # 6. Rellenar edades faltantes con el promedio
    if age_column in df.columns:
        df[age_column] = pd.to_numeric(df[age_column], errors="coerce")
        mean_age = int(round(df[age_column].mean(skipna=True)))

        df[age_column] = df[age_column].fillna(mean_age).astype(int)
        print(
            f"[OK] Nulos en '{age_column}' reemplazados por promedio ({mean_age:.2f})")

    # 7. Rellenar 'time_orderd' faltante
    df = fill_missing_time_ordered(df)
    print("[OK] Nulos en 'time_orderd' rellenados")

    # 8. Agregar derivados temporales
    df["order_datetime"] = combine_date_time(
        df["order_date"], df["time_orderd"])
    df["order_hour"] = df["order_datetime"].dt.hour

    df["pickup_datetime"] = combine_date_time(
        df["order_date"], df["time_order_picked"])
    df["pickup_hour"] = df["pickup_datetime"].dt.hour

    df["order_day_of_week"] = df["order_datetime"].dt.dayofweek
    df["is_weekend"] = df["order_day_of_week"].isin([5, 6]).astype(int)

    df["prep_time_min"] = (
        df["pickup_datetime"] - df["order_datetime"]
    ).dt.total_seconds() / 60.0
    df["prep_time_min"] = df["prep_time_min"].clip(lower=0)

    # Ciclar días de la semana
    df["order_day_of_week_sin"] = np.sin(
        2 * np.pi * df["order_day_of_week"] / 7)
    df["order_day_of_week_cos"] = np.cos(
        2 * np.pi * df["order_day_of_week"] / 7)

    # Organizar horas en rangos
    def map_hour_range(hour):
        for (start, end), label in _HOUR_RANGES.items():
            if start <= hour < end:
                return label
        return "unknown"

    df["order_hour_range"] = df["order_hour"].apply(map_hour_range)

    # Diferencia entre orden y recogida en minutos
    df["time_diff_order_pickup"] = (
        df["pickup_datetime"] - df["order_datetime"]
    ).dt.total_seconds() / 60.0
    df["time_diff_order_pickup"] = df["time_diff_order_pickup"].clip(lower=0)

    print("[OK] Derivados temporales agregados")

    # 9. Calcular distancia Haversine
    lat_o = pd.to_numeric(df["restaurant_latitude"], errors="coerce")
    lon_o = pd.to_numeric(df["restaurant_longitude"], errors="coerce")
    lat_d = pd.to_numeric(df["delivery_location_latitude"], errors="coerce")
    lon_d = pd.to_numeric(df["delivery_location_longitude"], errors="coerce")

    df["distance_km"] = haversine_km(lat_o, lon_o, lat_d, lon_d)
    df["distance_km"] = df["distance_km"].clip(upper=40)
    df["lat_diff"] = (lat_d - lat_o)
    df["lon_diff"] = (lon_d - lon_o)

    # Cálculo del bearing (dirección) entre dos puntos
    df["bearing_deg"] = np.degrees(np.arctan2(
        np.sin(np.radians(df["delivery_location_longitude"] - df["restaurant_longitude"])) *
        np.cos(np.radians(df["delivery_location_latitude"])),
        np.cos(np.radians(df["restaurant_latitude"])) *
        np.sin(np.radians(df["delivery_location_latitude"])) -
        np.sin(np.radians(df["restaurant_latitude"])) *
        np.cos(np.radians(df["delivery_location_latitude"])) *
        np.cos(np.radians(
            df["delivery_location_longitude"] - df["restaurant_longitude"]))
    ))

    print("[OK] Distancia Haversine calculada")

    # 10. Normalizar condiciones climáticas
    df["weatherconditions"] = normalize_weather_condition(
        df["weatherconditions"])
    df["is_bad_weather"] = is_bad_weather(df["weatherconditions"])

    print("[OK] Condiciones climáticas normalizadas")

    # 11. Codificar tráfico
    df["road_traffic_density"] = (
        df["road_traffic_density"].fillna("unknown")
        .astype(str).str.lower().str.strip()
    )
    df["road_traffic_density"] = df["road_traffic_density"].replace(
        {"nan": "unknown", "": "unknown"})
    df["traffic_density_encoded"] = encode_traffic(df["road_traffic_density"])
    print("[OK] Tráfico codificado")

    df["weather_traffic_interaction"] = (
        df["is_bad_weather"] * df["traffic_density_encoded"]
    )

    df["weekend_traffic_interaction"] = (
        df["is_weekend"] * df["traffic_density_encoded"]
    )

    # 12. Normalizar festivales
    df["festival"] = normalize_festival(df["festival"])
    print("[OK] Festivales normalizados")

    # 13. Escalar edades
    df["delivery_person_age_scaled"] = min_max_scale(df[age_column])
    print("[OK] Edades escaladas")

    # 14. Quitar outliers en 'time_taken_min'
    df = df[df["time_taken_min"] < df["time_taken_min"].quantile(0.99)]

    # 8. Guardar CSV procesado
    df.to_csv(processed_dataset_path, index=False)
    print(f"\n[OK] Dataset guardado en: {processed_dataset_path}")


if __name__ == "__main__":
    main()
