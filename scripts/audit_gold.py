"""Audit data/gold: bentuk, kunci, nilai tidak sah, integritas referensi; tulis draf kamus.

Jalankan dari root repo: python scripts/audit_gold.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

GOLD = Path("data/gold")
OUT = Path("docs/kamus_data_draft.md")
SENTINEL = 99999.99


def read_any(path: Path) -> pd.DataFrame:
    """Baca CSV atau Parquet."""
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


def audit(df: pd.DataFrame) -> list[str]:
    """Daftar masalah yang ditemukan pada satu tabel gold."""
    issues = []
    key = [c for c in ("id_kabkota", "tahun") if c in df.columns]
    if len(key) == 2 and df.duplicated(key).any():
        issues.append(f"DUPLIKAT kunci {key}: {int(df.duplicated(key).sum())} baris")
    num = df.select_dtypes("number")
    if num.eq(SENTINEL).any().any():
        issues.append("MASIH ADA nilai 99999.99")
    if np.isinf(num).any().any():
        issues.append("ADA nilai tak hingga (inf)")
    neg = (num < 0).sum()
    if neg.any():
        issues.append(f"ADA nilai negatif: {neg[neg > 0].to_dict()}")
    pct = [c for c in num.columns if "persen" in c.lower()]
    over = {c: int((num[c] > 100).sum()) for c in pct if (num[c] > 100).any()}
    if over:
        issues.append(f"INFO persen > 100 (wajar bila diberi bendera): {over}")
    return issues


def main() -> None:
    files = sorted(p for p in GOLD.iterdir() if p.suffix in {".csv", ".parquet"})
    assert files, f"Tidak ada file di {GOLD}"
    tables = {p.stem: read_any(p) for p in files}
    ref = set(tables["dim_wilayah"]["id_kabkota"]) if "dim_wilayah" in tables else None

    md = ["# Draf kamus data gold (otomatis, isi kolom Arti dan Satuan manual)", ""]
    for name, df in tables.items():
        print(f"\n=== {name}: {df.shape[0]} baris x {df.shape[1]} kolom")
        issues = audit(df)
        if ref is not None and "id_kabkota" in df.columns and name != "dim_wilayah":
            orphan = int((~df["id_kabkota"].isin(ref)).sum())
            if orphan:
                issues.append(f"{orphan} baris id_kabkota tidak ada di dim_wilayah")
        print("\n".join(f"  - {i}" for i in issues) or "  (tidak ada masalah)")

        md += [f"## {name} ({len(df)} baris)", "",
               "| kolom | tipe | % kosong | contoh | arti | satuan | status |", "|---|---|---|---|---|---|---|"]
        for c in df.columns:
            ex = df[c].dropna().iloc[0] if df[c].notna().any() else ""
            md.append(f"| {c} | {df[c].dtype} | {df[c].isna().mean() * 100:.1f} | {ex} |  |  | perlu dicek |")
        md.append("")
    OUT.write_text("\n".join(md), encoding="utf-8")
    print(f"\nDraf kamus: {OUT}")


if __name__ == "__main__":
    main()