"""Bangun config/file_registry.csv dari data/source/<tahun>/*.xlsx."""
from pathlib import Path

import pandas as pd

SOURCE = Path("data/source")
OUT = Path("config/file_registry.csv")
TABLES = ("capaian", "komposisi", "rth", "sumber", "timbulan")


def classify(filename: str) -> str:
    """Petakan nama file ke satu tabel; error jika nol atau lebih dari satu cocok."""
    hits = [t for t in TABLES if t in filename.lower()]
    if len(hits) != 1:
        raise ValueError(f"Nama file ambigu/tidak dikenali: {filename} -> {hits}")
    return hits[0]


def build_registry() -> pd.DataFrame:
    rows = [
        {"tabel": classify(p.name), "tahun": int(p.parent.name),
         "path": p.as_posix(), "file": p.name}
        for p in sorted(SOURCE.glob("*/*.xls*"))
        if not p.name.startswith("~$")  # lewati file temp Excel yang sedang terbuka
    ]
    reg = pd.DataFrame(rows)
    counts = reg.groupby(["tabel", "tahun"]).size()
    assert len(counts) == 25 and (counts == 1).all(), counts[counts != 1]
    return reg


if __name__ == "__main__":
    reg = build_registry()
    reg.to_csv(OUT, index=False)
    print(reg.pivot(index="tabel", columns="tahun", values="file").notna().astype(int))