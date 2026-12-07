"""Verifikasi cepat: panel tetap, persen terkelola, patahan nol/kosong, sentinel, identitas kolom."""
import numpy as np
import pandas as pd

c = pd.read_parquet("data/raw/capaian.parquet")
num_cols = [x for x in c.columns if x.startswith(("jml_", "persen_"))]
c[num_cols] = c[num_cols].apply(pd.to_numeric, errors="coerce")
c["key"] = c["nama_kabkota"].str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
dup = c.duplicated(["tahun_file", "key"]).sum()
print(f"Duplikat kunci (kab/kota saja): {dup}")

years = sorted(c["tahun_file"].unique())
panel = set.intersection(*[set(g) for _, g in c.groupby("tahun_file")["key"]])
p = c[c["key"].isin(panel)]
print(f"\nPanel 5 tahun (kunci kab/kota saja): {len(panel)} daerah")

g = p.groupby("tahun_file")
out = pd.DataFrame({
    "timbulan_juta_ton": g["jml_timbulan_tahun"].sum() / 1e6,
    "kelola_berbobot_%": g.apply(lambda d: np.average(d["persen_kelola"], weights=d["jml_timbulan_tahun"])),
    "kelola_median_%": g["persen_kelola"].median(),
}).round(2)
print(out)

print("\n% baris bernilai 0 per tahun (seluruh data Capaian):")
zero_cols = ["jml_pengurangan_tahun", "jml_penanganan_tahun", "jml_daur_ulang", "jml_bahan_baku"]
print(((c[zero_cols] == 0).groupby(c["tahun_file"]).mean() * 100).round(1))

print("\nIdentitas: persen_kelola ~ 100*jml_kelola/jml_timbulan_tahun (toleransi 0,5 poin)")
calc = 100 * c["jml_kelola"] / c["jml_timbulan_tahun"]
print(((calc - c["persen_kelola"]).abs() <= 0.5).groupby(c["tahun_file"]).mean().round(3))

print("\nIdentitas: jml_kelola ~ pengurangan + penanganan (rtol 1%, atol 1 ton)")
ok = np.isclose(c["jml_kelola"], c["jml_pengurangan_tahun"] + c["jml_penanganan_tahun"], rtol=0.01, atol=1)
print(pd.Series(ok).groupby(c["tahun_file"]).mean().round(3))

print("\nLokasi nilai 99999.99 per tabel dan kolom:")
for t in ("capaian", "komposisi", "rth", "sumber", "timbulan"):
    d = pd.read_parquet(f"data/raw/{t}.parquet")
    d = d.drop(columns=[x for x in d.columns if x in ("sumber_file", "waktu_muat")])
    hit = d.apply(pd.to_numeric, errors="coerce").eq(99999.99).sum()
    hit = hit[hit > 0]
    print(t, hit.to_dict() if len(hit) else "-")