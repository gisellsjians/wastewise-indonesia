"""Dekomposisi patahan 2023 pada panel tetap (porsi komponen terhadap timbulan)."""
import pandas as pd

c = pd.read_parquet("data/raw/capaian.parquet")
cols = [x for x in c.columns if x.startswith("jml_")]
c[cols] = c[cols].apply(pd.to_numeric, errors="coerce")
c["key"] = c["nama_kabkota"].str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
panel = set.intersection(*[set(g) for _, g in c.groupby("tahun_file")["key"]])
p = c[c["key"].isin(panel)]

comp = ["jml_pengurangan_tahun", "jml_penanganan_tahun", "jml_daur_ulang", "jml_bahan_baku",
        "jml_sampah_tpa_sanitary_control", "jml_sampah_tpa_open_dumping"]
g = p.groupby("tahun_file")
print(f"Panel: {len(panel)} daerah\n\n% komponen terhadap timbulan (berbobot):")
print(g[comp].sum().div(g["jml_timbulan_tahun"].sum(), axis=0).mul(100).round(1).to_string())
print("\n% baris bernilai 0:")
print(p[comp].eq(0).groupby(p["tahun_file"]).mean().mul(100).round(1).to_string())
print("\n% baris kosong:")
print(p[comp].isna().groupby(p["tahun_file"]).mean().mul(100).round(1).to_string())