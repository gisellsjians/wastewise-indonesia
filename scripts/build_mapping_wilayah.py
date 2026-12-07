"""Bangun kamus wilayah dari data raw (jalankan dari root repo).

Keluaran:
  config/mapping_wilayah.csv        raw -> bersih, dipakai clean.py
  config/kandidat_variasi_nama.csv  pasangan nama mirip: DICEK MANUAL, tidak dipakai otomatis
Alur: jalankan -> cek kandidat -> tulis pasangan yang benar-benar sama di
config/alias_manual.csv (kolom: key_alias,key_utama) -> jalankan ulang.
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[1]
RAW, CFG = ROOT / "data" / "raw", ROOT / "config"
KEYS = {
    "capaian": ("nama_provinsi", "nama_kabkota"), "timbulan": ("nama_provinsi", "nama_kabkota"),
    "rth": ("nama_provinsi", "nama_kabkota"), "komposisi": ("provinsi", "kabkota"),
    "sumber": ("provinsi", "kabkota"),
}
PROV_FIX = {"D.I. Yogyakarta": "Daerah Istimewa Yogyakarta"}
FUZZY_MIN = 85


def clean_ws(s: pd.Series) -> pd.Series:
    """Rapikan spasi ganda dan tepi."""
    return s.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()


def slug(s: pd.Series) -> pd.Series:
    """Kunci: huruf kecil, hanya a-z dan 0-9."""
    return s.astype("string").str.lower().str.replace(r"[^a-z0-9]", "", regex=True)


def load_alias() -> dict[str, str]:
    """Baca alias yang sudah diputuskan manual (opsional)."""
    path = CFG / "alias_manual.csv"
    if not path.exists():
        return {}
    return pd.read_csv(path, encoding="utf-8-sig").set_index("key_alias")["key_utama"].to_dict()


def collect_pairs(alias: dict[str, str]) -> pd.DataFrame:
    """Semua pasangan (provinsi, kab/kota) dari 5 tabel, dengan tahun dan tabel asal."""
    frames = []
    for t, (p, k) in KEYS.items():
        d = pd.read_parquet(RAW / f"{t}.parquet", columns=[p, k, "tahun_file"])
        d.columns = ["provinsi_raw", "kabkota_raw", "tahun"]
        d["tabel"] = t
        frames.append(d)
    pairs = pd.concat(frames, ignore_index=True).dropna(subset=["provinsi_raw", "kabkota_raw"])
    pairs["provinsi_raw"] = clean_ws(pairs["provinsi_raw"])
    pairs["kabkota_raw"] = clean_ws(pairs["kabkota_raw"])
    pairs["provinsi_fix"] = pairs["provinsi_raw"].replace(PROV_FIX)
    pairs["key"] = slug(pairs["kabkota_raw"])
    if alias:
        pairs["key"] = pairs["key"].replace(alias)
    return pairs


def build_mapping(pairs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Kamus raw -> bersih. Ejaan dan provinsi bersih diambil dari tahun terbaru."""
    conflict = pairs.groupby(["tabel", "tahun", "key"])["provinsi_fix"].nunique()
    if (conflict > 1).any():
        raise ValueError(f"Kunci sama di >1 provinsi pada tahun yang sama:\n{conflict[conflict > 1]}")
    latest = (pairs.sort_values("tahun", kind="stable").groupby("key").agg(
        provinsi_bersih=("provinsi_fix", "last"), kabkota_bersih=("kabkota_raw", "last"),
        tahun_awal=("tahun", "min"), tahun_akhir=("tahun", "max"), n_tahun=("tahun", "nunique"),
        n_provinsi=("provinsi_fix", "nunique"), n_ejaan=("kabkota_raw", "nunique"),
    ).reset_index())
    mp = pairs[["provinsi_raw", "kabkota_raw", "key"]].drop_duplicates().merge(latest, on="key")
    mp["id_kabkota"] = slug(mp["provinsi_bersih"]) + "__" + mp["key"]
    mp["perlu_review"] = (mp["n_provinsi"] > 1) | (mp["n_ejaan"] > 1)
    return mp, latest


