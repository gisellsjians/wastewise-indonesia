"""Ambang efektif aturan lonjakan_timbulan dan nilai timbulan 4 daerah yang paling sering terbendera."""
import numpy as np
import pandas as pd

cap = pd.read_csv("data/gold/fact_capaian.csv")
st = pd.read_csv("data/gold/status_data_wilayah.csv")
dim = pd.read_csv("data/gold/dim_wilayah.csv")
panel = set(st.loc[st["dalam_panel_tetap"], "id_kabkota"])
p = cap[cap["id_kabkota"].isin(panel)].pivot(index="id_kabkota", columns="tahun", values="jml_timbulan_tahun")
lr = np.log(p).diff(axis=1).iloc[:, 1:]
med = lr.median()
mad = (lr - med).abs().median()
batas = 3.5 * mad / 0.6745
print(pd.DataFrame({
    "mad_log": mad, "batas_bawah": np.exp(med - batas), "batas_atas": np.exp(med + batas),
    "pct_daerah_berubah_<2%": (lr.abs() < 0.02).mean() * 100}).round(3).to_string())

nama = ["Kab. Tegal", "Kab. Kepulauan Sangihe", "Kota Cilegon", "Kota Denpasar"]
ids = dim.loc[dim["kabkota"].isin(nama), ["id_kabkota", "kabkota"]]
print("\nTimbulan tahunan (ton):")
print(p.loc[ids["id_kabkota"]].set_axis(ids["kabkota"].to_numpy()).round(0).to_string())