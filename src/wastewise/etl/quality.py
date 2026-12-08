"""Tabel kualitas data untuk dashboard: status_data_wilayah, cakupan_data, anomali_data.

Membaca data/gold/*, data/clean/{komposisi,sumber}.parquet, dan data/raw/* (hanya untuk
mencari nilai sentinel). Menulis tiga tabel ke data/gold/ (CSV dan Parquet).

Jalankan dari root repo: python src/wastewise/etl/quality.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
GOLD, CLEAN, RAW, CFG = (ROOT / "data" / "gold", ROOT / "data" / "clean",
                         ROOT / "data" / "raw", ROOT / "config")
TAHUN = [2020, 2021, 2022, 2023, 2024]
KOMP = ["Sisa Makanan", "Kayu Ranting", "Kertas/Karton", "Plastik", "Logam",
        "Kain", "Karet/Kulit", "Kaca", "Lainnya"]
SUMBER = ["rumah_tangga", "perkantoran", "perniagaan", "pasar", "fasilitas_publik",
          "lainnya", "kawasan"]
PERSEN_CAPAIAN = ["persen_pengurangan", "persen_penanganan", "persen_kelola",
                  "persen_recycling_rate"]
SENTINEL = 99999.99
LONJAKAN_Z = 3.5  # konvensi robust z (Iglewicz-Hoaglin), bukan hukum statistik
KEYS_RAW = {"capaian": ("nama_provinsi", "nama_kabkota"), "timbulan": ("nama_provinsi", "nama_kabkota"),
            "rth": ("nama_provinsi", "nama_kabkota"), "komposisi": ("provinsi", "kabkota"),
            "sumber": ("provinsi", "kabkota")}
META_RAW = {"tahun", "periode", "tahun_file", "sumber_file", "waktu_muat", "id_provinsi",
            "id_district", "nama_provinsi", "nama_kabkota", "provinsi", "kabkota"}


def need(df: pd.DataFrame, cols: list[str], name: str) -> None:
    """Hentikan dengan pesan jelas bila kolom yang dibutuhkan tidak ada."""
    miss = [c for c in cols if c not in df.columns]
    assert not miss, f"{name}: kolom {miss} tidak ada. Kolom tersedia: {list(df.columns)}"


def fmt(s: pd.Series, nd: int) -> pd.Series:
    """Angka -> teks dengan koma desimal (format Indonesia)."""
    return s.round(nd).astype(str).str.replace(".", ",", regex=False)


def key(df: pd.DataFrame) -> pd.Series:
    """Kunci teks 'id_kabkota|tahun' untuk pencocokan cepat."""
    return df["id_kabkota"].astype(str) + "|" + df["tahun"].astype(int).astype(str)


def prep_clean(df: pd.DataFrame, value_cols: list[str], name: str) -> pd.DataFrame:
    """Ambil kunci dan kolom nilai dari tabel clean; tahun jadi integer, nilai jadi numerik."""
    need(df, ["id_kabkota"] + value_cols, name)
    ycol = "tahun" if "tahun" in df.columns else "tahun_file"
    need(df, [ycol], name)
    out = df[["id_kabkota", ycol] + value_cols].rename(columns={ycol: "tahun"}).copy()
    out["tahun"] = pd.to_numeric(out["tahun"], errors="coerce")
    assert out["tahun"].notna().all(), f"{name}: kolom tahun tidak numerik"
    out["tahun"] = out["tahun"].astype(int)
    out[value_cols] = out[value_cols].apply(pd.to_numeric, errors="coerce")
    return out


def load() -> dict[str, pd.DataFrame]:
    """Muat tabel gold dan clean yang dibutuhkan."""
    T = {n: pd.read_csv(GOLD / f"{n}.csv")
         for n in ("dim_wilayah", "fact_capaian", "fact_rth", "fact_komposisi")}
    for n, cols in {"dim_wilayah": ["id_kabkota", "provinsi", "kabkota"],
                    "fact_capaian": ["id_kabkota", "tahun", "jml_timbulan_tahun", "tpa_nol"] + PERSEN_CAPAIAN,
                    "fact_rth": ["id_kabkota", "tahun", "rth_valid", "persen_luas_rth"],
                    "fact_komposisi": ["id_kabkota", "tahun"]}.items():
        need(T[n], cols, n)
    T["clean_komposisi"] = prep_clean(pd.read_parquet(CLEAN / "komposisi.parquet"), KOMP, "clean/komposisi")
    T["clean_sumber"] = prep_clean(pd.read_parquet(CLEAN / "sumber.parquet"), SUMBER, "clean/sumber")
    return T


def build_status(T: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Satu baris per wilayah x tahun (grid penuh): ada/tidaknya data tiap tabel dan validitasnya."""
    w = T["dim_wilayah"][["id_kabkota"]].drop_duplicates()
    g = w.merge(pd.DataFrame({"tahun": TAHUN}), how="cross")
    g["k"] = key(g)
    ck, cs, rth, cap = T["clean_komposisi"], T["clean_sumber"], T["fact_rth"], T["fact_capaian"]

    g["capaian_ada"] = g["k"].isin(set(key(cap)))
    g["komposisi_ada_baris"] = g["k"].isin(set(key(ck)))
    g["komposisi_terisi"] = g["k"].isin(set(key(ck[ck[KOMP].notna().any(axis=1)])))
    g["komposisi_valid"] = g["k"].isin(set(key(T["fact_komposisi"])))
    g["rth_ada"] = g["k"].isin(set(key(rth)))
    g["rth_valid"] = g["k"].isin(set(key(rth[rth["rth_valid"].astype(bool)])))
    g["sumber_terisi"] = g["k"].isin(set(key(cs[cs[SUMBER].notna().any(axis=1)])))

    n_thn = cap.groupby("id_kabkota")["tahun"].nunique()
    g["dalam_panel_tetap"] = g["id_kabkota"].isin(set(n_thn[n_thn == len(TAHUN)].index))
    g["status_lapor"] = np.where(g["capaian_ada"], "ada_di_data", "tidak_ada_di_data")
    g["status_komposisi"] = np.select(
        [g["komposisi_valid"], g["komposisi_terisi"], g["komposisi_ada_baris"]],
        ["valid", "terisi_tidak_valid", "kosong"], default="tidak_ada_baris")
    return g.drop(columns="k")


