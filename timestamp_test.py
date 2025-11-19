#timestamp_test


import pandas as pd

# --- CSV einlesen ---
df = pd.read_csv("Test2.csv")

print("Original DataFrame:")
print(df)
print(df.dtypes)
print()

# --- Timestamps in echte Datetimes wandeln ---
df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

print("Nach Datumskonvertierung:")
print(df)
print(df.dtypes)
print()

# --- Zeitdifferenzen berechnen ---
times = df["timestamp"]
print(times)
diffs = times.diff().dt.total_seconds().fillna(0)

diffs2 = diffs.diff()

print("Zeitdifferenzen (Sekunden):")
print(diffs)
print()
print(diffs2)
print()

diffs = pd.concat([diffs.iloc[1:], diffs.iloc[:1]]).reset_index(drop=True)

print(diffs)

# --- Strecke berechnen ---
way = (df["speed"].abs() * diffs).sum()

speed= df["speed"].abs()

print(f"Berechnete Strecke: {way:.2f} cm")

print(speed)
