# Keputusan Metodologi: WasteWise Indonesia

**Status: DIBEKUKAN pada 2026-12-08**, sebelum `cluster.py` dijalankan.
Yang sudah dilihat saat pembekuan: profil data raw (`profil_data.md`), agregat gold
(`agg_nasional_tahun`, `agg_panel_tren`), jumlah daerah 2024 per tabel, dan jumlah daerah
melapor per provinsi 2024. Belum ada hasil klaster, peringkat, atau skenario yang dilihat.

Aturan perubahan: isi di bawah tidak diedit. Perubahan ditulis di bagian "Revisi" dengan tanggal,
isi perubahan, dan alasan teknis (bug atau asumsi data yang terbukti salah). Hasil yang kurang
menarik bukan alasan. Bila tetap diubah, laporkan hasil sebelum dan sesudah perubahan.

## 1. Data dan pembersihan
- Tanpa imputasi. Nilai tidak valid ditandai atau dikosongkan, dan setiap aturan tercatat di
  `docs/log_pembersihan.csv`.
- Sentinel: hanya nilai persis 99999.99 menjadi kosong (ada di RTH dan Sumber). Ambang
  >= 99.999 tidak dipakai karena 536 nilai timbulan tahunan yang besar itu sah.
- TPA 2020-2022 menjadi kosong (nol di 100% baris pada kedua kolom). Nol di 2023-2024
  dipertahankan dan diberi bendera `tpa_nol`.
- `rezim_definisi`: 2020-2022 dan 2023-2024. Perubahan lintas rezim tidak ditafsirkan sebagai
  kinerja.
- Timbulan: satu sumber, yaitu tabel Capaian (tabel Timbulan identik 100%). Timbulan tahunan =
  harian x 365 (selisih maksimum 0,0182 ton). Perhitungan memakai 365 hari termasuk tahun kabisat.
- Komposisi: baris kosong seluruhnya, atau berjumlah di luar 95-105, tidak dipakai analisis.
  Alasannya tercatat di log dan ditampilkan di halaman Kualitas Data.
- Sumber: tidak dipakai di analisis inti (hanya 158 dari 1.060 baris terisi berjumlah 95-105,
  dan 28-36% baris kosong seluruhnya per tahun). Ditampilkan sebagai "terbatas".
- RTH: konteks saja, tidak menjadi fitur klaster. Hanya baris `rth_valid` yang dipakai.
- Kolom `periode` (selalu bernilai 2) dicatat dan tidak ditafsirkan.
- Wilayah: kunci kab/kota tanpa provinsi, dengan alias manual. Provinsi tiap kab/kota diambil dari
  tahun terbaru. Panel tetap = 133 daerah (kunci provinsi + kab/kota memberi 131 karena Kab. Sleman
  dan Kab. Kulon Progo tertulis "D.I. Yogyakarta" di 2020-2021).

## 2. Peringkat dan ketimpangan
- Metrik: persen terkelola, recycling rate, timbulan. Rata-rata berbobot timbulan dan median
  kab/kota ditampilkan berdampingan karena menjawab hal berbeda.
- Ambang: provinsi dengan >= 5 daerah melapor pada tahun yang dipilih masuk peringkat utama.
  Provinsi di bawah ambang tetap ditampilkan dengan label "data terbatas" dan tidak
  disembunyikan. Pada 2024: 26 dari 37 provinsi lolos, 11 berlabel. Dasarnya sebaran daerah melapor
  per provinsi 2024 (median 7; 4 provinsi hanya 1 daerah). Ambang ini konvensi, bukan hukum statistik.
- Ketidakpastian: bootstrap 1.000 resampel, interval persentil 95% untuk median per provinsi.
- Ketimpangan antardaerah: koefisien variasi dan rasio P90/P10. Indeks Theil dan Gini tidak dikerjakan.
- Peringkat dihitung per tahun. Perubahan peringkat lintas rezim tidak ditampilkan.

## 3. Tren
- Panel tetap 133 daerah. Indikator: timbulan, persen terkelola (berbobot dan median), recycling rate.
- Dua segmen (2020-2022 dan 2023-2024) dengan garis penanda 2023. Tidak ada kesimpulan kinerja
  lintas 2022 ke 2023, dan tidak ada peramalan (5 titik per daerah, satu terkena perubahan definisi).
- Sensitivitas: hitung ulang dengan panel longgar (ada di >= 4 dari 5 tahun). Bila arah atau kesimpulan
  berubah, dilaporkan.
