"""Tahap Gold: data/clean -> data/gold (star schema sederhana + agregat panel).

Jalankan dari root repo: python src/wastewise/etl/gold.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
CLEAN, GOLD = ROOT / "data" / "clean", ROOT / "data" / "gold"


def wavg(d: pd.DataFrame, v: str, w: str) -> float:
    """Rata-rata berbobot; NaN jika tidak ada pasangan terisi."""
    m = d[v].notna() & d[w].notna() & (d[w] > 0)
    return float(np.average(d.loc[m, v], weights=d.loc[m, w])) if m.any() else np.nan


def run() -> dict[str, pd.DataFrame]:
    GOLD.mkdir(parents=True, exist_ok=True)
    cap, kom, rth = (pd.read_parquet(CLEAN / f"{t}.parquet") for t in ("capaian", "komposisi", "rth"))
    meta = ["sumber_file", "waktu_muat", "tahun_file"]

    dim_wilayah = (pd.concat([d[["id_kabkota", "provinsi", "kabkota", "id_district"]]
                              for d in (cap, kom, rth)])
                   .drop_duplicates("id_kabkota", keep="last")
                   .sort_values(["provinsi", "kabkota"]).reset_index(drop=True))
    dim_waktu = pd.DataFrame({"tahun": range(2020, 2025)})
    dim_waktu["rezim_definisi"] = np.where(dim_waktu["tahun"] <= 2022, "2020-2022", "2023-2024")

    fact_capaian = cap.drop(columns=meta + ["provinsi", "kabkota", "id_district"], errors="ignore")
    fact_komposisi = kom[kom["jumlah_valid"]].drop(
        columns=meta + ["provinsi", "kabkota", "id_district"], errors="ignore")
    fact_rth = rth.drop(columns=meta + ["provinsi", "kabkota", "id_district"], errors="ignore")

    # Agregat panel tetap (daerah yang ada di semua tahun)
    panel = set.intersection(*[set(g) for _, g in cap.groupby("tahun")["id_kabkota"]])
    p = cap[cap["id_kabkota"].isin(panel)]
    agg_panel = pd.DataFrame([
        {"tahun": y, "rezim_definisi": g["rezim_definisi"].iloc[0], "n_daerah": g["id_kabkota"].nunique(),
         "timbulan_juta_ton": g["jml_timbulan_tahun"].sum() / 1e6,
         "kelola_berbobot_pct": wavg(g, "persen_kelola", "jml_timbulan_tahun"),
         "kelola_median_pct": g["persen_kelola"].median()}
        for y, g in p.groupby("tahun")]).round(2)

    agg_nasional = (cap.groupby("tahun").agg(
        n_daerah_melapor=("id_kabkota", "nunique"),
        timbulan_juta_ton=("jml_timbulan_tahun", lambda s: s.sum() / 1e6)).round(2).reset_index())
    agg_nasional["dalam_panel_tetap"] = agg_nasional["tahun"].map(
        p.groupby("tahun")["id_kabkota"].nunique())

    out = {"dim_wilayah": dim_wilayah, "dim_waktu": dim_waktu, "fact_capaian": fact_capaian,
           "fact_komposisi": fact_komposisi, "fact_rth": fact_rth,
           "agg_panel_tren": agg_panel, "agg_nasional_tahun": agg_nasional}
    for name, df in out.items():
        df.to_parquet(GOLD / f"{name}.parquet", index=False)
        df.to_csv(GOLD / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"{name:20s} {len(df):5d} baris x {df.shape[1]} kolom")
    print("\n", agg_panel.to_string(index=False))
    return out


if __name__ == "__main__":
    run()