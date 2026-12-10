"""profil_kabkota_terbaru: satu baris per kab/kota (475) untuk halaman Rapor Kota Saya.

Menggabungkan tahun terbaru tiap daerah dari fact_capaian, peringkat, pembanding provinsi, komposisi valid
terbaru, klaster, dan status data. Satu-satunya angka baru: jenis sampah dominan.
Jalankan dari root repo setelah cluster.py: python src/wastewise/analysis/profil.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from common import GOLD, cek, save

KOMP = ["Sisa Makanan", "Kayu Ranting", "Kertas/Karton", "Plastik", "Logam",
        "Kain", "Karet/Kulit", "Kaca", "Lainnya"]
RANK_COLS = ["peringkat_persen_kelola", "persentil_persen_kelola", "peringkat_prov_persen_kelola",
             "peringkat_persen_recycling_rate", "persentil_persen_recycling_rate", "n_nasional", "n_provinsi"]
PROV_MAP = {"n_melapor": "prov_n_melapor", "kelola_berbobot_pct": "prov_kelola_berbobot_pct",
            "kelola_median_pct": "prov_kelola_median_pct", "label_data": "prov_label_data"}
CAP_COLS = ["id_kabkota", "tahun", "rezim_definisi", "jml_timbulan_harian", "jml_timbulan_tahun",
            "persen_kelola", "persen_recycling_rate", "tpa_nol", "persen_di_luar_rentang"]
INT_COLS = ["tahun_terbaru", "tahun_komposisi_valid", "tahun_klaster", "klaster", "n_nasional", "n_provinsi",
            "prov_n_melapor", "peringkat_persen_kelola", "peringkat_prov_persen_kelola",
            "peringkat_persen_recycling_rate"]
FLAG_COLS = ["tpa_nol", "persen_di_luar_rentang", "untuk_rekomendasi", "dalam_panel_tetap"]


def read(name: str) -> pd.DataFrame:
    """Baca satu tabel gold (CSV)."""
    return pd.read_csv(GOLD / f"{name}.csv")


def need(df: pd.DataFrame, cols: list[str], name: str) -> None:
    """Hentikan dengan pesan jelas bila kolom yang dibutuhkan tidak ada."""
    miss = [c for c in cols if c not in df.columns]
    assert not miss, f"{name}: kolom {miss} tidak ada. Tersedia: {list(df.columns)}"


def latest(df: pd.DataFrame) -> pd.DataFrame:
    """Baris tahun terbaru per id_kabkota."""
    return df.sort_values("tahun").groupby("id_kabkota", as_index=False).tail(1)


def as_flag(s: pd.Series) -> pd.Series:
    """Bendera True/False/kosong -> tipe 'boolean' (aman untuk Parquet)."""
    return s.map({True: True, False: False, "True": True, "False": False, 1: True, 0: False}).astype("boolean")


def main() -> None:
    dim, cap, kom = read("dim_wilayah"), read("fact_capaian"), read("fact_komposisi")
    rk, prov, st, cl = read("ranking_kabkota_tahun"), read("agg_provinsi_tahun"), read("status_data_wilayah"), read("cluster_hasil")
    need(cap, CAP_COLS, "fact_capaian")
    need(rk, ["id_kabkota", "tahun", *RANK_COLS], "ranking_kabkota_tahun")
    need(prov, ["provinsi", "tahun", *PROV_MAP], "agg_provinsi_tahun")
    need(kom, ["id_kabkota", "tahun", "jumlah_baris", *KOMP], "fact_komposisi")
    need(st, ["id_kabkota", "tahun", "capaian_ada", "komposisi_valid", "dalam_panel_tetap"], "status_data_wilayah")
    need(cl, ["id_kabkota", "tahun", "klaster", "nama_klaster", "untuk_rekomendasi"], "cluster_hasil")

    c = latest(cap)[CAP_COLS].rename(columns={"tahun": "tahun_terbaru"})
    df = dim[["id_kabkota", "provinsi", "kabkota"]].merge(c, on="id_kabkota", how="left", validate="1:1")

    r = rk[["id_kabkota", "tahun", *RANK_COLS]].rename(columns={"tahun": "tahun_terbaru"})
    df = df.merge(r, on=["id_kabkota", "tahun_terbaru"], how="left", validate="1:1")
    p = prov[["provinsi", "tahun", *PROV_MAP]].rename(columns={"tahun": "tahun_terbaru", **PROV_MAP})
    df = df.merge(p, on=["provinsi", "tahun_terbaru"], how="left", validate="m:1")

    k = latest(kom)[["id_kabkota", "tahun", "jumlah_baris", *KOMP]].rename(
        columns={"tahun": "tahun_komposisi_valid", "jumlah_baris": "komposisi_jumlah"})
    k["jenis_dominan"] = k[KOMP].idxmax(axis=1)
    k["jenis_dominan_pct"] = k[KOMP].max(axis=1)
    df = df.merge(k, on="id_kabkota", how="left", validate="1:1")

    s = st.groupby("id_kabkota").agg(n_tahun_ada=("capaian_ada", "sum"), dalam_panel_tetap=("dalam_panel_tetap", "max"),
                                     n_tahun_komposisi_valid=("komposisi_valid", "sum")).reset_index()
    absen = st[~st["capaian_ada"]].groupby("id_kabkota")["tahun"].apply(lambda x: ";".join(map(str, sorted(x))))
    s["tahun_tidak_ada_di_data"] = s["id_kabkota"].map(absen)
    df = df.merge(s, on="id_kabkota", how="left", validate="1:1")

    cl = cl[["id_kabkota", "tahun", "klaster", "nama_klaster", "untuk_rekomendasi"]].rename(columns={"tahun": "tahun_klaster"})
    df = df.merge(cl, on="id_kabkota", how="left", validate="1:1")

    df["status_rapor"] = np.select([df["tahun_terbaru"].isna(), df["tahun_komposisi_valid"].isna()],
                                   ["tidak_ada_data_capaian", "capaian_tanpa_komposisi_valid"], default="lengkap")
    for col in INT_COLS:
        df[col] = df[col].astype("Int64")
    for col in FLAG_COLS:
        df[col] = as_flag(df[col])
    num = df.select_dtypes("float").columns
    df[num] = df[num].round(3)

    print("Pemeriksaan:")
    cek("wilayah", len(df), 475)
    cek("id unik", bool(df["id_kabkota"].is_unique), True)
    cek("daerah dengan data capaian", int(df["tahun_terbaru"].notna().sum()), cap["id_kabkota"].nunique())
    cek("panel tetap", int(df["dalam_panel_tetap"].sum()), 133)
    cek("daerah dengan klaster", int(df["tahun_klaster"].notna().sum()), 281)
    print("\nStatus rapor:\n" + df["status_rapor"].value_counts().to_string())
    print("\nTahun data terbaru per daerah:\n" + df["tahun_terbaru"].value_counts().sort_index().to_string() + "\n")
    save(df, "profil_kabkota_terbaru")


if __name__ == "__main__":
    main()