def find_candidates(pairs: pd.DataFrame, latest: pd.DataFrame) -> pd.DataFrame:
    """Pasangan nama mirip dalam satu provinsi yang tidak pernah muncul di tahun yang sama."""
    yrs = {k: frozenset(g["tahun"]) for k, g in pairs.groupby("key")}
    rows = []
    for prov, g in latest.groupby("provinsi_bersih"):
        for a, b in combinations(g.itertuples(index=False), 2):
            if a.kabkota_bersih.split()[0].lower() != b.kabkota_bersih.split()[0].lower():
                continue  # Kab vs Kota hampir selalu wilayah berbeda
            if yrs[a.key] & yrs[b.key]:
                continue  # muncul bersamaan di satu tahun -> dua wilayah berbeda
            score = fuzz.ratio(a.key, b.key)
            if score >= FUZZY_MIN:
                rows.append({"provinsi": prov, "key_a": a.key, "nama_a": a.kabkota_bersih,
                             "tahun_a": f"{a.tahun_awal}-{a.tahun_akhir}",
                             "key_b": b.key, "nama_b": b.kabkota_bersih,
                             "tahun_b": f"{b.tahun_awal}-{b.tahun_akhir}", "skor": round(score, 1)})
    cols = ["provinsi", "key_a", "nama_a", "tahun_a", "key_b", "nama_b", "tahun_b", "skor"]
    return pd.DataFrame(rows, columns=cols).sort_values("skor", ascending=False)


def attach_district_code(mp: pd.DataFrame, alias: dict[str, str]) -> tuple[pd.DataFrame, int]:
    """Tambah id_district (setara kode BPS, contoh 11.03) dari RTH bila tersedia."""
    rth = pd.read_parquet(RAW / "rth.parquet", columns=["nama_kabkota", "id_district", "tahun_file"])
    rth["key"] = slug(clean_ws(rth["nama_kabkota"]))
    if alias:
        rth["key"] = rth["key"].replace(alias)
    rth["id_district"] = pd.to_numeric(rth["id_district"], errors="coerce").round(2)
    kode = (rth.dropna(subset=["id_district"]).sort_values("tahun_file")
               .drop_duplicates(["key", "id_district"]))
    n_conflict = kode.loc[kode.duplicated("key", keep=False), "key"].nunique()
    kode = kode.drop_duplicates("key", keep="last").set_index("key")["id_district"]
    mp["id_district"] = mp["key"].map(kode).apply(lambda x: f"{x:.2f}" if pd.notna(x) else None)
    return mp, n_conflict


def main() -> None:
    alias = load_alias()
    pairs = collect_pairs(alias)
    mp, latest = build_mapping(pairs)
    mp, n_conflict = attach_district_code(mp, alias)
    cand = find_candidates(pairs, latest)

    cols = ["provinsi_raw", "kabkota_raw", "provinsi_bersih", "kabkota_bersih", "key", "id_kabkota",
            "id_district", "tahun_awal", "tahun_akhir", "n_tahun", "perlu_review"]
    mp[cols].sort_values(["provinsi_bersih", "kabkota_bersih"]).to_csv(CFG / "mapping_wilayah.csv", index=False)
    cand.to_csv(CFG / "kandidat_variasi_nama.csv", index=False)

    print(f"Alias manual terpakai: {len(alias)}")
    print(f"Pasangan raw unik: {len(mp)} | wilayah unik: {len(latest)} | provinsi: {latest['provinsi_bersih'].nunique()}")
    print(f"Wilayah >1 ejaan: {(latest['n_ejaan'] > 1).sum()} | provinsi berubah antartahun: {(latest['n_provinsi'] > 1).sum()}")
    print(f"Wilayah tanpa id_district: {mp.drop_duplicates('key')['id_district'].isna().sum()} | konflik kode RTH: {n_conflict}")
    print(f"Kandidat variasi nama untuk dicek: {len(cand)}")
    if len(cand):
        print(cand.head(15).to_string(index=False))


if __name__ == "__main__":
    main()