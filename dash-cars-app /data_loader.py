# data_loader.py
from __future__ import annotations
import os
import re
import math
import pandas as pd
import numpy as np

# ---------- Helpers ----------
def _norm(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"\s+", "_", s)
    s = s.replace("/", "_").replace("-", "_")
    s = s.replace("(", "").replace(")", "")
    s = re.sub(r"_+", "_", s)
    return s

def _extract_first_number(s: str) -> float | None:
    m = re.search(r"([-+]?\d+(?:\.\d+)?)", s)
    return float(m.group(1)) if m else None

def _clean_price(x) -> float | None:
    if pd.isna(x):
        return None
    s = str(x).strip().lower().replace(",", "")
    # 45k style
    m = re.search(r"(\d+(?:\.\d+)?)\s*k\b", s)
    if m:
        return float(m.group(1)) * 1000.0
    # general: strip non-numeric except . and -
    m = _extract_first_number(s)
    return float(m) if m is not None else None

def _clean_hp(x) -> float | None:
    if pd.isna(x):
        return None
    s = str(x).lower()
    m = _extract_first_number(s)
    return float(m) if m is not None else None

def _clean_top_speed_kmh(x) -> float | None:
    if pd.isna(x):
        return None
    s = str(x).strip().lower().replace(",", "")
    val = _extract_first_number(s)
    if val is None:
        return None
    # Convert mph->km/h if explicitly labeled
    if "mph" in s and "km" not in s:
        return float(val) * 1.60934
    return float(val)  # assume already km/h

def _clean_accel_0_100(x) -> float | None:
    if pd.isna(x):
        return None
    s = str(x).lower()
    val = _extract_first_number(s)
    return float(val) if val is not None else None  # seconds

def _clean_capacity(x) -> tuple[float | None, float | None]:
    """
    Returns (capacity_cc, battery_kwh)
    - "1998 cc" -> (1998, None)
    - "1.6 L"   -> (1600, None)
    - "82 kWh"  -> (None, 82)
    """
    if pd.isna(x):
        return None, None
    s = str(x).strip().lower().replace(",", "")
    # battery
    if "kwh" in s:
        m = _extract_first_number(s)
        return (None, float(m)) if m is not None else (None, None)
    # liters -> cc
    if re.search(r"\b(\d+(?:\.\d+)?)\s*l\b", s):
        m = _extract_first_number(s)
        return (float(m) * 1000.0, None) if m is not None else (None, None)
    # plain cc
    m = _extract_first_number(s)
    return (float(m), None) if m is not None else (None, None)

def _clean_torque_nm(x) -> float | None:
    if pd.isna(x):
        return None
    s = str(x).strip().lower()
    val = _extract_first_number(s)
    if val is None:
        return None
    # lb-ft to Nm
    if "lb" in s or "lb-ft" in s or "lbft" in s:
        return float(val) * 1.35582
    return float(val)

def _clean_seats(x) -> float | None:
    if pd.isna(x):
        return None
    m = _extract_first_number(str(x))
    return float(m) if m is not None else None

def _norm_fuel(val: str | float | int | None) -> str | None:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    s = str(val).strip().lower()
    if s in {"petrol", "gasoline", "gas", "benzine", "benzin"}:
        return "Petrol"
    if s in {"diesel"}:
        return "Diesel"
    if s in {"electric", "ev", "bev"}:
        return "Electric"
    if s in {"hybrid", "phev", "hev", "plug_in_hybrid", "plug-in hybrid", "plug_in hybrid", "plugin_hybrid"}:
        return "Hybrid"
    # default: title-case the original
    return s.title()

