"""Fungsi bersama analisis: muat gold, rata-rata berbobot, simpan, pemeriksaan."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
GOLD = ROOT / "data" / "gold"
TAHUN = [2020, 2021, 2022, 2023, 2024]
REZIM = {2020: "2020-2022", 2021: "2020-2022", 2022: "2020-2022",
         2023: "2023-2024", 2024: "2023-2024"}
W = "jml_timbulan_tahun"
COLS = ["id_kabkota", "provinsi", "kabkota", "tahun", "rezim_definisi",
        "jml_timbulan_harian", W, "persen_kelola", "persen_recycling_rate"]


def load_cfg() -> dict:
    """Baca config/settings.yaml."""
    with open(ROOT / "config" / "settings.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_capaian() -> pd.DataFrame:
    """fact_capaian + provinsi dan nama kab/kota dari dim_wilayah (provinsi dari tahun terbaru)."""
    cap = pd.read_csv(GOLD / "fact_capaian.csv")
    dim = pd.read_csv(GOLD / "dim_wilayah.csv", usecols=["id_kabkota", "provinsi", "kabkota"])
    df = cap.merge(dim, on="id_kabkota", how="left", validate="m:1")
    miss = [c for c in COLS if c not in df.columns]
    assert not miss, f"Kolom {miss} tidak ada. Tersedia: {list(df.columns)}"
    assert df["provinsi"].notna().all(), "Ada id_kabkota tanpa provinsi di dim_wilayah"
    assert not df.duplicated(["id_kabkota", "tahun"]).any(), "Duplikat kunci (id_kabkota, tahun)"
    return df[COLS].copy()


def wavg_by(df: pd.DataFrame, by, col: str, w: str = W) -> pd.Series:
    """Rata-rata `col` berbobot `w` per kelompok `by` (vektor; baris tanpa nilai atau bobot <= 0 diabaikan)."""
    d = df[df[col].notna() & (df[w] > 0)].assign(_p=lambda x: x[col] * x[w])
    g = d.groupby(by)
    return g["_p"].sum() / g[w].sum()


def save(df: pd.DataFrame, name: str) -> None:
    """Tulis CSV dan Parquet ke data/gold."""
    df.to_csv(GOLD / f"{name}.csv", index=False, encoding="utf-8")
    df.to_parquet(GOLD / f"{name}.parquet", index=False)
    print(f"  ditulis: {name} ({len(df)} baris)")


def cek(label: str, got, want) -> None:
    """Cetak pemeriksaan terhadap angka yang sudah terverifikasi."""
    print(f"  {'OK  ' if got == want else 'BEDA'} {label}: {got} (harapan {want})")