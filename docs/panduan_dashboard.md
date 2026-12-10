# Panduan Dashboard (untuk B)

## 1. Setup
```powershell
git clone https://github.com/gisellsjians/wastewise-indonesia
cd wastewise-indonesia
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q                      # harus lulus; berarti data gold sama dengan yang diverifikasi
streamlit run app/Beranda.py
```
Versi Python: [ISI]. Data ada di `data/gold` (sudah di Git). Excel asli tidak dibutuhkan.

## 2. Aturan kerja
- B hanya menyentuh `app/` (dan `requirements.txt` bila perlu). Jangan menjalankan skrip ETL atau analisis,
  jangan mengubah `data/gold`, dan jangan mengubah nama kolom gold. Butuh kolom atau tabel baru: minta ke A.
- Sebelum push: `git pull --rebase origin main`. Commit kecil dengan awalan `app:`.
- Dashboard hanya membaca `data/gold`. Hitung berat sudah dilakukan di skrip, jadi cukup filter dan agregasi ringan.

## 3. Struktur dan akses data
```
app/
  Beranda.py
  data_access.py
  components/
  pages/  1_Peringkat.py  2_Rapor_Kota_Saya.py  3_Kualitas_Data.py  4_Tren.py  5_Tipologi.py  6_Skenario.py
```
```python
# app/data_access.py
from pathlib import Path

import pandas as pd
import streamlit as st

GOLD = Path(__file__).resolve().parents[1] / "data" / "gold"


@st.cache_data
def gold(name: str) -> pd.DataFrame:
    """Baca satu tabel gold (Parquet menjaga tipe data)."""
    return pd.read_parquet(GOLD / f"{name}.parquet")
```
Format angka Indonesia di Plotly: `fig.update_layout(separators=",.")` (koma desimal, titik ribuan).

## 4. Halaman, tabel, dan kolom utama
| Halaman | Tabel gold | Kolom utama |
|---|---|---|
| Beranda | `agg_nasional_tahun`, `cakupan_data` | `tahun`, `n_daerah_melapor`, `timbulan_juta_ton` |
| Peringkat | `agg_provinsi_tahun`, `ranking_kabkota_tahun`, `ketimpangan_tahun` | `provinsi`, `n_melapor`, `kelola_berbobot_pct`, `kelola_median_pct`, `kelola_median_ci_bawah/atas`, `lolos_ambang`, `label_data`, `peringkat_*`; `persentil_persen_kelola`; `p90_minus_p10`, `cv` |
| Rapor Kota Saya | `profil_kabkota_terbaru`, `fact_capaian`, `fact_komposisi`, `status_data_wilayah` | `status_rapor`, `tahun_terbaru`, `jenis_dominan`, `jenis_dominan_pct`, `peringkat_prov_persen_kelola`, `prov_kelola_berbobot_pct`, `nama_klaster`, `tahun_tidak_ada_di_data` |
| Kualitas Data | `cakupan_data`, `status_data_wilayah`, `anomali_data`, `fact_*` | `n_capaian`, `n_komposisi_valid`, `pct_*_dari_dim`, `n_catatan_anomali`; `aturan`, `keterangan`; `status_komposisi` |
| Tren | `agg_panel_tren`, `agg_panel_sensitivitas`, `panel_kabkota`, `indeks_timbulan_panel` | `rezim_definisi`, `kelola_berbobot_pct`, `kelola_median_pct`, `panel` (tetap/longgar) |
| Tipologi | `cluster_hasil`, `cluster_profil`, `cluster_evaluasi` | `klaster`, `nama_klaster`, `untuk_rekomendasi`, `keterangan`, `pca_1`, `pca_2`; `n_daerah`, `*_median`; `silhouette` |
| Skenario | `skenario_ringkasan`, `skenario_provinsi`, `skenario_potensi` | `porsi_kompos_pct`, `potensi_ton`, `n_daerah`, `catatan` |

## 5. Aturan tampilan (wajib, dari docs/keputusan.md)
1. Tiap grafik menyebut jumlah daerah (n). Total nasional per tahun tidak dibandingkan langsung (cakupan berubah).
2. Daerah atau tahun tanpa data tampil "tidak ada di data SIPSN", bukan nol.
3. Tren memakai dua segmen (2020-2022 dan 2023-2024) dengan garis penanda 2023: "perubahan struktur data, bukan
   perbandingan kinerja". Tidak ada kalimat "naik" atau "turun" untuk 2022 ke 2023. Tampilkan rata-rata berbobot dan
   median berdampingan.
4. Peringkat dihitung per tahun. Jangan menampilkan perubahan peringkat lintas 2022 ke 2023. Provinsi
   `lolos_ambang = False` tetap tampil dengan label "data terbatas".
5. Persen terkelola = 0 diberi catatan "belum tentu nol nyata" (muncul sejak 2023).
6. Klaster berlabel "pengelompokan deskriptif" (`untuk_rekomendasi = False`). Saran tindakan tidak bersumber dari klaster.
   Daerah tanpa klaster (194 dari 475) tampil "belum dikelompokkan".
7. Rapor Kota: tampilkan "data terakhir: tahun X" dan `status_rapor`. 20 daerah tidak punya data capaian dan 61 tidak punya
   komposisi valid: tampilkan "tidak ada di data SIPSN" atau "komposisi tidak tersedia". Saran tindakan diambil dari
   `jenis_dominan` dan status TPA, ditulis umum dan tanpa klaim hasil.
8. Skenario berlabel "perkiraan pada asumsi tertentu, bukan target dan bukan ramalan", menyebut jumlah daerah
   tercakup (290 dari 355), dan tidak dijumlahkan dengan pengurangan yang sudah ada.
9. Kualitas Data: tombol unduh (`st.download_button`) untuk `fact_*` dan `anomali_data`. Pemeriksaan data hanya
   "perlu dilihat", bukan "salah".
10. Kotak "Cara membaca dan keterbatasan" di setiap halaman, bahasa awam. Format angka: `1,33 juta ton`, `7.415`.
11. Cantumkan sumber: SIPSN KLHK, tanggal akses [ISI].

## 6. Hal yang perlu dihindari
- Menghitung ulang klaster, peringkat, atau tren di aplikasi. Semua sudah ada di gold.
- Menulis "belum melapor" tanpa catatan. Dari 25 file tidak bisa dibedakan "belum melapor" dari "tidak dipublikasikan".
- Mendeploy publik sebelum `docs/sumber_data.md` (ketentuan penggunaan SIPSN, tugas C) selesai.

## 7. Kontak
Pertanyaan soal data, kolom, atau aturan: [ISI nama A]. Teks bahasa awam: [ISI nama C].