"""Sebaran catatan lonjakan_timbulan per tahun: jumlah, arah, dan besar rasio."""
import pandas as pd

a = pd.read_csv("data/gold/anomali_data.csv")
l = a[a["aturan"] == "lonjakan_timbulan"].copy()
l["nilai"] = pd.to_numeric(l["nilai"], errors="coerce")  # rasio timbulan thn ini / thn sebelumnya

out = l.groupby("tahun").agg(
    n=("nilai", "size"),
    naik=("nilai", lambda s: int((s > 1).sum())),
    turun=("nilai", lambda s: int((s < 1).sum())),
    rasio_min=("nilai", "min"),
    rasio_median=("nilai", "median"),
    rasio_max=("nilai", "max"),
).round(2)
out["pct_dari_133"] = (100 * out["n"] / 133).round(1)
print(out.to_string())
print("\nDaerah dengan lonjakan di >= 2 tahun:")
print(l.groupby("kabkota").size().loc[lambda s: s >= 2].sort_values(ascending=False).to_string())