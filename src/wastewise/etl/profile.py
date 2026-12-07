"""Tahap Profil: periksa data raw, hasilkan docs/profil_data.md.

Hanya membaca data/raw/*.parquet dan tidak mengubah data. Semua ambang di sini
bersifat eksploratif; ambang final untuk clean ditetapkan setelah melihat hasil.

Jalankan dari root repo: python src/wastewise/etl/profile.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"

TABLES = ("capaian", "komposisi", "rth", "sumber", "timbulan")
KEYS = {  # kolom wilayah per tabel (namanya berbeda antartabel)
    "capaian": ("nama_provinsi", "nama_kabkota"),
    "timbulan": ("nama_provinsi", "nama_kabkota"),
    "rth": ("nama_provinsi", "nama_kabkota"),
    "komposisi": ("provinsi", "kabkota"),
    "sumber": ("provinsi", "kabkota"),
}
META = {"tahun", "periode", "tahun_file", "sumber_file", "waktu_muat", "id_provinsi",
        "id_district", "nama_provinsi", "nama_kabkota", "provinsi", "kabkota", "_wilayah"}
SENTINEL_MIN = 99_999
Section = tuple[str, object]


def _norm(s: pd.Series) -> pd.Series:
    """Normalisasi ringan (spasi, huruf kecil) hanya untuk kunci pemeriksaan."""
    return s.astype("string").str.replace(r"\s+", " ", regex=True).str.strip().str.lower()

def sets_by_year(d: pd.DataFrame, col: str) -> list[set]:
    """Himpunan nilai unik `col` untuk tiap tahun_file (list of set)."""
    return [set(g.dropna()) for _, g in d.groupby("tahun_file")[col]]

def load_tables() -> dict[str, pd.DataFrame]:
    """Muat 5 tabel raw dan tambah kunci sementara _wilayah.

    Jika suatu tahun memakai nama kolom wilayah berbeda, _wilayah kosong di tahun itu
    dan cakupan tahun tersebut terbaca 0 (itu sinyal untuk cek skema_kolom_per_tahun.csv).
    """
    out = {}
    for t in TABLES:
        df = pd.read_parquet(RAW / f"{t}.parquet")
        prov, kab = KEYS[t]
        df["_wilayah"] = _norm(df[prov]) + "|" + _norm(df[kab])
        out[t] = df
    return out


def numeric_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Kolom nilai -> numerik (coerce). Kembalikan juga jumlah sel gagal konversi per kolom."""
    cols = [c for c in df.columns if c not in META]
    num = df[cols].apply(pd.to_numeric, errors="coerce")
    failed = {c: int((num[c].isna() & df[c].notna()).sum()) for c in cols}
    return num, {c: n for c, n in failed.items() if n}


def check_coverage(T) -> list[Section]:
    cov = pd.DataFrame({t: d.groupby("tahun_file")["_wilayah"].nunique() for t, d in T.items()}).T
    rows = pd.DataFrame({t: d.groupby("tahun_file").size() for t, d in T.items()}).T
    inter = pd.Series({t: len(set.intersection(*sets_by_year(d, "_wilayah")))
                       for t, d in T.items()})
    return [("Baris per tabel x tahun", rows),
            ("Wilayah unik per tabel x tahun (kunci normalisasi ringan)", cov),
            ("Wilayah yang ada di SEMUA tahun, per tabel (belum dinormalisasi penuh)", inter)]

def check_missing(T, N) -> list[Section]:
    res: list[Section] = []
    for t, (num, failed) in N.items():
        yr = T[t]["tahun_file"]
        res.append((f"[{t}] % kosong per kolom x tahun", (num.isna().groupby(yr).mean() * 100).round(1).T))
        res.append((f"[{t}] % baris yang SEMUA kolom nilainya kosong",
                    (num.isna().all(axis=1).groupby(yr).mean() * 100).round(1)))
        if failed:
            res.append((f"[{t}] sel teks yang gagal jadi angka (kolom: jumlah)", failed))
    return res


def check_extremes(N) -> list[Section]:
    rows = []
    for t, (num, _) in N.items():
        for c in num.columns:
            s = num[c]
            rows.append({"tabel": t, "kolom": c, "min": s.min(), "max": s.max(),
                         "n_>=99999": int((s >= SENTINEL_MIN).sum()), "n_negatif": int((s < 0).sum())})
    ext = pd.DataFrame(rows)
    big = [num[c][num[c] >= SENTINEL_MIN] for num, _ in N.values() for c in num.columns]
    top = pd.concat(big).value_counts().head(10) if big else pd.Series(dtype=float)
    return [("Kolom dengan nilai >= 99.999 atau negatif",
             ext[(ext["n_>=99999"] > 0) | (ext["n_negatif"] > 0)]),
            ("Nilai ekstrem paling sering muncul (kandidat sentinel)", top)]


def check_percent(N) -> list[Section]:
    rows = []
    for t, (num, _) in N.items():
        for c in num.columns:
            if "persen" in c.lower() or t == "komposisi":
                s = num[c]
                rows.append({"tabel": t, "kolom": c, "n_terisi": int(s.notna().sum()),
                             "n_>100": int((s > 100).sum()), "n_<0": int((s < 0).sum())})
    return [("Kolom persen/komposisi di luar rentang 0-100", pd.DataFrame(rows))]


def check_structural_zero(T, N) -> list[Section]:
    tab = {}
    for t, (num, _) in N.items():
        yr = T[t]["tahun_file"]
        for c in num.columns:
            nn = num[c].notna().groupby(yr).sum().replace(0, np.nan)
            tab[f"{t}.{c}"] = ((num[c] == 0).groupby(yr).sum() / nn * 100).round(1)
    tab = pd.DataFrame(tab).T
    return [("% nilai 0 di antara sel terisi, kolom yang 100% nol di tahun tertentu "
             "(kandidat nol struktural)", tab[(tab == 100).any(axis=1)])]


