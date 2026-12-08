"""Bandingkan Excel asli (Capaian, 5 tahun) dengan data/gold/fact_capaian.csv, baris per baris.

Jalankan dari root repo: python scripts/check_gold_vs_excel.py
"""
import numpy as np
import pandas as pd

TPA = ["jml_sampah_tpa_sanitary_control", "jml_sampah_tpa_open_dumping"]


def slug(s: pd.Series) -> pd.Series:
    """Kunci nama: huruf kecil, hanya a-z dan 0-9."""
    return s.astype("string").str.lower().str.replace(r"[^a-z0-9]", "", regex=True)


reg = pd.read_csv("config/file_registry.csv").query("tabel == 'capaian'")
dim = pd.read_csv("data/gold/dim_wilayah.csv")
dim["k"] = slug(dim["kabkota"])
assert dim["k"].is_unique, f"Nama kab/kota tidak unik di dim_wilayah: {dim.loc[dim['k'].duplicated(keep=False), 'kabkota'].tolist()}"

xl = []
for r in reg.itertuples():
    d = pd.read_excel(r.path, sheet_name="Data")
    d["tahun"] = r.tahun
    xl.append(d)
x = pd.concat(xl, ignore_index=True)
x["k"] = slug(x["nama_kabkota"])
x = x.merge(dim[["k", "id_kabkota"]], on="k", how="left")
print(f"Baris Excel: {len(x)} | tanpa id di dim_wilayah: {int(x['id_kabkota'].isna().sum())}")

g = pd.read_csv("data/gold/fact_capaian.csv")
m = x.merge(g, on=["id_kabkota", "tahun"], how="outer", suffixes=("_x", "_g"), indicator=True)
print("Kunci (id_kabkota, tahun):", m["_merge"].value_counts().to_dict())
both = m[m["_merge"] == "both"]

cols = [c for c in x.columns if c.startswith(("jml_", "persen_"))]
rows = []
for c in cols:
    a = pd.to_numeric(both[f"{c}_x"], errors="coerce")
    b = pd.to_numeric(both[f"{c}_g"], errors="coerce")
    beda = ~np.isclose(a, b, rtol=1e-6, atol=1e-6, equal_nan=True)
    wajar = beda & (both["tahun"] <= 2022) if c in TPA else beda & False
    rows.append({"kolom": c, "n_beda": int(beda.sum()), "beda_disengaja_tpa": int(wajar.sum()),
                 "beda_tak_terduga": int((beda & ~wajar).sum())})
res = pd.DataFrame(rows)
print(res.to_string(index=False))
print("\nTOTAL perbedaan tak terduga:", int(res["beda_tak_terduga"].sum()))

nama = ["Kab. Tegal", "Kota Cilegon", "Kota Denpasar"]
cek = x[x["nama_kabkota"].isin(nama)].pivot(index="nama_kabkota", columns="tahun", values="jml_timbulan_tahun")
print("\njml_timbulan_tahun di Excel asli (ton):")
print(cek.round(0).to_string())