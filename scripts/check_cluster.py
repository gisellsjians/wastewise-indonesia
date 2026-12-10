"""Diagnostik hasil klaster: ukuran, fitur pembeda, sebaran porsi TPA, nol persen_kelola, silhouette titik."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path("src/wastewise/analysis").resolve()))
from cluster import FITUR, prepare  # noqa: E402
from common import GOLD, load_cfg  # noqa: E402

c = load_cfg()["cluster"]
d, _ = prepare(c, c["nol_pengganti_pp"])
h = pd.read_csv(GOLD / "cluster_hasil.csv")
m = d.merge(h[["id_kabkota", "klaster", "silhouette_titik"]], on="id_kabkota", validate="1:1")
assert len(m) == len(h) == 281

print("Ukuran klaster:")
print(m.groupby("klaster").size().rename("n").to_frame().assign(pct=lambda x: (100 * x["n"] / len(m)).round(1)).to_string())

z = (m[FITUR] - m[FITUR].mean()) / m[FITUR].std(ddof=0)
print("\nRata-rata fitur terstandar per klaster (positif = di atas rata-rata semua daerah):")
print(z.groupby(m["klaster"]).mean().round(2).T.to_string())

p = pd.cut(m["porsi_tpa_sanitary"], [-0.001, 0, 0.999999, 1], labels=["tepat_0", "antara", "tepat_1"])
print("\nPorsi TPA sanitary, % per klaster:")
print((pd.crosstab(m["klaster"], p, normalize="index") * 100).round(1).to_string())

print("\npersen_kelola = 0 dan silhouette titik per klaster:")
print(m.groupby("klaster").agg(
    n_kelola_nol=("persen_kelola", lambda s: int((s == 0).sum())),
    sil_rata2=("silhouette_titik", "mean"),
    sil_negatif_pct=("silhouette_titik", lambda s: 100 * (s < 0).mean())).round(2).to_string())