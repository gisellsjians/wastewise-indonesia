"""Tulis requirements.txt dari paket langsung yang terpasang di venv (versi dikunci).

Jalankan dari root repo dengan venv aktif: python scripts/make_requirements.py
"""
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

GROUPS = {
    "ETL dan analisis": ["pandas", "numpy", "openpyxl", "pyarrow", "pyyaml",
                         "rapidfuzz", "scipy", "scikit-learn"],
    "Dashboard": ["streamlit", "plotly"],
    "Uji dan kualitas kode": ["pytest", "ruff"],
}

lines, missing = [], []
for group, pkgs in GROUPS.items():
    lines.append(f"# {group}")
    for pkg in pkgs:
        try:
            lines.append(f"{pkg}=={version(pkg)}")
        except PackageNotFoundError:
            missing.append(pkg)
    lines.append("")

Path("requirements.txt").write_text("\n".join(lines), encoding="utf-8")
print("Ditulis: requirements.txt")
print("Belum terpasang (tidak ditulis):", ", ".join(missing) or "-")