"""Tipologi daerah (keputusan.md bagian 4). Semua parameter dibaca dari config/settings.yaml.

Keluaran: data/gold/{cluster_hasil, cluster_evaluasi, cluster_profil, cluster_sensitivitas},
docs/log_klaster.csv, docs/cluster_korelasi.csv. Nama klaster TIDAK dibuat di sini: tulis setelah
melihat profil di config/nama_klaster.csv (kolom: klaster,nama_klaster) lalu jalankan ulang.

Tafsiran dua aturan yang kalimatnya bisa dibaca ganda (dicatat di keputusan.md bagian 7):
- "selisih terstandar semua fiturnya < 0,5 SD" = selisih absolut pusat dua klaster pada SEMUA fitur
  (ruang terstandar) < 0,5, yaitu max |selisih| < 0,5.
- Analisis sensitivitas memakai fitur dan k terpilih yang sama dengan analisis utama.
Penandaan penggunaan (aturan beku): untuk_rekomendasi = silhouette > batas DAN status "stabil".
Jalankan dari root repo: python src/wastewise/analysis/cluster.py (sekitar 10 menit karena bootstrap).
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from common import GOLD, ROOT, cek, load_cfg, save
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score,
                             silhouette_samples, silhouette_score)
from sklearn.preprocessing import RobustScaler, StandardScaler

KOMP = ["Sisa Makanan", "Kayu Ranting", "Kertas/Karton", "Plastik", "Logam",
        "Kain", "Karet/Kulit", "Kaca", "Lainnya"]
CLR_COLS = {"Sisa Makanan": "clr_sisa_makanan", "Plastik": "clr_plastik", "Kertas/Karton": "clr_kertas_karton"}
FITUR = ["log_timbulan_harian", "persen_kelola", "persen_recycling_rate", "porsi_tpa_sanitary", *CLR_COLS.values()]
KOMP_SENS, ZERO_SENS, ROBUST_Z = (99, 101), (0.1, 1.0), 3.5
MIN_SHARE, MIN_DIFF_SD, N_SEED_CHECK = 0.05, 0.5, 20
DOCS = ROOT / "docs"


def drop(d: pd.DataFrame, mask: pd.Series, label: str, log: list) -> pd.DataFrame:
    """Keluarkan baris ber-mask True dan catat jumlahnya di log."""
    out = d[~mask]
    log.append({"langkah": label, "n_sebelum": len(d), "n_dikeluarkan": int(mask.sum()), "n_sesudah": len(out)})
    return out


def clr_features(d: pd.DataFrame, zero_pp: float) -> pd.DataFrame:
    """CLR atas 9 jenis: kosong -> 0, nol -> zero_pp poin persen, normalisasi ke 100, lalu CLR."""
    x = d[KOMP].fillna(0).to_numpy(float)
    x = np.where(x <= 0, zero_pp, x)
    lx = np.log(100 * x / x.sum(axis=1, keepdims=True))
    out = pd.DataFrame(lx - lx.mean(axis=1, keepdims=True), columns=KOMP, index=d.index)
    return out[list(CLR_COLS)].rename(columns=CLR_COLS)


def prepare(c: dict, zero_pp: float, jml_range: tuple | None = None) -> tuple[pd.DataFrame, list]:
    """Bangun data klaster tahun terpilih beserta log pengeluaran tiap langkah."""
    th = c["tahun"]
    kom = pd.read_csv(GOLD / "fact_komposisi.csv")
    kom = kom[kom["tahun"] == th][["id_kabkota", "jumlah_baris", *KOMP]]
    cap = pd.read_csv(GOLD / "fact_capaian.csv")
    cols = ["id_kabkota", "jml_timbulan_harian", "persen_kelola", "persen_recycling_rate",
            "jml_sampah_tpa_sanitary_control", "jml_sampah_tpa_open_dumping"]
    cap = cap[cap["tahun"] == th][cols]
    log = [{"langkah": f"komposisi_valid_{th}", "n_sebelum": len(kom), "n_dikeluarkan": 0, "n_sesudah": len(kom)}]
    if jml_range is not None:
        kom = drop(kom, ~kom["jumlah_baris"].between(*jml_range), f"jumlah_komposisi_di_luar_{jml_range}", log)
    d = kom.merge(cap, on="id_kabkota", how="inner", validate="1:1")
    log.append({"langkah": "tidak_ada_di_capaian", "n_sebelum": len(kom),
                "n_dikeluarkan": len(kom) - len(d), "n_sesudah": len(d)})
    s = d["jml_sampah_tpa_sanitary_control"].fillna(0)
    o = d["jml_sampah_tpa_open_dumping"].fillna(0)
    d = drop(d, (s + o) <= 0, "tpa_sanitary_dan_open_dumping_nol_atau_kosong", log)
    bad = (~d["persen_kelola"].between(0, 100) | ~d["persen_recycling_rate"].between(0, 100)
           | ~(d["jml_timbulan_harian"] > 0))
    d = drop(d, bad, "persen_di_luar_0_100_atau_timbulan_tidak_valid", log).reset_index(drop=True)
    s, o = d["jml_sampah_tpa_sanitary_control"].fillna(0), d["jml_sampah_tpa_open_dumping"].fillna(0)
    d["log_timbulan_harian"] = np.log(d["jml_timbulan_harian"])
    d["porsi_tpa_sanitary"] = s / (s + o)
    d = pd.concat([d, clr_features(d, zero_pp)], axis=1)
    dim = pd.read_csv(GOLD / "dim_wilayah.csv", usecols=["id_kabkota", "provinsi", "kabkota"])
    return d.merge(dim, on="id_kabkota", how="left"), log


def drop_correlated(X: pd.DataFrame, thr: float) -> tuple[list, list]:
    """Selama ada pasangan |Spearman| > thr, buang fitur dengan rata-rata |r| lebih tinggi."""
    cols, dropped = list(X.columns), []
    while len(cols) > 1:
        r = X[cols].corr(method="spearman").abs().to_numpy(copy=True)  # copy: array hasil pandas baca-saja
        np.fill_diagonal(r, 0)
        i, j = np.unravel_index(np.argmax(r), r.shape)
        if r[i, j] <= thr:
            break
        out, keep = (cols[i], cols[j]) if r[i].mean() >= r[j].mean() else (cols[j], cols[i])
        dropped.append({"dibuang": out, "pasangan": keep, "spearman": round(float(r[i, j]), 3)})
        cols.remove(out)
    return cols, dropped


def robust_outlier(X: pd.DataFrame) -> pd.Series:
    """True bila |robust z| > 3,5 pada fitur apa pun."""
    med = X.median()
    mad = (X - med).abs().median().replace(0, np.nan)
    return (0.6745 * (X - med) / mad).abs().gt(ROBUST_Z).any(axis=1)


def fit_km(X: np.ndarray, k: int, seed: int, n_init: int) -> KMeans:
    """K-Means dengan seed tetap."""
    return KMeans(n_clusters=k, n_init=n_init, random_state=seed).fit(X)


def evaluate(X: np.ndarray, c: dict) -> pd.DataFrame:
    """Metrik per k: silhouette, inertia, CH, DB, ukuran, jarak pusat, ARI bootstrap/seed/Ward."""
    seed, n_init = c["seed"], c["n_init"]
    n, m = len(X), int(round(c["bootstrap_frac"] * len(X)))
    rows = []
    for k in range(c["k_range"][0], c["k_range"][1] + 1):
        km = fit_km(X, k, seed, n_init)
        lab = km.labels_
        rng = np.random.default_rng(seed)
        boot = np.array([adjusted_rand_score(lab[i], fit_km(X[i], k, seed, n_init).labels_)
                         for i in (rng.choice(n, size=m, replace=False) for _ in range(c["bootstrap_n"]))])
        seeds = [adjusted_rand_score(lab, fit_km(X, k, s, n_init).labels_)
                 for s in range(seed + 1, seed + 1 + N_SEED_CHECK)]
        ctr = km.cluster_centers_
        rows.append({
            "k": k, "silhouette": silhouette_score(X, lab), "inertia": km.inertia_,
            "calinski_harabasz": calinski_harabasz_score(X, lab), "davies_bouldin": davies_bouldin_score(X, lab),
            "ukuran_min_pct": 100 * np.bincount(lab).min() / n,
            "selisih_pusat_min_sd": min(np.abs(ctr[a] - ctr[b]).max() for a, b in combinations(range(k), 2)),
            "ari_boot_median": np.median(boot), "ari_boot_p5": np.percentile(boot, 5),
            "ari_seed_min": min(seeds),
            "ari_kmeans_ward": adjusted_rand_score(lab, AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X))})
        print(f"  k={k}: silhouette {rows[-1]['silhouette']:.3f} | ARI bootstrap median {rows[-1]['ari_boot_median']:.3f}")
    return pd.DataFrame(rows)


def choose_k(ev: pd.DataFrame, c: dict) -> tuple[pd.Series, str, str]:
    """Aturan memilih k (berurutan): lulus ARI bootstrap -> silhouette tertinggi -> tolak klaster kecil/berhimpit."""
    ev = ev.assign(lulus_ari_boot=ev["ari_boot_median"] >= c["ari_bootstrap_min"],
                   lulus_ukuran=ev["ukuran_min_pct"] >= 100 * MIN_SHARE,
                   lulus_pisah=ev["selisih_pusat_min_sd"] >= MIN_DIFF_SD)
    pool = ev[ev["lulus_ari_boot"]]
    pool = (pool if not pool.empty else ev).sort_values("silhouette", ascending=False)
    ok = pool[pool["lulus_ukuran"] & pool["lulus_pisah"]]
    pick = (ok if not ok.empty else pool).iloc[0]
    alasan = []
    if not pick["lulus_ari_boot"]:
        alasan.append(f"ARI bootstrap median {pick['ari_boot_median']:.2f} < {c['ari_bootstrap_min']}")
    if pick["ari_kmeans_ward"] < c["ari_metode_min"]:
        alasan.append(f"ARI K-Means vs Ward {pick['ari_kmeans_ward']:.2f} < {c['ari_metode_min']}")
    if not (pick["lulus_ukuran"] and pick["lulus_pisah"]):
        alasan.append("klaster terlalu kecil atau berhimpit")
    status = "tidak_stabil" if alasan else "stabil"
    return pick, status, "; ".join(alasan) or "lulus ARI bootstrap dan ARI antarmetode"


def kategori_silhouette(s: float, batas: float) -> str:
    """Kategori Kaufman-Rousseeuw sesuai keputusan.md."""
    if s <= batas:
        return "tidak ada struktur berarti (pengelompokan deskriptif)"
    return "lemah" if s <= 0.50 else "wajar" if s <= 0.70 else "kuat"


def run_variant(c: dict, kept: list, k: int, ref: pd.Series, scaler=StandardScaler,
                zero_pp: float | None = None, jml_range=None, drop_out: bool = False) -> dict:
    """Jalankan ulang pada k terpilih dengan satu variasi; bandingkan dengan klaster utama (ARI)."""
    d, _ = prepare(c, c["nol_pengganti_pp"] if zero_pp is None else zero_pp, jml_range)
    if drop_out:
        d = d[~robust_outlier(d[kept])]
    X = scaler().fit_transform(d[kept])
    lab = fit_km(X, k, c["seed"], c["n_init"]).labels_
    s = pd.Series(lab, index=d["id_kabkota"].to_numpy())
    common = s.index.intersection(ref.index)
    return {"n_daerah": len(d), "n_bersama_dgn_utama": len(common), "silhouette": round(silhouette_score(X, lab), 3),
            "ari_vs_utama": round(adjusted_rand_score(ref[common], s[common]), 3)}


def attach_names(hasil: pd.DataFrame) -> pd.DataFrame:
    """Gabungkan nama klaster dari config/nama_klaster.csv; yang belum ada diberi 'belum diberi nama'."""
    path = ROOT / "config" / "nama_klaster.csv"
    if path.exists():
        hasil = hasil.merge(pd.read_csv(path, encoding="utf-8-sig"), on="klaster", how="left")
    else:
        hasil["nama_klaster"] = None
    hasil["nama_klaster"] = hasil["nama_klaster"].astype("string").fillna("belum diberi nama")
    return hasil

def check_names_file() -> None:
    """Gagal cepat bila config/nama_klaster.csv ada tetapi tidak terbaca (sebelum bootstrap yang lama)."""
    path = ROOT / "config" / "nama_klaster.csv"
    if path.exists():
        n = pd.read_csv(path, encoding="utf-8-sig")
        assert {"klaster", "nama_klaster"} <= set(n.columns), f"Kolom tidak sesuai: {list(n.columns)}"
        assert n["klaster"].is_unique and n["nama_klaster"].notna().all(), "klaster ganda atau nama kosong"

def main() -> None:
    c = load_cfg()["cluster"]
    check_names_file()
    d, log = prepare(c, c["nol_pengganti_pp"])
    print("Pemeriksaan terhadap angka saat pembekuan:")
    cek("komposisi valid 2024", log[0]["n_sesudah"], 295)
    cek("gabungan dengan Capaian 2024", log[1]["n_sesudah"], 291)
    cek("TPA nol/kosong dikeluarkan", log[2]["n_dikeluarkan"], 10)
    print(pd.DataFrame(log).to_string(index=False))

    kept, dropped = drop_correlated(d[FITUR], c["korelasi_buang"])
    d[FITUR].corr(method="spearman").round(3).to_csv(DOCS / "cluster_korelasi.csv", encoding="utf-8")
    print(f"\nFitur dipakai ({len(kept)}): {kept}\nFitur dibuang karena korelasi: {dropped or 'tidak ada'}")
    X = StandardScaler().fit_transform(d[kept])

    print(f"\nEvaluasi k = {c['k_range'][0]}..{c['k_range'][1]} (n = {len(d)}):")
    ev = evaluate(X, c)
    pick, status, alasan = choose_k(ev, c)
    k = int(pick["k"])
    batas = c["silhouette_tidak_ada_struktur"]
    kat = kategori_silhouette(pick["silhouette"], batas)
    rek = bool(pick["silhouette"] > batas and status == "stabil")
    print(f"\nk terpilih = {k} | silhouette {pick['silhouette']:.3f} ({kat})\nstatus: {status} ({alasan})"
          f"\nuntuk_rekomendasi: {rek}")

    km = fit_km(X, k, c["seed"], c["n_init"])
    order = pd.Series(km.labels_).value_counts().index
    lab = pd.Series(km.labels_).map({old: i + 1 for i, old in enumerate(order)}).to_numpy()
    print("Ukuran klaster (nomor 1 = terbesar):", pd.Series(lab).value_counts().sort_index().to_dict())
    pca = PCA(n_components=2, random_state=c["seed"])
    xy = pca.fit_transform(X)
    hasil = d[["id_kabkota", "provinsi", "kabkota"]].assign(
        tahun=c["tahun"], klaster=lab, k_terpilih=k, status_stabilitas=status,
        kategori_silhouette=kat, untuk_rekomendasi=rek,
        keterangan=("boleh dipakai sebagai gambaran" if rek
                    else "pengelompokan deskriptif; tidak dipakai untuk rekomendasi"),
        jarak_ke_pusat=np.linalg.norm(X - km.cluster_centers_[km.labels_], axis=1).round(3),
        silhouette_titik=silhouette_samples(X, km.labels_).round(3),
        pca_1=xy[:, 0].round(3), pca_2=xy[:, 1].round(3))
    hasil = attach_names(hasil)

    cols = ["jml_timbulan_harian", "persen_kelola", "persen_recycling_rate", "porsi_tpa_sanitary", *KOMP]
    g = d.assign(klaster=lab).groupby("klaster")
    prof = g[cols].median().add_suffix("_median").join(g[cols].mean().add_suffix("_rata2")).join(g.size().rename("n_daerah"))
    prof["pct_daerah"] = (100 * prof["n_daerah"] / len(d)).round(1)

    ref = pd.Series(lab, index=d["id_kabkota"].to_numpy())
    print("\nSensitivitas (k tetap, ARI terhadap klaster utama):")
    variants = {"RobustScaler": dict(scaler=RobustScaler),
                **{f"nol_pengganti_{z}".replace(".", ","): dict(zero_pp=z) for z in ZERO_SENS},
                "jumlah_komposisi_99-101": dict(jml_range=KOMP_SENS),
                "tanpa_outlier_robust_z_3,5": dict(drop_out=True)}
    sens = pd.DataFrame({n: run_variant(c, kept, k, ref, **kw) for n, kw in variants.items()}).T
    sens.index.name = "variasi"
    print(sens.to_string())

    ev = ev.assign(terpilih=ev["k"] == k, kategori_silhouette=[kategori_silhouette(s, batas)
                                                               for s in ev["silhouette"]]).round(3)
    print("\nEvaluasi per k:\n" + ev.to_string(index=False) + "\n\nProfil klaster (median):")
    print(prof.filter(like="_median").round(1).T.to_string() + "\n")
    pd.DataFrame(log).to_csv(DOCS / "log_klaster.csv", index=False, encoding="utf-8")
    save(hasil, "cluster_hasil")
    save(ev, "cluster_evaluasi")
    save(prof.round(3).reset_index(), "cluster_profil")
    save(sens.reset_index(), "cluster_sensitivitas")
    print(f"Varians PCA 2D: {pca.explained_variance_ratio_.round(3).tolist()} (hanya untuk gambar)")


if __name__ == "__main__":
    main()