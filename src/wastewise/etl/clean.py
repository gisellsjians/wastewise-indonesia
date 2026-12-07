"""Tahap Clean (silver): raw -> data/clean/*.parquet + docs/log_pembersihan.csv.

Aturan (dari profil_data.md dan check_capaian.py):
  1. Nama wilayah dibakukan lewat config/mapping_wilayah.csv -> id_kabkota
  2. Nilai persis 99999.99 -> NaN (sentinel; bukan ambang >= 99.999)
  3. TPA 2020-2022 -> NaN; nol TPA 2023-2024 diberi bendera tpa_nol
  4. Persen di luar 0-100 diberi bendera (nilai tidak diubah)
  5. komposisi/sumber: valid jika jumlah baris di rentang ambang
  6. rth_valid: persen <= 100 dan luas_rth <= luas_wa_kab_kota
  7. rezim_definisi: 2020-2022 vs 2023-2024
Tabel timbulan dilewati: 100% identik dengan capaian (terverifikasi di profil).

Jalankan dari root repo: python src/wastewise/etl/clean.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW, CLEAN, DOCS, CFG = (ROOT / "data" / "raw", ROOT / "data" / "clean",
                         ROOT / "docs", ROOT / "config")

TABLES = ("capaian", "komposisi", "rth", "sumber")
KEYS = {"capaian": ("nama_provinsi", "nama_kabkota"), "rth": ("nama_provinsi", "nama_kabkota"),
        "komposisi": ("provinsi", "kabkota"), "sumber": ("provinsi", "kabkota")}
DROP_RAW = {"id_provinsi", "id_district", "nama_provinsi", "nama_kabkota",
            "provinsi", "kabkota", "tahun"}
ID_OUT = {"id_kabkota", "provinsi", "kabkota", "id_district", "tahun", "periode",
          "tahun_file", "sumber_file", "waktu_muat", "rezim_definisi"}

SENTINEL = 99999.99
SUM_LO, SUM_HI = 95.0, 105.0   # ambang eksploratif; final dicatat di docs/keputusan.md
TPA_NAN_YEARS = (2020, 2021, 2022)

LOG: list[dict] = []


def log(aturan: str, tabel: str, kolom: str, sebelum: int, terdampak: int, sesudah: int) -> None:
    """Catat satu aturan: jumlah nilai terisi sebelum, terdampak, dan sesudah."""
    LOG.append({"aturan": aturan, "tabel": tabel, "kolom": kolom,
                "sebelum_terisi": sebelum, "terdampak": terdampak, "sesudah_terisi": sesudah})


def clean_ws(s: pd.Series) -> pd.Series:
    return s.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()


def load_mapping() -> pd.DataFrame:
    mp = pd.read_csv(CFG / "mapping_wilayah.csv", dtype=str, encoding="utf-8-sig")
    cols = ["provinsi_raw", "kabkota_raw", "id_kabkota", "provinsi_bersih",
            "kabkota_bersih", "id_district"]
    return mp[cols].drop_duplicates(["provinsi_raw", "kabkota_raw"])


def attach_region(df: pd.DataFrame, t: str, mp: pd.DataFrame) -> pd.DataFrame:
    prov, kab = KEYS[t]
    df["_p"], df["_k"] = clean_ws(df[prov]), clean_ws(df[kab])
    df = df.drop(columns=[c for c in DROP_RAW if c in df.columns])
    out = df.merge(mp, left_on=["_p", "_k"], right_on=["provinsi_raw", "kabkota_raw"],
                   how="left", validate="m:1")
    miss = int(out["id_kabkota"].isna().sum())
    if miss:
        raise ValueError(f"[{t}] {miss} baris tidak ada di mapping_wilayah.csv: "
                         f"{out.loc[out['id_kabkota'].isna(), ['_p', '_k']].drop_duplicates().head(10).values.tolist()}")
    out = out.rename(columns={"provinsi_bersih": "provinsi", "kabkota_bersih": "kabkota"})
    return out.drop(columns=["_p", "_k", "provinsi_raw", "kabkota_raw"])


def clean_table(t: str, mp: pd.DataFrame) -> pd.DataFrame:
    df = pd.read_parquet(RAW / f"{t}.parquet")
    df = attach_region(df, t, mp)
    df["tahun"] = df["tahun_file"].astype(int)
    df["rezim_definisi"] = np.where(df["tahun"] <= 2022, "2020-2022", "2023-2024")

    val = [c for c in df.columns if c not in ID_OUT]
    for c in val:                                            # konversi numerik
        before = df[c].notna().sum()
        df[c] = pd.to_numeric(df[c], errors="coerce")
        lost = int(before - df[c].notna().sum())
        if lost:
            log("teks_gagal_jadi_angka", t, c, int(before), lost, int(df[c].notna().sum()))

    dup = int(df.duplicated(["id_kabkota", "tahun"]).sum())  # kunci unik per tahun
    log("duplikat_kunci_(id_kabkota,tahun)", t, "-", len(df), dup, len(df))
    if dup:
        raise ValueError(f"[{t}] {dup} duplikat (id_kabkota, tahun). Cek mapping_wilayah.csv")

    for c in val:                                            # aturan 2: sentinel
        hit = df[c].eq(SENTINEL)
        if hit.any():
            b = int(df[c].notna().sum())
            df.loc[hit, c] = np.nan
            log("sentinel_99999.99_jadi_NaN", t, c, b, int(hit.sum()), int(df[c].notna().sum()))

    tpa = [c for c in val if "tpa" in c.lower()]             # aturan 3: TPA
    if tpa:
        old = df["tahun"].isin(TPA_NAN_YEARS)
        for c in tpa:
            b = int(df[c].notna().sum())
            df.loc[old, c] = np.nan
            log("tpa_2020-2022_jadi_NaN", t, c, b, int(b - df[c].notna().sum()), int(df[c].notna().sum()))
        df["tpa_nol"] = (~old) & df[tpa].eq(0).all(axis=1)
        log("bendera_tpa_nol_2023-2024", t, ",".join(tpa), len(df), int(df["tpa_nol"].sum()), len(df))

    pers = [c for c in val if "persen" in c.lower()]         # aturan 4: persen
    if pers:
        out_rng = ((df[pers] > 100) | (df[pers] < 0)).any(axis=1)
        df["persen_di_luar_rentang"] = out_rng
        log("bendera_persen_di_luar_0-100", t, ",".join(pers), len(df), int(out_rng.sum()), len(df))

    if t in ("komposisi", "sumber"):                         # aturan 5
        s = df[val].sum(axis=1, min_count=1)
        df["jumlah_baris"] = s
        df["jumlah_valid"] = s.between(SUM_LO, SUM_HI)
        log(f"bendera_jumlah_di_{SUM_LO:.0f}-{SUM_HI:.0f}", t, "semua kolom nilai",
            int(s.notna().sum()), int((~df["jumlah_valid"]).sum()), int(df["jumlah_valid"].sum()))

    if t == "rth":                                           # aturan 6
        luas, wil = "luas_rth", "luas_wa_kab_kota"
        if {luas, wil} <= set(df.columns) and pers:
            df["rth_valid"] = (df[pers[0]] <= 100) & (df[luas] <= df[wil])
            log("bendera_rth_valid", t, f"{pers[0]},{luas},{wil}", len(df),
                int((~df["rth_valid"]).sum()), int(df["rth_valid"].sum()))
        else:
            print(f"PERINGATAN [rth]: kolom {luas}/{wil}/persen tidak ditemukan. Kolom ada: {list(df.columns)}")
    return df


def run() -> dict[str, pd.DataFrame]:
    CLEAN.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    mp = load_mapping()
    out = {t: clean_table(t, mp) for t in TABLES}
    for t, d in out.items():
        d.to_parquet(CLEAN / f"{t}.parquet", index=False)
    pd.DataFrame(LOG).to_csv(DOCS / "log_pembersihan.csv", index=False)

    print("\nBaris bersih per tabel x tahun:")
    print(pd.DataFrame({t: d.groupby("tahun").size() for t, d in out.items()}).T)
    cap = out["capaian"]
    panel = set.intersection(*[set(g) for _, g in cap.groupby("tahun")["id_kabkota"]])
    print(f"\nPanel tetap 5 tahun (capaian, id_kabkota): {len(panel)} daerah")
    print("\nLog aturan (ringkas):")
    print(pd.DataFrame(LOG).groupby(["aturan", "tabel"])["terdampak"].sum().to_string())
    return out


if __name__ == "__main__":
    run()