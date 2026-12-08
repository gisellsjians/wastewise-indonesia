"""Hitung angka untuk melengkapi docs/keputusan.md (tidak menyentuh hasil klaster)."""
import pandas as pd

k = pd.read_csv("data/gold/fact_komposisi.csv")
c = pd.read_csv("data/gold/fact_capaian.csv")
w = pd.read_csv("data/gold/dim_wilayah.csv")

print(k[["jumlah_baris", "jumlah_valid"]].describe(include="all").T)

k24, c24 = k[k["tahun"] == 2024], c[c["tahun"] == 2024]
m = k24.merge(c24, on="id_kabkota", suffixes=("_k", "_c"))
s = m["jumlah_baris"]
tpa = m[["jml_sampah_tpa_sanitary_control", "jml_sampah_tpa_open_dumping"]]
print(f"\n2024: komposisi {len(k24)} | capaian {len(c24)} | gabungan {len(m)}")
print(f"jumlah 95-105: {s.between(95, 105).sum()} | 99-101: {s.between(99, 101).sum()}")
print(f"TPA keduanya 0/kosong: {(tpa.fillna(0).sum(axis=1) == 0).sum()}")

n_prov = c24.merge(w, on="id_kabkota").groupby("provinsi")["id_kabkota"].nunique()
print("\nDaerah melapor per provinsi (2024):")
print(n_prov.describe().round(1).to_string())
print(n_prov.value_counts().sort_index().to_string())