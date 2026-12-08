"""Peringkat dan ketimpangan (keputusan.md bagian 2).

Menulis ke data/gold: agg_provinsi_tahun, ketimpangan_tahun, ranking_kabkota_tahun.
Jalankan dari root repo: python src/wastewise/analysis/ranking.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from common import GOLD, REZIM, W, cek, load_capaian, load_cfg, save, wavg_by

METRIK = ["jml_timbulan_harian", "persen_kelola", "persen_recycling_rate"]


def bootstrap_ci(vals: np.ndarray, rng: np.random.Generator, n_boot: int) -> tuple[float, float]:
    """Interval persentil 95% untuk median (resampel dengan pengembalian). NaN bila n < 2."""
    n = len(vals)
    if n < 2:
        return np.nan, np.nan
    idx = rng.integers(0, n, size=(n_boot, n))
    lo, hi = np.percentile(np.median(vals[idx], axis=1), [2.5, 97.5])
    return float(lo), float(hi)


def build_provinsi(cap: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Agregat provinsi x tahun: berbobot vs median, interval bootstrap, ambang minimal, peringkat."""
    rng = np.random.default_rng(cfg["seed"])
    n_boot, min_n = cfg["ranking"]["bootstrap_n"], cfg["ranking"]["min_daerah_provinsi"]
    keys = ["provinsi", "tahun"]
    g = cap.groupby(keys)
    agg = pd.DataFrame({
        "n_melapor": g["id_kabkota"].nunique(),
        "timbulan_ton": g[W].sum(),
        "kelola_berbobot_pct": wavg_by(cap, keys, "persen_kelola"),
        "kelola_median_pct": g["persen_kelola"].median(),
        "recycling_berbobot_pct": wavg_by(cap, keys, "persen_recycling_rate"),
        "recycling_median_pct": g["persen_recycling_rate"].median(),
    })
    ci = {k: bootstrap_ci(v.to_numpy(), rng, n_boot) for k, v in g["persen_kelola"]}
    agg["kelola_median_ci_bawah"] = [ci[i][0] for i in agg.index]
    agg["kelola_median_ci_atas"] = [ci[i][1] for i in agg.index]
    agg = agg.reset_index()
    agg["timbulan_juta_ton"] = agg["timbulan_ton"] / 1e6
    agg["rezim_definisi"] = agg["tahun"].map(REZIM)
    agg["lolos_ambang"] = agg["n_melapor"] >= min_n
    agg["label_data"] = np.where(agg["lolos_ambang"], "peringkat_utama", "data_terbatas")
    ok = agg[agg["lolos_ambang"]]
    for col in ("kelola_berbobot_pct", "kelola_median_pct"):
        name = "peringkat_" + col.removesuffix("_pct")
        agg[name] = ok.groupby("tahun")[col].rank(ascending=False, method="min").astype("Int64")
    return agg.round(2)


def build_ketimpangan(cap: pd.DataFrame) -> pd.DataFrame:
    """Ketimpangan antardaerah per tahun: koefisien variasi dan rasio P90/P10 (NaN bila P10 <= 0)."""
    out = []
    for m in METRIK:
        g = cap.groupby("tahun")[m]
        t = pd.DataFrame({"n_daerah": g.count(), "rata_rata": g.mean(), "median": g.median(),
                          "sd": g.std(), "p10": g.quantile(0.10), "p90": g.quantile(0.90)})
        t["cv"] = t["sd"] / t["rata_rata"]
        t["p90_p10"] = np.where(t["p10"] > 0, t["p90"] / t["p10"], np.nan)
        t["p90_minus_p10"] = t["p90"] - t["p10"]
        out.append(t.drop(columns="sd").assign(metrik=m).reset_index())
    res = pd.concat(out, ignore_index=True)
    res["rezim_definisi"] = res["tahun"].map(REZIM)
    return res.round(3)


def build_ranking_kabkota(cap: pd.DataFrame) -> pd.DataFrame:
    """Peringkat dan persentil tiap kab/kota per tahun (nasional dan dalam provinsi). Persentil tinggi = lebih baik."""
    out = cap[["id_kabkota", "provinsi", "kabkota", "tahun", "rezim_definisi",
               "jml_timbulan_harian", "persen_kelola", "persen_recycling_rate"]].copy()
    for m in ("persen_kelola", "persen_recycling_rate"):
        nas, prov = out.groupby("tahun")[m], out.groupby(["tahun", "provinsi"])[m]
        out[f"peringkat_{m}"] = nas.rank(ascending=False, method="min").astype("Int64")
        out[f"persentil_{m}"] = (nas.rank(pct=True) * 100).round(1)
        out[f"peringkat_prov_{m}"] = prov.rank(ascending=False, method="min").astype("Int64")
    out["n_nasional"] = out.groupby("tahun")["id_kabkota"].transform("size")
    out["n_provinsi"] = out.groupby(["tahun", "provinsi"])["id_kabkota"].transform("size")
    return out


def main() -> None:
    cfg, cap = load_cfg(), load_capaian()
    prov = build_provinsi(cap, cfg)
    ket, rk = build_ketimpangan(cap), build_ranking_kabkota(cap)

    nas = pd.read_csv(GOLD / "agg_nasional_tahun.csv")
    p24 = prov[prov["tahun"] == 2024]
    print("Pemeriksaan terhadap angka terverifikasi:")
    cek("daerah melapor per tahun", prov.groupby("tahun")["n_melapor"].sum().tolist(),
        nas["n_daerah_melapor"].tolist())
    tot = (prov.groupby("tahun")["timbulan_ton"].sum() / 1e6).to_numpy()
    cek("timbulan nasional (juta ton)", bool(np.allclose(tot, nas["timbulan_juta_ton"], atol=0.011)), True)
    cek("2024: provinsi lolos ambang / total", (int(p24["lolos_ambang"].sum()), len(p24)), (26, 37))

    print("\nProvinsi lolos ambang per tahun:")
    print(prov.groupby("tahun")["lolos_ambang"].agg(lolos="sum", total="size").to_string())
    print("\nKetimpangan persen_kelola:")
    print(ket[ket["metrik"] == "persen_kelola"][["tahun", "n_daerah", "median", "cv", "p90_p10"]].to_string(index=False))
    print()
    save(prov, "agg_provinsi_tahun")
    save(ket, "ketimpangan_tahun")
    save(rk, "ranking_kabkota_tahun")


if __name__ == "__main__":
    main()