"""Skenario potensi pengurangan sampah makanan (keputusan.md bagian 5).

potensi (ton/tahun) = timbulan tahunan x porsi sisa makanan x porsi dikompos.
Tahun 2024, hanya daerah komposisi_valid dengan sisa makanan terisi dan timbulan > 0.
Porsi dikompos 10%, 30%, 50% adalah ASUMSI, bukan prediksi. Tidak ada ekstrapolasi ke daerah lain.

Keluaran (data/gold): skenario_potensi (daerah x skenario), skenario_provinsi, skenario_ringkasan.
Jalankan dari root repo: python src/wastewise/analysis/scenario.py
"""
from __future__ import annotations

import pandas as pd
from common import GOLD, cek, save

TAHUN = 2024
PORSI_KOMPOS_PCT = (10, 30, 50)
CATATAN = "perkiraan pada asumsi tertentu, bukan target dan bukan ramalan"


def build_base() -> tuple[pd.DataFrame, dict]:
    """Daerah yang tercakup beserta jumlah daerah di tiap langkah penyaringan."""
    kom = pd.read_csv(GOLD / "fact_komposisi.csv")
    kom = kom[kom["tahun"] == TAHUN][["id_kabkota", "Sisa Makanan"]]
    cap = pd.read_csv(GOLD / "fact_capaian.csv")
    cap = cap[cap["tahun"] == TAHUN][["id_kabkota", "jml_timbulan_tahun"]]
    dim = pd.read_csv(GOLD / "dim_wilayah.csv", usecols=["id_kabkota", "provinsi", "kabkota"])

    n = {"komposisi_valid": len(kom), "capaian": len(cap)}
    kom = kom.dropna(subset=["Sisa Makanan"])
    n["sisa_makanan_terisi"] = len(kom)
    base = kom.merge(cap, on="id_kabkota", how="inner", validate="1:1")
    n["ada_di_capaian"] = len(base)
    base = base[base["jml_timbulan_tahun"] > 0]
    n["tercakup"] = len(base)

    base = base.merge(dim, on="id_kabkota", how="left", validate="1:1")
    base = base.rename(columns={"jml_timbulan_tahun": "timbulan_ton", "Sisa Makanan": "sisa_makanan_pct"})
    base["tahun"] = TAHUN
    base["sisa_makanan_ton"] = base["timbulan_ton"] * base["sisa_makanan_pct"] / 100
    cols = ["id_kabkota", "provinsi", "kabkota", "tahun", "timbulan_ton", "sisa_makanan_pct", "sisa_makanan_ton"]
    return base[cols], n


def build_long(base: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per daerah x skenario (vektor, tanpa loop)."""
    out = base.merge(pd.DataFrame({"porsi_kompos_pct": PORSI_KOMPOS_PCT}), how="cross")
    out["potensi_ton"] = out["sisa_makanan_ton"] * out["porsi_kompos_pct"] / 100
    out["asumsi"] = "porsi dikompos " + out["porsi_kompos_pct"].astype(str) + "% (asumsi)"
    return out


def summarise(long: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Jumlah daerah, timbulan, sisa makanan, dan potensi per kelompok."""
    g = long.groupby(by)
    out = g.agg(n_daerah=("id_kabkota", "nunique"), timbulan_tercakup_ton=("timbulan_ton", "sum"),
                sisa_makanan_ton=("sisa_makanan_ton", "sum"), potensi_ton=("potensi_ton", "sum")).reset_index()
    out["potensi_pct_timbulan_tercakup"] = 100 * out["potensi_ton"] / out["timbulan_tercakup_ton"]
    return out


def main() -> None:
    base, n = build_base()
    long = build_long(base)
    ring = summarise(long, ["porsi_kompos_pct"])
    ring["n_daerah_capaian_2024"] = n["capaian"]
    ring["pct_daerah_tercakup"] = 100 * ring["n_daerah"] / n["capaian"]
    ring["catatan"] = CATATAN
    prov = summarise(long, ["provinsi", "porsi_kompos_pct"])

    print("Pemeriksaan terhadap angka terverifikasi:")
    cek("komposisi valid 2024", n["komposisi_valid"], 295)
    cek("capaian 2024", n["capaian"], 355)
    cek("potensi 10% x 5 = potensi 50%",
        bool((ring.set_index("porsi_kompos_pct").loc[50, "potensi_ton"] / 5
              - ring.set_index("porsi_kompos_pct").loc[10, "potensi_ton"]) ** 2 < 1e-6), True)
    print("\nDaerah per langkah:", n)
    print("\nRingkasan (ton/tahun, hanya daerah yang tercakup):")
    print(ring.drop(columns="catatan").round(2).to_string(index=False))
    print(f"\nProvinsi tercakup: {prov['provinsi'].nunique()} | daerah per provinsi: "
          f"{prov[prov['porsi_kompos_pct'] == 10]['n_daerah'].describe()[['min', '50%', 'max']].tolist()}")
    print()
    save(long.round(3), "skenario_potensi")
    save(prov.round(3), "skenario_provinsi")
    save(ring.round(3), "skenario_ringkasan")


if __name__ == "__main__":
    main()