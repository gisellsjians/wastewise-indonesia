# WasteWise Indonesia

Analisis data pengelolaan sampah kabupaten/kota di Indonesia tahun 2020-2024 dari Sistem Informasi Pengelolaan Sampah
Nasional (SIPSN), Kementerian Lingkungan Hidup. Proyek ini mencakup pipeline ETL, analisis, dan dashboard Streamlit.

Final project mata kuliah Analisis Big Data, Institut Teknologi Sepuluh Nopember.

**Dashboard:** https://github.com/gisellsjians/wastewise-indonesia

## Daftar isi

- [Latar belakang](#latar-belakang)
- [Data](#data)
- [Alur pengolahan](#alur-pengolahan)
- [Metode](#metode)
- [Hasil](#hasil)
- [Dashboard](#dashboard)
- [Menjalankan dashboard](#menjalankan-dashboard)
- [Menjalankan pipeline](#menjalankan-pipeline)
- [Tes](#tes)
- [Struktur folder](#struktur-folder)
- [Dokumentasi](#dokumentasi)
- [Tim](#tim)

## Latar belakang

Data SIPSN tersebar di banyak file, jumlah daerah yang tercatat berubah tiap tahun, dan sebagian nilainya kosong atau
janggal. Proyek ini menggabungkan data tersebut untuk menjawab lima pertanyaan:

1. Daerah mana yang paling tertinggal, dan bagaimana trennya?
2. Apakah kabupaten/kota bisa dikelompokkan menurut profil sampahnya?
3. Berapa potensi pengurangan sampah lewat pengomposan?
4. Daerah mana yang datanya hilang atau janggal?
5. Karakteristik apa yang berkaitan dengan tingkat pengelolaan tinggi atau rendah?

## Data

25 file Excel (5 tabel x 5 tahun), total 7.415 baris.

| Tabel | Isi | Baris | Penggunaan |
|---|---|---|---|
| Capaian | Timbulan, pengurangan, penanganan, persen terkelola | 1.545 | Tabel utama |
| Komposisi | Persentase 9 jenis sampah | 1.551 | Baris yang valid saja |
| RTH | Luas wilayah dan ruang terbuka hijau | 1.223 | Fitur klasifikasi |
| Timbulan | Timbulan harian dan tahunan | 1.545 | Tidak dipakai, isinya sama dengan Capaian |
| Sumber | Asal sampah | 1.551 | Tidak dipakai di analisis, banyak yang kosong |

Jumlah daerah yang tercatat di tabel Capaian:

| 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|
| 234 | 232 | 331 | 393 | 355 |

File Excel tidak disertakan di repo. Hasil olahannya ada di `data/gold`.

## Alur pengolahan

```
25 Excel -> Raw -> Clean -> Gold -> Analisis -> Tes -> PostgreSQL -> Dashboard
```

| Tahap | Proses | Kode |
|---|---|---|
| Raw | Excel digabung per tabel, nilai tidak diubah | `etl/load.py` |
| Clean | Nama wilayah dibakukan, nilai tidak valid dikosongkan atau ditandai | `etl/clean.py` |
| Gold | Tabel dimensi, fakta, dan ringkasan | `etl/gold.py` |
| Analisis | Peringkat, tren, klaster, klasifikasi, skenario, kualitas data | `analysis/`, `etl/quality.py` |
| Tes | Pemeriksaan tabel gold | `tests/test_gold.py` |
| Load | 27 tabel gold dimuat ke PostgreSQL dalam satu transaksi | `etl/to_postgres.py` |

Data diproses secara batch dan selalu diulang untuk semua tahun, karena SIPSN dirilis per tahun dan analisisnya butuh
data lima tahun sekaligus.

Aturan pembersihan:

- Nilai 99999,99 dianggap tidak tersedia dan dikosongkan.
- Persentase di luar 0-100 ditandai, nilainya tidak diubah.
- Komposisi dipakai jika jumlah 9 jenis sampah berada di 95-105%.
- Kolom TPA 2020-2022 dikosongkan karena semuanya bernilai 0.
- Nilai kosong di tabel gold tidak diisi.
- Data 2020-2022 dan 2023-2024 dipisah karena struktur data SIPSN berubah pada 2023.

### DAG Airflow

DAG `wastewise_pipeline` terdiri dari 15 task:

```
registry -> raw -> clean -> gold -> kualitas_data
              \                  -> verifikasi_excel
               profil_data       -> analisis_ranking, analisis_tren, analisis_skenario,
                                    analisis_klaster, analisis_klasifikasi
                                 -> profil_kabkota -> uji_gold -> muat_postgres
```

Kalau `uji_gold` gagal, data tidak dimuat ke PostgreSQL.

### Tools

| Kebutuhan | Tools |
|---|---|
| Pengolahan data | Python 3.11, pandas, NumPy, PyArrow, openpyxl |
| Analisis dan machine learning | scikit-learn, SciPy |
| Database | PostgreSQL 16, SQLAlchemy |
| Otomatisasi | Apache Airflow 3.1, Docker Compose |
| Dashboard | Streamlit, Plotly |
| Tes | pytest |

## Metode

| Analisis | Metode |
|---|---|
| Peringkat dan ketimpangan | Rata-rata berbobot timbulan, median, interval bootstrap 1.000 kali, selisih P90-P10. Provinsi dengan kurang dari 5 daerah diberi label "data terbatas" |
| Tren | Panel tetap 133 daerah yang ada di kelima tahun, dibandingkan dengan panel longgar (minimal 4 tahun) |
| Klaster | K-Means dengan 7 fitur, k = 3-6, pembanding Ward. Jumlah klaster dipilih dari ARI bootstrap dan silhouette |
| Klasifikasi | Random Forest dengan 14 fitur, pembanding Logistic Regression dan baseline. Validasi silang 5 lipatan yang dibagi per daerah |
| Skenario pengomposan | Timbulan x porsi sisa makanan x porsi dikompos (asumsi 10%, 30%, 50%) |
| Kualitas data | Cek kelengkapan dan validitas, serta robust z-score untuk perubahan timbulan |

## Hasil

### Peringkat 2024

26 dari 37 provinsi masuk peringkat.

| Peringkat | Provinsi | Rata-rata berbobot | Median |
|---|---|---|---|
| 1 | Sumatera Utara | 54,3% | 3,3% |
| 2 | Kepulauan Riau | 49,3% | 17,5% |
| 3 | Kalimantan Selatan | 48,1% | 57,8% |
| 24 | Maluku | 3,8% | 2,2% |
| 25 | Papua | 3,6% | 3,6% |
| 26 | Nusa Tenggara Timur | 3,1% | 0,7% |

Rata-rata Sumatera Utara tinggi karena ditopang daerah dengan timbulan besar. Separuh daerahnya hanya mengelola 3,3%
sampahnya atau kurang.

### Tren pada 133 daerah yang sama

| Tahun | Timbulan (juta ton) | Rata-rata terkelola | Median terkelola |
|---|---|---|---|
| 2020 | 18,46 | 64,5% | 66,0% |
| 2021 | 18,05 | 67,9% | 71,6% |
| 2022 | 18,30 | 73,5% | 73,9% |
| 2023 | 18,66 | 48,6% | 29,7% |
| 2024 | 18,81 | 46,8% | 40,1% |

Penurunan pada 2023 bersamaan dengan perubahan struktur data SIPSN, jadi tidak dibaca sebagai penurunan kinerja.

### Klaster

281 daerah, data 2024. Angka di tabel adalah median.

| Klaster | Daerah | Ciri | Ton/hari | Terkelola | Daur ulang |
|---|---|---|---|---|---|
| 1 | 106 | Timbulan lebih kecil, open dumping | 110 | 3,6% | 1,8% |
| 2 | 98 | TPA sanitary/controlled | 183 | 67,5% | 16,8% |
| 3 | 77 | Timbulan terbesar, open dumping | 365 | 13,1% | 8,2% |

Silhouette 0,197, artinya batas antarkelompok lemah. Hasil ini hanya dipakai sebagai gambaran umum.

### Klasifikasi

577 baris dari 343 daerah, data 2023-2024. Kelas "tinggi" berarti persen terkelola di atas atau sama dengan median tahun
itu.

| Model | AUC | F1 | Akurasi |
|---|---|---|---|
| Random Forest | 0,689 | 0,604 | 61% |
| Logistic Regression | 0,654 | 0,603 | 61% |
| Baseline (kelas terbanyak) | 0,500 | 0,667 | 50% |

F1 baseline terlihat tinggi karena model itu selalu menebak satu kelas. Fitur yang paling berpengaruh adalah persen RTH,
timbulan harian, dan luas wilayah. Data RTH kosong di 39% baris, jadi pengaruhnya bisa juga mencerminkan kelengkapan
pelaporan.

### Potensi pengomposan

| Sisa makanan dikompos | Potensi per tahun | Dari timbulan tercakup |
|---|---|---|
| 10% | 1,33 juta ton | 4% |
| 30% | 3,98 juta ton | 13% |
| 50% | 6,64 juta ton | 21% |

Dihitung dari 290 daerah. Porsi yang dikompos adalah asumsi, bukan prediksi.

### Kualitas data

- 355 dari 475 daerah tercatat pada 2024 (75%).
- 20 daerah tidak pernah tercatat di tabel Capaian selama 2020-2024.
- 261 catatan perlu diperiksa, paling banyak perubahan timbulan antartahun (85) dan persen terkelola 0% (75).

### Keterbatasan

- Sebagian timbulan bisa berupa estimasi daerah.
- Klaster, klasifikasi, dan skenario hanya mencakup daerah dengan data komposisi yang valid.
- Satuan kolom TPA dan RTH belum dikonfirmasi ke dokumentasi SIPSN.
- Hasil analisis menunjukkan pola, bukan sebab-akibat.

## Dashboard

| Halaman | Isi |
|---|---|
| Beranda | Ringkasan nasional dan cakupan pelaporan |
| Peringkat | Peringkat provinsi dan kabupaten/kota, peta, kesenjangan antardaerah |
| Rapor Kota Saya | Profil satu kabupaten/kota |
| Kualitas Data | Kelengkapan, catatan anomali, unduh data |
| Tren | Perkembangan 133 daerah yang sama |
| Tipologi | Hasil klaster |
| Skenario | Simulasi pengomposan |
| Prediksi | Simulasi dan evaluasi Random Forest |

## Menjalankan dashboard

Butuh Python 3.11. Docker dan file Excel tidak diperlukan.

```powershell
git clone https://github.com/gisellsjians/wastewise-indonesia
cd wastewise-indonesia
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app/Beranda.py
```

Di Mac/Linux, aktifkan venv dengan `source .venv/bin/activate`. Dashboard terbuka di http://localhost:8501.

Dashboard membaca PostgreSQL kalau tersedia. Kalau tidak, datanya diambil dari file Parquet di `data/gold`.

## Menjalankan pipeline

Butuh Docker Desktop dan 25 file Excel SIPSN.

1. Simpan file Excel di folder sesuai tahunnya. Nama filenya ada di [docs/sumber_data.md](docs/sumber_data.md).

   ```
   data/source/2020/   5 file
   data/source/2021/   5 file
   data/source/2022/   5 file
   data/source/2023/   5 file
   data/source/2024/   5 file
   ```

2. Jalankan PostgreSQL dan Airflow.

   ```powershell
   copy .env.example .env
   docker compose up -d --build
   ```

3. Buka http://localhost:8080, aktifkan DAG `wastewise_pipeline`, lalu klik Trigger.

4. Setelah semua task hijau, jalankan dashboard yang membaca PostgreSQL.

   ```powershell
   docker compose --profile dashboard up -d
   ```

| Layanan | Alamat |
|---|---|
| Airflow | http://localhost:8080 |
| Dashboard | http://localhost:8501 |
| PostgreSQL | `localhost:5433` |

Untuk mematikan semuanya:

```powershell
docker compose --profile dashboard down
```

DAG menulis ulang file di `data/gold`, jadi `git status` akan menampilkan perubahan. Angka Random Forest juga bisa
sedikit berbeda antara Windows dan Docker.

### Kendala umum

| Kendala | Solusi |
|---|---|
| Task `registry` gagal | Cek jumlah, nama, dan folder file Excel |
| DAG tidak muncul | Tunggu sekitar 1 menit, lalu cek `docker compose logs airflow --tail 100` |
| Port sudah dipakai | Ubah port di `docker-compose.yml` |

## Tes

```powershell
pytest -q tests
```

Ada 20 tes untuk tabel gold, antara lain kunci unik, jumlah daerah per tahun, dan hasil tiap analisis.

## Struktur folder

```
airflow/dags/          DAG pipeline
app/                   dashboard Streamlit
  components/          komponen tampilan
  pages/               halaman dashboard
config/                pengaturan, daftar file, pembakuan nama wilayah
data/gold/             tabel hasil olahan (CSV dan Parquet)
docker/                Dockerfile Airflow dan inisialisasi database
docs/                  dokumentasi
scripts/               pemeriksaan data dan pembuat kamus
src/wastewise/
  etl/                 load, clean, gold, kualitas data, muat ke PostgreSQL
  analysis/            peringkat, tren, klaster, klasifikasi, skenario
tests/                 tes tabel gold
```

## Dokumentasi

| File | Isi |
|---|---|
| [sumber_data.md](docs/sumber_data.md) | Asal data dan daftar file |
| [keputusan.md](docs/keputusan.md) | Aturan metodologi dan catatan hasil |
| [kamus_data.md](docs/kamus_data.md) | Arti kolom di 27 tabel gold |
| [profil_data.md](docs/profil_data.md) | Hasil pemeriksaan data mentah |
| [panduan_dashboard.md](docs/panduan_dashboard.md) | Aturan tampilan dan tabel yang dipakai tiap halaman |

## Tim

| Nama | NRP |
|---|---|
| Ghisele Valerin Sharent Milano | 5052241005 |
| Ghalib Ibrahim Zardy | 5052231028 |
| Elena Miska Faradisa | 5052241022 |

## Sumber

- Data: [SIPSN, Kementerian Lingkungan Hidup](https://sampahnasional.kemenlh.go.id), diunduh 5 Desember 2026
- Batas provinsi: [GeoJson-Indonesia-38-Provinsi](https://github.com/ardian28/GeoJson-Indonesia-38-Provinsi) (lisensi MIT)