def cek(label: str, got, want) -> None:
    """Cetak pemeriksaan terhadap angka yang sudah terverifikasi dari raw."""
    print(f"  {'OK  ' if got == want else 'BEDA'} {label}: {got} (harapan {want})")


def rows(df: pd.DataFrame, tabel: str, kolom, nilai, aturan: str, ket) -> pd.DataFrame:
    """Bentuk baris anomali (format panjang) dari subset df."""
    out = df[["id_kabkota", "tahun"]].copy()
    out["tabel"], out["kolom"], out["nilai"] = tabel, kolom, nilai
    out["aturan"], out["keterangan"] = aturan, ket
    return out


def lonjakan(cap: pd.DataFrame, panel: set) -> pd.DataFrame:
    """Lonjakan timbulan antartahun pada panel tetap, dengan robust z (median dan MAD per pasangan tahun)."""
    p = cap[cap["id_kabkota"].isin(panel)].pivot(
        index="id_kabkota", columns="tahun", values="jml_timbulan_tahun")
    lr = np.log(p.where(p > 0)).diff(axis=1).iloc[:, 1:]
    med = lr.median()
    mad = (lr - med).abs().median().replace(0, np.nan)
    z = 0.6745 * (lr - med) / mad
    d = pd.concat([z.stack().rename("z"), np.exp(lr.stack()).rename("rasio")], axis=1)
    return d[d["z"].abs() > LONJAKAN_Z].reset_index()


