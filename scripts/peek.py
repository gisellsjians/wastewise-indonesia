"""Intip sheet dan 6 baris pertama tiap tabel (tahun 2020 dan 2024)."""
import pandas as pd

reg = pd.read_csv("config/file_registry.csv")
for _, r in reg[reg.tahun.isin([2020, 2024])].sort_values(["tabel", "tahun"]).iterrows():
    xl = pd.ExcelFile(r.path)
    df = xl.parse(xl.sheet_names[0], header=None, nrows=6)
    print(f"\n=== {r.tabel} {r.tahun} | sheets={xl.sheet_names} | shape={df.shape}")
    print(df.iloc[:, :8].to_string())