"""Tren pada panel tetap (keputusan.md bagian 3).

Menulis ke data/gold: panel_kabkota, agg_panel_sensitivitas, indeks_timbulan_panel.
Jalankan dari root repo: python src/wastewise/analysis/trend.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from common import GOLD, REZIM, TAHUN, W, cek, load_capaian, save, wavg_by

SEGMEN = {"2020->2022 (rezim lama)": (2020, 2022),
          "2022->2023 (lintas rezim, info saja)": (2022, 2023),
          "2023->2024 (rezim baru)": (2023, 2024)}


def label_panel(cap: pd.DataFrame) -> pd.DataFrame:
    """Tandai panel tetap (ada di 5 tahun) dan panel longgar (ada di >= 4 dari 5 tahun)."""
    n = cap.groupby("id_kabkota")["tahun"].nunique()
    out = cap.assign(n_tahun_ada=cap["id_kabkota"].map(n))
    out["dalam_panel_tetap"] = out["n_tahun_ada"] == len(TAHUN)
    out["dalam_panel_longgar"] = out["n_tahun_ada"] >= len(TAHUN) - 1
    return out


def summarise(df: pd.DataFrame, label: str) -> pd.DataFrame:
    """Ringkasan per tahun: timbulan, persen terkelola dan recycling (berbobot dan median)."""
    g = df.groupby("tahun")
    out = pd.DataFrame({
        "n_daerah": g["id_kabkota"].nunique(),
        "timbulan_juta_ton": g[W].sum() / 1e6,
        "kelola_berbobot_pct": wavg_by(df, "tahun", "persen_kelola"),
        "kelola_median_pct": g["persen_kelola"].median(),
        "recycling_berbobot_pct": wavg_by(df, "tahun", "persen_recycling_rate"),
        "recycling_median_pct": g["persen_recycling_rate"].median(),
    }).reset_index()
    out.insert(0, "panel", label)
    out["rezim_definisi"] = out["tahun"].map(REZIM)
    return out.round(2)


def build_indeks(tetap: pd.DataFrame) -> pd.DataFrame:
    """Indeks timbulan (2020 = 100): total panel dan median indeks per daerah."""
    base = tetap[tetap["tahun"] == TAHUN[0]].set_index("id_kabkota")[W]
    d = tetap.assign(indeks=100 * tetap[W] / tetap["id_kabkota"].map(base))
    tot = d.groupby("tahun")[W].sum()
    out = pd.DataFrame({"indeks_total": 100 * tot / tot.loc[TAHUN[0]],
                        "indeks_median_daerah": d.groupby("tahun")["indeks"].median()})
    return out.round(1).reset_index()


def print_arah(sens: pd.DataFrame) -> None:
    """Bandingkan arah perubahan panel tetap vs longgar per segmen (kesimpulan berubah = dilaporkan)."""
    for kolom in ("kelola_berbobot_pct", "kelola_median_pct"):
        p = sens.pivot(index="panel", columns="tahun", values=kolom)
        for nama, (a, b) in SEGMEN.items():
            d = (p[b] - p[a]).round(2)
            sama = "sama" if np.sign(d["tetap"]) == np.sign(d["longgar"]) else "BEDA"
            print(f"  {kolom:20s} {nama:38s} tetap {d['tetap']:+.2f} | longgar {d['longgar']:+.2f} | arah {sama}")


def main() -> None:
    cap = label_panel(load_capaian())
    tetap, longgar = cap[cap["dalam_panel_tetap"]], cap[cap["dalam_panel_longgar"]]
    sens = pd.concat([summarise(tetap, "tetap"), summarise(longgar, "longgar")], ignore_index=True)

    ref = pd.read_csv(GOLD / "agg_panel_tren.csv")
    t = sens[sens["panel"] == "tetap"].reset_index(drop=True)
    print("Pemeriksaan terhadap agg_panel_tren (gold):")
    cek("daerah panel tetap", int(tetap["id_kabkota"].nunique()), 133)
    for kolom in ("n_daerah", "timbulan_juta_ton", "kelola_berbobot_pct", "kelola_median_pct"):
        cek(kolom, bool(np.allclose(t[kolom], ref[kolom], atol=0.011)), True)

    print(f"\nPanel longgar: {longgar['id_kabkota'].nunique()} daerah "
          f"(n per tahun: {sens[sens['panel'] == 'longgar']['n_daerah'].tolist()})")
    print("\nArah perubahan, panel tetap vs longgar:")
    print_arah(sens)
    print()
    cols = ["id_kabkota", "provinsi", "kabkota", "tahun", "rezim_definisi", W,
            "persen_kelola", "persen_recycling_rate", "n_tahun_ada", "dalam_panel_tetap", "dalam_panel_longgar"]
    save(longgar[cols], "panel_kabkota")
    save(sens, "agg_panel_sensitivitas")
    save(build_indeks(tetap), "indeks_timbulan_panel")


if __name__ == "__main__":
    main()