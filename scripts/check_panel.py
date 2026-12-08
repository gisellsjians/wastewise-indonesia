"""Bandingkan panel 5 tahun: kunci kab/kota saja vs provinsi+kab/kota (data raw Capaian)."""
import pandas as pd

c = pd.read_parquet("data/raw/capaian.parquet")
slug = lambda s: s.str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
c["k_kab"] = slug(c["nama_kabkota"])
c["k_prov"] = slug(c["nama_provinsi"]) + "|" + c["k_kab"]


def panel(col: str) -> set:
    return set.intersection(*[set(g) for _, g in c.groupby("tahun_file")[col]])


a, b = panel("k_kab"), panel("k_prov")
extra = sorted(a - {k.split("|")[1] for k in b})
print(f"kab/kota saja: {len(a)} | provinsi+kab/kota: {len(b)} | tambahan: {len(extra)}")
for k in extra:
    print(c.loc[c["k_kab"] == k, ["tahun_file", "nama_provinsi", "nama_kabkota"]]
            .drop_duplicates().to_string(index=False), "\n")