- Indeks (2020 = 100) hanya untuk timbulan.

## 4. Tipologi daerah (klaster)
- Data: tahun 2024, capaian terisi dan `komposisi_valid`: 291 daerah. Dikeluarkan: 10 daerah yang
  TPA sanitary dan open dumping sama-sama 0 atau kosong (paling banyak 281 daerah), serta baris dengan
  persen di luar 0-100 pada fitur yang dipakai. Jumlahnya dicatat di `docs/log_klaster.csv`.
  Empat daerah komposisi valid yang tidak ada di Capaian 2024 tidak diklaster.
- Fitur (7): log(timbulan harian), persen terkelola, recycling rate, porsi TPA sanitary
  = sanitary / (sanitary + open dumping), serta CLR sisa makanan, plastik, kertas/karton.
- Komposisi: CLR dihitung atas 9 jenis. Nilai kosong di baris valid dianggap 0, nol diganti 0,5 poin
  persen, lalu dinormalisasi ke 100.
- Bila dua fitur berkorelasi Spearman |r| > 0,85, satu dibuang (yang rata-rata |korelasi|-nya dengan
  fitur lain lebih tinggi).
- Penskalaan: StandardScaler. Outlier tidak dibuang.
- Sensitivitas yang dilaporkan: RobustScaler; pengganti nol 0,1 dan 1,0; rentang jumlah komposisi
  99-101; tanpa daerah ber-|robust z| > 3,5 pada fitur apa pun.
- Algoritma: K-Means (n_init = 50, seed 42) utama, Ward (jarak Euklides) pembanding, k = 3 sampai 6.
  GMM dan HDBSCAN tidak dikerjakan.
- Stabilitas (ambang berupa konvensi praktis):
  - Bootstrap 200 subsampel (80% tanpa pengembalian). Label subsampel dibandingkan dengan klaster
    penuh pada titik yang sama. Lulus bila median ARI >= 0,70.
  - ARI K-Means vs Ward pada k terpilih >= 0,50.
  - ARI antar 20 seed hanya cek konvergensi, dan dilaporkan.
  - Bila tidak lulus, hasil dilaporkan "tidak stabil" dan tidak dipakai sebagai dasar keputusan.
- Aturan memilih k, berurutan: (1) buang k yang tidak lulus ARI bootstrap; (2) pilih silhouette
  tertinggi; (3) tolak k yang punya klaster < 5% anggota, atau dua klaster yang selisih rata-rata
  terstandar semua fiturnya < 0,5 SD, lalu ambil k terbaik berikutnya. Elbow, Calinski-Harabasz, dan
  Davies-Bouldin dilaporkan sebagai pendukung dan tidak menentukan.
- Silhouette dilaporkan dengan kategori Kaufman-Rousseeuw: <= 0,25 tidak ada struktur berarti;
  0,26-0,50 lemah; 0,51-0,70 wajar; > 0,70 kuat. Klaster dengan silhouette <= 0,25 disebut
  "pengelompokan deskriptif" dan tidak dipakai untuk rekomendasi.
- Nama klaster ditulis setelah melihat profil. PCA 2D hanya untuk gambar.

## 5. Skenario potensi pengurangan
- Potensi (ton/tahun) = timbulan tahunan x porsi sisa makanan x porsi dikompos.
- Tahun 2024, hanya daerah `komposisi_valid` dengan sisa makanan terisi. Jumlah daerah yang tercakup
  selalu ditulis. Tidak diekstrapolasi ke daerah lain.
- Porsi dikompos 10%, 30%, 50% adalah asumsi, bukan prediksi. Hasil ditampilkan sebagai rentang dengan
  teks: "perkiraan pada asumsi tertentu, bukan target dan bukan ramalan".

## 6. Batasan yang wajib tertulis di dashboard dan laporan
- Timbulan sebagian bisa berupa estimasi, bukan pengukuran langsung.
- Penurunan persen terkelola 2022 ke 2023 bertepatan dengan perubahan struktur data, jadi
  kemungkinan perubahan pelaporan, bukan kinerja.
- Klaster dan skenario hanya mencakup daerah dengan komposisi valid (291 dari 355 daerah Capaian
  2024). Daerah yang tidak punya komposisi valid bisa berbeda secara sistematis.
- Hasil dibaca sebagai pola dan asosiasi, bukan sebab-akibat.

## 7. Revisi
(kosong)

## 8. Persetujuan anggota
- [ ] A
- [ ] B
- [ ] C