def check_row_sum(T, N, t: str) -> list[Section]:
    """Jumlah nilai per baris (komposisi: harus ~100; sumber: ~100 jika persen, selain itu tonase)."""
    num, _ = N[t]
    s = num.sum(axis=1, min_count=1)
    ok = s.notna()
    bins = pd.cut(s[ok], [-np.inf, 95, 105, np.inf], labels=["<=95", "95-105", ">105"])
    return [(f"[{t}] sebaran jumlah per baris (baris terisi)",
             s[ok].describe(percentiles=[.01, .05, .5, .95, .99]).round(2)),
            (f"[{t}] jumlah baris per rentang jumlah x tahun (rentang eksploratif)",
             pd.crosstab(T[t]["tahun_file"][ok], bins))]


def _variants(s: pd.Series) -> list[list[str]]:
    """Kelompok tulisan mentah berbeda yang sama setelah buang spasi/tanda baca/huruf besar."""
    groups: dict[str, list[str]] = {}
    for v in s.dropna().astype(str).unique():
        key = "".join(ch for ch in v.lower() if ch.isalnum())
        groups.setdefault(key, []).append(v)
    return [g for g in groups.values() if len(g) > 1]


def check_names(T) -> list[Section]:
    rows, var = [], {}
    for t, d in T.items():
        prov, kab = KEYS[t]
        per_year = sets_by_year(d, prov)
        union, common = set.union(*per_year), set.intersection(*per_year)
        rows.append({"tabel": t, "provinsi_unik": len(union), "ada_di_semua_tahun": len(common),
                     "tidak_di_semua_tahun": sorted(union - common),
                     "varian_yogya": sorted({v for v in d[prov].dropna().astype(str)
                                             if "yogya" in v.lower()})})
        for col in (prov, kab):
            v = _variants(d[col])
            if v:
                var[f"{t}.{col}"] = v
    return [("Konsistensi nama provinsi per tabel", pd.DataFrame(rows)),
            ("Nama yang sama setelah buang spasi/tanda baca/huruf besar tapi tulisan mentahnya beda", var)]


def check_keys(T) -> list[Section]:
    per = pd.crosstab  # alias singkat
    res: list[Section] = []
    for t, d in T.items():
        if "periode" in d.columns:
            res.append((f"[{t}] nilai kolom periode x tahun", per(d["tahun_file"], d["periode"])))
        if "tahun" in d.columns:
            mism = int((pd.to_numeric(d["tahun"], errors="coerce") != d["tahun_file"]).sum())
            res.append((f"[{t}] baris dengan kolom 'tahun' != tahun folder", mism))
    dup = pd.Series({t: int(d.duplicated(["tahun_file", "_wilayah"]).sum()) for t, d in T.items()})
    res.append(("Baris duplikat kunci (tahun, wilayah) per tabel", dup))
    return res


def check_derived(T) -> list[Section]:
    res: list[Section] = []
    c, t = T["capaian"], T["timbulan"]
    h_col, y_col = "jml_timbulan_harian", "jml_timbulan_tahun"
    if {h_col, y_col} <= set(c.columns):
        h = pd.to_numeric(c[h_col], errors="coerce")
        y = pd.to_numeric(c[y_col], errors="coerce")
        diff = (y - h * 365).abs()
        rel = diff / y.replace(0, np.nan)
        res.append(("Capaian: |tahun - harian*365| (ton)", diff.describe(percentiles=[.5, .95, .99])))
        res.append(("Capaian: jumlah baris dengan selisih relatif > 1% (eksploratif)", int((rel > 0.01).sum())))
    m = c.merge(t, on=["tahun_file", "_wilayah"], how="outer", suffixes=("_c", "_t"), indicator=True)
    res.append(("Capaian vs Timbulan: kunci ada di kedua tabel / hanya satu", m["_merge"].value_counts()))
    both = m[m["_merge"] == "both"]
    for col in (h_col, y_col):
        if f"{col}_c" in both and f"{col}_t" in both:
            a = pd.to_numeric(both[f"{col}_c"], errors="coerce")
            b = pd.to_numeric(both[f"{col}_t"], errors="coerce")
            res.append((f"Capaian vs Timbulan: proporsi {col} yang sama", float(np.isclose(a, b, equal_nan=True).mean())))
    return res


def run() -> None:
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 60)
    pd.set_option("display.max_rows", 300)
    T = load_tables()
    N = {t: numeric_frame(d) for t, d in T.items()}

    report: list[Section] = []
    report += check_coverage(T)
    report += check_missing(T, N)
    report += check_extremes(N)
    report += check_percent(N)
    report += check_structural_zero(T, N)
    report += check_row_sum(T, N, "komposisi")
    report += check_row_sum(T, N, "sumber")
    report += check_names(T)
    report += check_keys(T)
    report += check_derived(T)

    lines = ["# Profil Data (raw)", "",
             "_Dibuat otomatis oleh etl/profile.py. Ambang bersifat eksploratif; "
             "angka baru dikutip ke slide setelah dicek._", ""]
    for title, obj in report:
        text = obj.to_string() if hasattr(obj, "to_string") else str(obj)
        lines += [f"## {title}", "```", text, "```", ""]
        print(f"\n## {title}\n{text}")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "profil_data.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSelesai. Ditulis ke {DOCS / 'profil_data.md'}")


if __name__ == "__main__":
    run()