"""Diagnostik: sebaran persen_kelola, proporsi nol, dan tabel sensitivitas panel."""
import pandas as pd

ket = pd.read_csv("data/gold/ketimpangan_tahun.csv")
k = ket[ket["metrik"] == "persen_kelola"][["tahun", "n_daerah", "p10", "median", "p90", "cv"]]
print(k.to_string(index=False))

cap = pd.read_csv("data/gold/fact_capaian.csv")
z = cap.groupby("tahun")["persen_kelola"].agg(n="size", n_nol=lambda s: int((s == 0).sum()))
z["pct_nol"] = (100 * z["n_nol"] / z["n"]).round(1)
print("\nBaris dengan persen_kelola = 0:")
print(z.to_string())

st = pd.read_csv("data/gold/agg_panel_sensitivitas.csv")
print("\nSensitivitas panel:")
print(st[["panel", "tahun", "n_daerah", "kelola_berbobot_pct", "kelola_median_pct"]].to_string(index=False))