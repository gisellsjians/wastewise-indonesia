"""Tahap Raw (bronze): 25 Excel -> 5 parquet. Nilai tidak diubah.

Hanya menambah kolom jejak: tahun_file, sumber_file, waktu_muat.
Kolom bertipe campuran dijadikan string agar tersimpan utuh di Parquet;
konversi numerik dilakukan di tahap clean.

Jalankan dari root repo: python src/wastewise/etl/load.py
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import yaml

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[3]


def load_settings(path: Path = ROOT / "config" / "settings.yaml") -> dict:
    """Baca konfigurasi proyek."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def stringify_object_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ubah kolom object (tipe campuran) ke string agar aman ditulis ke Parquet."""
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype("string")
    return df


def run() -> dict[str, pd.DataFrame]:
    """Muat semua file di registry, gabung per tabel, simpan raw + log."""
    cfg = load_settings()
    reg = pd.read_csv(ROOT / cfg["paths"]["registry"])
    assert len(reg) == cfg["expected"]["n_files"], f"Registry berisi {len(reg)} file"

    raw_dir = ROOT / cfg["paths"]["raw"]
    docs_dir = ROOT / cfg["paths"]["docs"]
    raw_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    waktu_muat = pd.Timestamp.now("UTC").floor("s")
    frames: dict[str, list[pd.DataFrame]] = {}
    schema_rows: list[dict] = []
    count_rows: list[dict] = []

    for r in reg.itertuples(index=False):
        df = pd.read_excel(
            ROOT / r.path,
            sheet_name=cfg["excel"]["sheet"],
            header=cfg["excel"]["header_row"],
        )
        schema_rows += [
            {"tabel": r.tabel, "tahun": r.tahun, "urutan": i, "kolom": c, "dtype": str(t)}
            for i, (c, t) in enumerate(df.dtypes.items())
        ]
        count_rows.append({"tabel": r.tabel, "tahun": r.tahun,
                           "n_baris": len(df), "n_kolom": df.shape[1]})

        df = stringify_object_columns(df)
        df["tahun_file"] = r.tahun   # tahun dari folder, untuk dicek vs kolom 'tahun' di dalam file
        df["sumber_file"] = r.file
        df["waktu_muat"] = waktu_muat
        frames.setdefault(r.tabel, []).append(df)

    tables = {t: pd.concat(fs, ignore_index=True, sort=False) for t, fs in frames.items()}
    for t, df in tables.items():
        df.to_parquet(raw_dir / f"{t}.parquet", index=False)

    schema = pd.DataFrame(schema_rows)
    counts = pd.DataFrame(count_rows)
    schema.to_csv(docs_dir / "skema_kolom_per_tahun.csv", index=False)
    counts.to_csv(docs_dir / "rowcount_raw.csv", index=False)

    print("\nJumlah baris per tabel x tahun:")
    print(counts.pivot(index="tabel", columns="tahun", values="n_baris").assign(
        total=lambda d: d.sum(axis=1)))
    total = int(counts["n_baris"].sum())
    print(f"\nTotal baris: {total} (slide menyebut {cfg['expected']['n_rows_slide']})")

    print("\nJumlah set kolom berbeda per tabel (1 = skema sama di semua tahun):")
    sets = schema.groupby(["tabel", "tahun"])["kolom"].apply(tuple)
    print(sets.groupby("tabel").nunique().to_string())
    return tables


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run()