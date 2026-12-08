"""Seberapa besar penurunan persen_kelola 2023-2024 dijelaskan oleh nilai nol?"""
import pandas as pd

cap = pd.read_csv("data/gold/fact_capaian.csv")
st = pd.read_csv("data/gold/status_data_wilayah.csv")
panel = set(st.loc[st["dalam_panel_tetap"], "id_kabkota"])


def ringkas(d: pd.DataFrame) -> pd.Series:
    """Ringkasan sebaran persen_kelola dengan dan tanpa nol."""
    p = d["persen_kelola"]
    return pd.Series({"n": len(d), "n_nol": int((p == 0).sum()), "median_semua": p.median(),
                      "median_tanpa_nol": p[p > 0].median(), "pct_di_bawah_10": 100 * (p < 10).mean()})


for nama, d in (("Semua daerah", cap), ("Panel tetap", cap[cap["id_kabkota"].isin(panel)])):
    print(f"\n{nama}:")
    print(d.groupby("tahun").apply(ringkas, include_groups=False).round(1).to_string())