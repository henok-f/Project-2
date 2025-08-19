# test_loader.py
from data_loader import load_data
import pandas as pd

df = load_data()

print("\n=== LOADED DATA (after cleaning) ===")
print(f"Rows: {len(df):,}")
print(f"Columns ({len(df.columns)}): {list(df.columns)}")

must_have = ["company", "model"]
print("Essentials present?:", all(c in df.columns for c in must_have))

# Show non-null counts for key numeric columns
key_cols = ["price_usd","horsepower","top_speed_kmh","zero_to_100_kmh_s","capacity_cc","battery_kwh","torque_nm","seats","hp_per_$k"]
present = [c for c in key_cols if c in df.columns]
print("\nNon-null counts of key columns:")
print(df[present].notna().sum())

# Peek at a few cleaned values (random 5 rows where numbers exist)
def sample_col(col):
    if col in df.columns:
        s = df[col].dropna()
        if len(s) > 0:
            return s.sample(min(5, len(s)), random_state=1).tolist()
    return []

print("\nSample values (cleaned):")
for c in ["price_usd","horsepower","top_speed_kmh","zero_to_100_kmh_s","capacity_cc","battery_kwh","torque_nm","seats","fuel_type"]:
    if c in df.columns:
        print(f"- {c}: {sample_col(c)}")

# Head
print("\nHead (5 rows):")
print(df.head(5).to_string(index=False))
