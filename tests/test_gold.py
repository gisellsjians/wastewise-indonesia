"""Uji invarian data/gold. Angka berasal dari verifikasi dengan kode (lihat docs/keputusan.md bagian 7).

Jalankan dari root repo: pytest -q
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOLD = Path(__file__).resolve().parents[1] / "data" / "gold"
SENTINEL = 99999.99
FACT = ["fact_capaian", "fact_komposisi", "fact_rth"]
TPA = ["jml_sampah_tpa_sanitary_control", "jml_sampah_tpa_open_dumping"]


def read(name: str) -> pd.DataFrame:
    """Baca satu tabel gold (CSV)."""
    return pd.read_csv(GOLD / f"{name}.csv")


@pytest.fixture(scope="module")
def cap() -> pd.DataFrame:
    return read("fact_capaian")


@pytest.mark.parametrize("name", FACT)
def test_kunci_unik(name):
    t = read(name)
    assert not t.duplicated(["id_kabkota", "tahun"]).any()


@pytest.mark.parametrize("name", FACT)
def test_tanpa_sentinel(name):
    num = read(name).select_dtypes("number")
    assert not num.eq(SENTINEL).any().any()


@pytest.mark.parametrize("name", FACT)
def test_id_ada_di_dim(name):
    dim = set(read("dim_wilayah")["id_kabkota"])
    assert set(read(name)["id_kabkota"]) <= dim


def test_dim_wilayah():
    dim = read("dim_wilayah")
    assert len(dim) == 475 and dim["id_kabkota"].is_unique


def test_capaian_per_tahun(cap):
    assert cap.groupby("tahun").size().tolist() == [234, 232, 331, 393, 355]


def test_tpa_2020_2022_kosong(cap):
    assert cap.loc[cap["tahun"] <= 2022, TPA].isna().all().all()


def test_timbulan_tahun_harian_365(cap):
    assert (cap["jml_timbulan_tahun"] - cap["jml_timbulan_harian"] * 365).abs().max() < 0.05


def test_komposisi_valid():
    k = read("fact_komposisi")
    assert len(k) == 1190
    assert k["jumlah_baris"].between(95, 105).all()


def test_panel_dan_agregat(cap):
    nas, tren = read("agg_nasional_tahun"), read("agg_panel_tren")
    assert nas["n_daerah_melapor"].tolist() == [234, 232, 331, 393, 355]
    assert np.allclose(nas["timbulan_juta_ton"],
                       cap.groupby("tahun")["jml_timbulan_tahun"].sum().to_numpy() / 1e6, atol=0.011)
    assert (tren["n_daerah"] == 133).all()
    assert np.allclose(tren["kelola_berbobot_pct"], [64.45, 67.93, 73.52, 48.57, 46.84], atol=0.011)


def test_status_data_wilayah():
    s = read("status_data_wilayah")
    assert len(s) == 475 * 5
    assert s.groupby("tahun")["capaian_ada"].sum().tolist() == [234, 232, 331, 393, 355]


def test_klaster():
    h = read("cluster_hasil")
    assert len(h) == 281 and h["id_kabkota"].is_unique
    assert h["klaster"].value_counts().sort_index().tolist() == [106, 98, 77]
    assert not h["untuk_rekomendasi"].any()  # aturan beku: silhouette <= 0,25
    assert (h["nama_klaster"] != "belum diberi nama").all()


def test_skenario():
    r = read("skenario_ringkasan").set_index("porsi_kompos_pct")
    assert (r["n_daerah"] == 290).all()
    assert np.isclose(r.loc[50, "potensi_ton"], 5 * r.loc[10, "potensi_ton"], rtol=1e-3)

def test_profil_kabkota_terbaru():
    p = read("profil_kabkota_terbaru")
    assert len(p) == 475 and p["id_kabkota"].is_unique
    assert int(p["dalam_panel_tetap"].sum()) == 133
    assert p["tahun_klaster"].notna().sum() == 281