def sentinel_rows() -> pd.DataFrame:
    """Lokasi nilai persis 99999.99 di data raw (nilainya sudah dikosongkan di clean)."""
    def ws(s: pd.Series) -> pd.Series:
        return s.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()

    cols = ["id_kabkota", "tahun", "tabel", "kolom", "nilai", "provinsi_raw", "kabkota_raw"]
    frames = []
    for t, (p, k) in KEYS_RAW.items():
        d = pd.read_parquet(RAW / f"{t}.parquet")
        vals = [c for c in d.columns if c not in META_RAW]
        hit = d[vals].apply(pd.to_numeric, errors="coerce").eq(SENTINEL).to_numpy()
        r, c = np.nonzero(hit)
        if len(r):
            frames.append(pd.DataFrame({
                "tahun": d["tahun_file"].to_numpy()[r], "tabel": t, "kolom": np.array(vals)[c],
                "nilai": SENTINEL, "provinsi_raw": ws(d[p]).to_numpy()[r],
                "kabkota_raw": ws(d[k]).to_numpy()[r]}))
    if not frames:
        return pd.DataFrame(columns=cols + ["aturan", "keterangan"])
    out = pd.concat(frames, ignore_index=True)
    mp_path = CFG / "mapping_wilayah.csv"
    if mp_path.exists():
        mp = pd.read_csv(mp_path, usecols=["provinsi_raw", "kabkota_raw", "id_kabkota"]).drop_duplicates()
        out = out.merge(mp, on=["provinsi_raw", "kabkota_raw"], how="left")
    else:
        out["id_kabkota"] = np.nan
    out["aturan"] = "sentinel_99999_99"
    out["keterangan"] = "nilai 99999,99 (penanda, bukan data) dikosongkan di clean"
    return out


def build_anomali(T: dict[str, pd.DataFrame], panel: set, cfg: dict) -> pd.DataFrame:
    """Daftar catatan anomali (format panjang). Bendera berarti 'perlu dilihat', bukan 'pasti salah'."""
    cap, rth = T["fact_capaian"], T["fact_rth"]
    lo, hi = cfg["cluster"]["jumlah_komposisi"]
    parts = []

    for c in PERSEN_CAPAIAN:
        bad = cap[(cap[c] > 100) | (cap[c] < 0)]
        parts.append(rows(bad, "capaian", c, bad[c], "persen_di_luar_0_100",
                          "persen di luar 0-100; nilai asli dipertahankan, hanya diberi bendera"))
    bad = rth[(rth["persen_luas_rth"] > 100) | (rth["persen_luas_rth"] < 0)]
    parts.append(rows(bad, "rth", "persen_luas_rth", bad["persen_luas_rth"], "persen_di_luar_0_100",
                      "persen di luar 0-100; nilai asli dipertahankan, hanya diberi bendera"))

    t = cap[cap["tpa_nol"].astype(bool)]
    parts.append(rows(t, "capaian", "jml_sampah_tpa_sanitary_control; jml_sampah_tpa_open_dumping",
                      np.nan, "tpa_nol", "bendera tpa_nol (clean.py): nol dipertahankan, belum tentu nol nyata"))

    z = cap[cap["persen_kelola"] == 0]
    parts.append(rows(z, "capaian", "persen_kelola", z["persen_kelola"], "persen_kelola_nol",
                      "persen terkelola = 0 (hanya muncul sejak 2023); belum tentu nol nyata"))

    r = rth[~rth["rth_valid"].astype(bool)]
    parts.append(rows(r, "rth", "persen_luas_rth", r["persen_luas_rth"], "rth_tidak_valid",
                      "tidak lolos aturan rth_valid di clean.py"))

    ck = T["clean_komposisi"]
    ck = ck[ck[KOMP].notna().any(axis=1)].copy()
    ck["jumlah"] = ck[KOMP].sum(axis=1)
    inv = ck[~key(ck).isin(set(key(T["fact_komposisi"])))]
    parts.append(rows(inv, "komposisi", "jumlah 9 jenis", inv["jumlah"], "komposisi_jumlah_di_luar_rentang",
                      "jumlah 9 jenis = " + fmt(inv["jumlah"], 2) + f"; rentang sah {lo}-{hi}"))

    d = lonjakan(cap, panel)
    ambang = str(LONJAKAN_Z).replace(".", ",")
    parts.append(rows(d, "capaian", "jml_timbulan_tahun", d["rasio"], "lonjakan_timbulan",
                      "timbulan x" + fmt(d["rasio"], 2) + " dibanding tahun sebelumnya (robust z = "
                      + fmt(d["z"], 1) + f", ambang {ambang})"))

    an = pd.concat(parts + [sentinel_rows()], ignore_index=True)
    an = an.merge(T["dim_wilayah"][["id_kabkota", "provinsi", "kabkota"]], on="id_kabkota", how="left")
    for c in ("provinsi", "kabkota"):
        an[c] = an[c].fillna(an[f"{c}_raw"])
    an = an.drop(columns=["provinsi_raw", "kabkota_raw"])
    order = ["tahun", "provinsi", "kabkota", "id_kabkota", "tabel", "kolom", "aturan", "nilai", "keterangan"]
    return an[order].sort_values(["tahun", "provinsi", "kabkota", "aturan"]).reset_index(drop=True)