# ---------- Canonical mapping (after _norm) ----------
CANON = {
    # Your actual headers normalized
    "company_names": "company",
    "cars_names": "model",
    "engines": "engine_type",
    "capacity_cc": "capacity_cc",
    "horsepower": "horsepower",
    "total_speed": "top_speed_kmh",
    "performance0_100_km_h": "zero_to_100_kmh_s",
    "cars_prices": "price_usd",
    "fuel_types": "fuel_type",
    "seats": "seats",
    "torque_nm": "torque_nm",
    "torque": "torque_nm",

    # Extras / future-proof
    "car_company_names": "company",
    "car_company_name": "company",
    "car_models": "model",
    "engine_types": "engine_type",
    "cc_battery_capacity": "capacity_cc",
    "battery_capacity": "battery_kwh",
    "capacity_kwh": "battery_kwh",
    "cc": "capacity_cc",
    "price_usd": "price_usd",
    "price_in_usd": "price_usd",
    "top_speed": "top_speed_kmh",
    "top_speed_km_h": "top_speed_kmh",
    "top_speed_kmh": "top_speed_kmh",
    "0_100_kmh_s": "zero_to_100_kmh_s",
    "0_100_s": "zero_to_100_kmh_s",
    "fuel_type": "fuel_type",
}

# ---------- Loader ----------
def load_data() -> pd.DataFrame:
    data_path = os.getenv("CARS_CSV_PATH", "data/cars.csv")

    # Robust read: utf-8 then latin1
    try:
        df = pd.read_csv(data_path, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(data_path, encoding="latin1")

    original_cols = list(df.columns)
    df.columns = [_norm(c) for c in df.columns]

    # Map columns to canon
    df = df.rename(columns={c: CANON.get(c, c) for c in df.columns})

    # --- Parse & clean key columns ---
    # Company / model must exist (we won't drop yet)
    if "company" not in df.columns:
        raise ValueError(f"'company' column not found. Original headers: {original_cols} | Normalized: {list(df.columns)}")
    if "model" not in df.columns:
        raise ValueError(f"'model' column not found. Original headers: {original_cols} | Normalized: {list(df.columns)}")

    # Price
    if "price_usd" in df.columns:
        df["price_usd"] = df["price_usd"].apply(_clean_price)

    # HP
    if "horsepower" in df.columns:
        df["horsepower"] = df["horsepower"].apply(_clean_hp)

    # Top speed (km/h)
    if "top_speed_kmh" in df.columns:
        df["top_speed_kmh"] = df["top_speed_kmh"].apply(_clean_top_speed_kmh)

    # 0-100 s
    if "zero_to_100_kmh_s" in df.columns:
        df["zero_to_100_kmh_s"] = df["zero_to_100_kmh_s"].apply(_clean_accel_0_100)

    # Capacity: split cc vs kWh if possible
    battery_from_capacity = None
    if "capacity_cc" in df.columns:
        caps = df["capacity_cc"].apply(_clean_capacity)
        df["capacity_cc"] = caps.apply(lambda t: t[0])
        battery_from_capacity = caps.apply(lambda t: t[1])
    # dedicated battery?
    if "battery_kwh" in df.columns:
        df["battery_kwh"] = df["battery_kwh"].apply(lambda x: _extract_first_number(str(x)) if not pd.isna(x) else None)
    else:
        if battery_from_capacity is not None and battery_from_capacity.notna().any():
            df["battery_kwh"] = battery_from_capacity

    # Torque Nm (convert if labeled lb-ft)
    if "torque_nm" in df.columns:
        df["torque_nm"] = df["torque_nm"].apply(_clean_torque_nm)

    # Seats
    if "seats" in df.columns:
        df["seats"] = df["seats"].apply(_clean_seats)

    # Fuel normalization
    if "fuel_type" in df.columns:
        df["fuel_type"] = df["fuel_type"].apply(_norm_fuel)

    # Derive mph if km/h present
    if "top_speed_kmh" in df.columns:
        df["speed_mph"] = (pd.to_numeric(df["top_speed_kmh"], errors="coerce") * 0.621371)

    # hp per $k (only where both exist)
    if "horsepower" in df.columns and "price_usd" in df.columns:
        denom = (pd.to_numeric(df["price_usd"], errors="coerce") / 1000.0).replace(0, np.nan)
        df["hp_per_$k"] = pd.to_numeric(df["horsepower"], errors="coerce") / denom

    # Keep everything; drop duplicates on (company, model) if present
    df["company"] = df["company"].astype(str)
    df["model"] = df["model"].astype(str)
    df = df.drop_duplicates(subset=["company", "model"])

    # Final tidy numeric casting
    for col in ["price_usd","horsepower","top_speed_kmh","zero_to_100_kmh_s",
                "capacity_cc","battery_kwh","torque_nm","seats","speed_mph","hp_per_$k"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df