def build_cakupan(status: pd.DataFrame, dim: pd.DataFrame, an: pd.DataFrame) -> pd.DataFrame:
    """Ringkasan per provinsi x tahun. Penyebut = wilayah yang pernah muncul di data 2020-2024."""
    s = status.merge(dim[["id_kabkota", "provinsi"]], on="id_kabkota")
    cov = s.groupby(["provinsi", "tahun"]).agg(
        n_wilayah_dim=("id_kabkota", "nunique"), n_capaian=("capaian_ada", "sum"),
        n_komposisi_terisi=("komposisi_terisi", "sum"), n_komposisi_valid=("komposisi_valid", "sum"),
        n_rth_valid=("rth_valid", "sum"), n_sumber_terisi=("sumber_terisi", "sum")).reset_index()
    cov["pct_capaian_dari_dim"] = (100 * cov["n_capaian"] / cov["n_wilayah_dim"]).round(1)
    cov["pct_komposisi_valid_dari_dim"] = (100 * cov["n_komposisi_valid"] / cov["n_wilayah_dim"]).round(1)
    n_an = an.groupby(["provinsi", "tahun"]).size().rename("n_catatan_anomali").reset_index()
    cov = cov.merge(n_an, on=["provinsi", "tahun"], how="left")
    cov["n_catatan_anomali"] = cov["n_catatan_anomali"].fillna(0).astype(int)
    return cov


def save(df: pd.DataFrame, name: str) -> None:
    """Tulis CSV dan Parquet ke data/gold."""
    df.to_csv(GOLD / f"{name}.csv", index=False, encoding="utf-8")
    df.to_parquet(GOLD / f"{name}.parquet", index=False)
    print(f"  ditulis: {name} ({len(df)} baris)")


def main() -> None:
    cfg = yaml.safe_load(open(ROOT / "config" / "settings.yaml", encoding="utf-8"))
    T = load()
    status = build_status(T)

    per_thn = status.groupby("tahun")["capaian_ada"].sum().tolist()
    assert per_thn == [234, 232, 331, 393, 355], f"Capaian per tahun tidak cocok dengan raw: {per_thn}"
    assert status["komposisi_valid"].sum() == len(T["fact_komposisi"]), "komposisi_valid != fact_komposisi"
    print("Pemeriksaan terhadap angka terverifikasi:")
    cek("komposisi ada baris", int(status["komposisi_ada_baris"].sum()), 1551)
    cek("komposisi terisi", int(status["komposisi_terisi"].sum()), 1223)
    cek("sumber terisi", int(status["sumber_terisi"].sum()), 1060)
    cek("rth ada", int(status["rth_ada"].sum()), 1223)
    cek("panel tetap", int(status.loc[status["dalam_panel_tetap"], "id_kabkota"].nunique()), 133)

    panel = set(status.loc[status["dalam_panel_tetap"], "id_kabkota"])
    an = build_anomali(T, panel, cfg)
    cov = build_cakupan(status, T["dim_wilayah"], an)

    print("\nCatatan anomali per aturan dan tabel:")
    print(an.groupby(["aturan", "tabel"]).size().to_string())
    print("\nStatus komposisi per tahun:")
    print(pd.crosstab(status["tahun"], status["status_komposisi"]).to_string())
    print()
    save(status, "status_data_wilayah")
    save(cov, "cakupan_data")
    save(an, "anomali_data")


if __name__ == "__main__":
    main()