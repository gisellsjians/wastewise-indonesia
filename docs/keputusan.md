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

## 7. Revisi dan penambahan
Format: tanggal, jenis (koreksi, penambahan, klarifikasi, atau perubahan aturan), isi, alasan.
Perubahan aturan klaster, peringkat, atau skenario sesudah pembekuan: belum ada.

### 2026-12-08, koreksi berkas konfigurasi
- Pada commit pembekuan (`ed50c0f`), blok `cluster` di `config/settings.yaml` hanya memuat `tahun` dan
  `k_range`, diikuti baris placeholder "..." sehingga file tidak terbaca sebagai YAML (galat saat
  `etl/quality.py` pertama kali dijalankan). Parameter klaster lainnya (n_init, seed, bootstrap, ambang
  ARI, dan seterusnya) pada saat itu hanya tercatat di dokumen ini, bagian 4.
- Blok `cluster` dan `ranking` kemudian dilengkapi dengan nilai yang sama persis dengan bagian 4 dan
  bagian 2 dokumen ini. Tidak ada parameter yang diubah, dan belum ada hasil klaster pada saat koreksi.

### 2026-12-08, penambahan (bukan perubahan aturan)
- Tiga tabel kualitas data ditambahkan ke gold: `status_data_wilayah` (475 wilayah x 5 tahun),
  `cakupan_data` (provinsi x tahun), dan `anomali_data` (format panjang). Dibuat oleh
  `etl/quality.py`. Ketiganya hanya untuk halaman Kualitas Data dan tidak memengaruhi klaster,
  peringkat, tren, atau skenario.
- Aturan `lonjakan_timbulan` ditambahkan ke `anomali_data`: robust z > 3,5 pada log rasio timbulan
  antartahun, hanya panel tetap. Ambang 3,5 adalah konvensi. Berfungsi sebagai bendera "perlu
  dilihat", bukan penanda data salah.
- Aturan `persen_kelola_nol` ditambahkan ke `anomali_data` sebagai bendera "belum tentu nol nyata".
- Istilah di dashboard: daerah yang tidak ada di tabel suatu tahun diberi label "tidak ada di data
  SIPSN". Dari 25 file tidak bisa dibedakan daerah yang belum melapor dari daerah yang tidak
  dipublikasikan, sehingga label "belum melapor" saja tidak dipakai tanpa catatan itu.
- Penyebut persentase cakupan = 475 wilayah yang pernah muncul di data 2020-2024. Angka 514 hanya
  dipakai bila ada sumber resmi yang tercatat di `docs/sumber_data.md`.
- Tabel analisis ditambahkan ke gold (`analysis/ranking.py` dan `analysis/trend.py`, sesuai bagian
  2 dan 3): `agg_provinsi_tahun`, `ranking_kabkota_tahun`, `ketimpangan_tahun`, `panel_kabkota`,
  `agg_panel_sensitivitas`, `indeks_timbulan_panel`.

### 2026-12-08, verifikasi dengan kode (tanpa mengubah aturan)
| Hal | Hasil |
|---|---|
| Wilayah di `dim_wilayah` | 475 (2.375 pasangan wilayah-tahun) |
| Daerah di Capaian per tahun (2020-2024) | 234, 232, 331, 393, 355 (cocok dengan raw) |
| Timbulan nasional per tahun (juta ton) | 27,59; 28,59; 38,71; 43,26; 39,60 |
| Panel tetap | 133 daerah (timbulan panel 18,46; 18,05; 18,30; 18,66; 18,81 juta ton) |
| Baris Komposisi | 1.551 = 328 kosong + 33 terisi tapi tidak valid + 1.190 valid |
| Komposisi valid per tahun (2020-2024) | 171, 177, 259, 288, 295 |
| Pasangan wilayah-tahun tanpa baris Komposisi | 824 |
| Baris Sumber terisi, baris RTH | 1.060 dan 1.223 |
| Provinsi lolos ambang >= 5 daerah (2020-2024) | 20 dari 36, 17 dari 38, 26 dari 37, 28 dari 38, 26 dari 37 |
| Catatan anomali (total 261) | komposisi di luar rentang 33; persen di luar 0-100 20 (Capaian 12, RTH 8); RTH tidak valid 24; TPA nol 15; sentinel 9 (RTH 4, Sumber 5); lonjakan timbulan 85; persen terkelola nol 75 |
| Gold vs Excel asli (Capaian) | 1.545 kunci cocok; satu-satunya perbedaan adalah kolom TPA 2020-2022 (797 baris per kolom) yang sengaja dikosongkan; perbedaan tak terduga 0. Hanya tabel Capaian yang diperiksa; Komposisi, RTH, dan Sumber belum |

### 2026-12-08, catatan tentang aturan `lonjakan_timbulan` (tanpa mengubah aturan)
- Batas efektif robust z > 3,5 pada rasio timbulan antartahun: 2021 = 0,92-1,10; 2022 = 0,97-1,05;
  2023 = 0,97-1,06; 2024 = 0,96-1,06. Sebabnya 44-66% daerah berubah kurang dari 2% per tahun, sehingga
  MAD kecil dan batasnya sempit. Akibatnya 85 catatan (16% dari 532 pasangan daerah-tahun), tersebar
  merata antartahun (27, 20, 16, 22) dan arahnya campur.
- Ayunan besar pada daerah yang paling sering terbendera (Kab. Tegal, Kota Cilegon, Kota Denpasar)
  tercatat sama di Excel asli, jadi berasal dari data sumber.
- Aturan ini hanya bendera "perlu dilihat". Di dashboard diberi label "perubahan timbulan di luar kisaran
  umum panel", bukan "lonjakan". Tidak dipakai untuk membuang atau menyaring daerah.

### 2026-12-08, hasil sensitivitas panel (dilaporkan sesuai bagian 3, tanpa mengubah aturan)
- Panel longgar (ada di >= 4 dari 5 tahun) = 233 daerah (180, 204, 229, 230, 222 per tahun).
- Arah perubahan persen terkelola sama pada panel tetap dan longgar, kecuali rata-rata berbobot
  2023 ke 2024: panel tetap -1,73 poin, panel longgar +1,05 poin. Arah tidak robust, dibaca
  "relatif datar", bukan penurunan atau kenaikan.
- Besar perubahan 2020 ke 2022 berbeda antarpanel: berbobot +9,07 vs +3,93; median +7,88 vs +3,93.
- Penurunan 2022 ke 2023 searah dan besar di kedua panel (berbobot -24,95 vs -27,01; median -44,20
  vs -45,14), konsisten dengan perubahan struktur data. Tetap tidak ditafsirkan sebagai kinerja.
- Median panel tetap lebih tinggi daripada median semua daerah di semua tahun (misalnya 2023:
  29,67 vs 12,10). Panel tetap bukan sampel acak dan tidak mewakili nasional.

### 2026-12-08, catatan ketimpangan dan nol pada persen terkelola (tanpa mengubah aturan)
- `persen_kelola` = 0 muncul sejak 2023: 0 baris pada 2020-2022, 50 baris (12,7%) pada 2023, 25 baris
  (7,0%) pada 2024. Pada panel tetap hanya 1 baris (2023) dan 0 (2024), jadi hampir semua nol berasal
  dari daerah di luar panel.
- Akibatnya P10 = 0 (2023) dan 0,06 (2024), sehingga rasio P90/P10 tidak terdefinisi atau tidak
  stabil (1.307,8). Dilaporkan apa adanya, dilengkapi selisih P90 - P10 (2020-2024: 81,3; 80,2; 79,2;
  75,7; 78,4 poin). CV pada 2023-2024 di atas 1 (sebaran sangat miring).
- Nol tidak dikeluarkan dari peringkat, tren, atau ketimpangan (aturan beku tidak menyebut
  pengecualian). Penurunan bukan akibat nol saja: median semua daerah 2023 = 12,1% (16,7% tanpa nol),
  dan proporsi daerah di bawah 10% naik dari 3,6% (2022) ke 47,1% (2023), juga pada panel tetap
  (3,0% ke 27,1%). Di dashboard, nol diberi bendera "belum tentu nol nyata".

### 2026-12-08, klarifikasi tafsiran aturan klaster (ditulis sebelum `cluster.py` dijalankan)
Bukan perubahan aturan. Kalimat bagian 4 yang bisa dibaca ganda ditetapkan sebagai berikut:
- "selisih rata-rata terstandar semua fiturnya < 0,5 SD" dibaca: selisih terbesar antarpusat dua
  klaster, di antara fitur-fiturnya (ruang terstandar), kurang dari 0,5.
- Analisis sensitivitas memakai fitur dan k terpilih yang sama dengan analisis utama, dan label
  dibandingkan dengan ARI pada daerah yang sama.
- ARI antar seed memakai 20 seed (43-62) dan dilaporkan sebagai ARI minimum.
- Bila tidak ada k yang lulus ARI bootstrap, k dengan silhouette tertinggi tetap ditulis ke
  `cluster_hasil` dengan `status_stabilitas = tidak_stabil`, dan tidak dipakai sebagai dasar rekomendasi.
- `komposisi_valid` memakai kolom `jumlah_baris` di `fact_komposisi` (jumlah sembilan jenis per baris).
  CLR dihitung atas 9 jenis, dan hanya sisa makanan, plastik, dan kertas/karton yang menjadi fitur.

### 2026-12-09, urutan waktu pencatatan aturan klaster
Bukti prosedur: aturan dan tafsirannya tercatat sebelum kode klaster ada dan sebelum hasilnya muncul.
| Waktu (+0700) | Kejadian | Bukti |
|---|---|---|
| 2026-12-08 14:27 | Pembekuan awal, commit `ed50c0f` (tag `keputusan-beku`) | `git log` |
| 2026-12-08 21:16 | Entri "klarifikasi tafsiran aturan klaster" pertama kali di-commit, `489f584` | `git log -S` |
| 2026-12-09 07:06 | `489f584` masuk `origin/main` | `git reflog show origin/main` |
| 2026-12-09 07:12 | Perbaikan entri koreksi konfigurasi di-commit, `4d1b517` | `git log` |
| 2026-12-09 07:17 | `4d1b517` masuk `origin/main` | `git reflog show origin/main` |
| 2026-12-09 07:19 | `analysis/cluster.py` dibuat | `CreationTime` file |
| 2026-12-09 07:30 | `data/gold/cluster_hasil.csv` pertama kali ditulis | `LastWriteTime` file |
- Catatan: pesan commit `4d1b517` menyebut "klarifikasi tafsiran aturan klaster", padahal perubahannya
  hanya perbaikan entri koreksi konfigurasi (6 baris ditambah, 4 dihapus). Pesan commit `489f584`
  ("checking ketimpangan") tidak menggambarkan isinya. Kedua pesan tidak diubah karena commit sudah
  di `origin/main`. Waktu commit adalah jam lokal, dan waktu `reflog` adalah catatan lokal; keduanya
  tidak setara dengan catatan server.

### 2026-12-09, hasil klaster (sesuai bagian 4, tanpa mengubah aturan)
- Data: 281 daerah (295 komposisi valid, dikurangi 4 yang tidak ada di Capaian 2024 dan 10 TPA
  nol/kosong; tidak ada yang dikeluarkan karena persen di luar 0-100). Tujuh fitur, tidak ada yang
  dibuang karena korelasi (|r| <= 0,85).
- Evaluasi per k:
  | k | Silhouette | ARI bootstrap median (p5) | Klaster terkecil | Selisih pusat min. | ARI vs Ward |
  |---|---|---|---|---|---|
  | 3 | 0,197 | 0,890 (0,368) | 27,4% | 1,22 | 0,536 |
  | 4 | 0,186 | 0,902 (0,506) | 15,3% | 1,17 | 0,544 |
  | 5 | 0,190 | 0,832 (0,530) | 14,6% | 1,37 | 0,511 |
  | 6 | 0,190 | 0,733 (0,427) | 8,5% | 1,40 | 0,411 |
- Pemilihan k sesuai aturan: semua k lulus ARI bootstrap (>= 0,70); silhouette tertinggi pada k = 3;
  k = 3 lolos ukuran (>= 5%) dan keterpisahan (>= 0,5). ARI antar seed minimum 0,977 (k = 3).
  ARI K-Means vs Ward 0,536 (ambang 0,50): lulus dengan selisih tipis.
- Semua silhouette <= 0,25, sehingga hasil disebut "pengelompokan deskriptif" dan tidak dipakai
  untuk rekomendasi. Status "stabil" berarti hasil dapat direproduksi, bukan struktur klaster berarti.
  Persentil ke-5 ARI bootstrap (k = 3) = 0,368: sebagian subsampel menghasilkan partisi yang cukup berbeda.
- Sensitivitas pada k = 3 (ARI terhadap klaster utama): RobustScaler 0,526; nol diganti 0,1 poin 0,631;
  nol diganti 1,0 poin 0,937; jumlah komposisi 99-101 (278 daerah) 1,000; tanpa outlier robust z > 3,5
  (267 daerah) 0,380. Aturan beku tidak menetapkan ambang untuk sensitivitas, jadi dilaporkan apa adanya:
  partisi cukup peka terhadap penskalaan dan outlier.
- Profil median (nomor klaster diurutkan menurut ukuran, 1 terbesar; klaster 3 = 77 daerah):
  | Fitur | Klaster 1 | Klaster 2 | Klaster 3 |
  |---|---|---|---|
  | Timbulan harian (ton/hari) | 110,4 | 182,7 | 364,5 |
  | Persen terkelola | 3,6 | 67,5 | 13,1 |
  | Recycling rate | 1,8 | 16,8 | 8,2 |
  | Porsi TPA sanitary | 0,0 | 1,0 | 0,0 |
  | Sisa makanan (%) | 31,1 | 44,1 | 44,5 |
  | Plastik (%) | 18,6 | 17,0 | 20,0 |
- Batasan: fitur persen terkelola dan recycling rate berasal dari rezim definisi 2023-2024, jadi
  perbedaan antarklaster sebagian bisa mencerminkan cara melaporkan. Hanya 281 dari 355 daerah Capaian
  2024 yang punya klaster. Klaster dibaca sebagai pola kemiripan, bukan sebab-akibat. Nama klaster
  belum diberikan (`nama_klaster` = "belum diberi nama").

### 2026-12-09, koreksi teknis kode klaster (bukan perubahan aturan)
- Eksekusi pertama `analysis/cluster.py` berhenti dengan `ValueError: underlying array is read-only`
  pada `np.fill_diagonal` di fungsi `drop_correlated` (pandas versi terpasang mengembalikan array
  baca-saja). Diperbaiki dengan `to_numpy(copy=True)`. Galat terjadi sebelum evaluasi klaster apa pun
  dijalankan; tidak ada parameter atau aturan yang diubah.

### 2026-12-09, penandaan dan nama klaster (setelah hasil dilihat; bukan perubahan aturan)
- Setelah hasil klaster dilihat, ditambahkan tiga kolom pada `cluster_hasil`: `kategori_silhouette`,
  `untuk_rekomendasi` (= silhouette > 0,25 dan status "stabil"; nilai: False) dan `keterangan`, untuk
  menerapkan aturan beku "tidak dipakai untuk rekomendasi". Peringatan pandas pada kolom nama diperbaiki.
  Evaluasi, profil, sensitivitas, dan keanggotaan klaster tidak berubah (dicek dengan `git diff` dan
  perbandingan klaster).
- Nama klaster ditulis setelah melihat `cluster_profil` dan `scripts/check_cluster.py` (`config/nama_klaster.csv`).
  Nama bersifat deskriptif dan tidak mengandung klaim sebab. Nomor klaster diurutkan menurut ukuran.
  | Klaster | Daerah | Nama | Ciri (median) |
  |---|---|---|---|
  | 1 | 106 (37,7%) | Timbulan lebih kecil, TPA open dumping, terkelola sangat rendah | 110,4 ton/hari; terkelola 3,6%; daur ulang 1,8%; 86,8% daerah tanpa TPA sanitary |
  | 2 | 98 (34,9%) | TPA sanitary control, terkelola dan daur ulang lebih tinggi | 182,7 ton/hari; terkelola 67,5%; daur ulang 16,8%; 87,8% daerah 100% TPA sanitary |
  | 3 | 77 (27,4%) | Timbulan terbesar, TPA open dumping, terkelola rendah | 364,5 ton/hari; terkelola 13,1%; daur ulang 8,2%; 80,5% daerah tanpa TPA sanitary |
- Diagnostik: silhouette rata-rata per titik 0,22 (klaster 1), 0,20 (klaster 2), 0,16 (klaster 3); titik
  bersilhouette negatif 0%, 2,0%, 2,6%. Daerah dengan `persen_kelola` = 0: 12, 0, dan 3.
- Batasan: klaster 2 dipisahkan terutama oleh jenis TPA, dan klaster 1 dan 3 oleh timbulan dan komposisi.
  Fitur persen terkelola dan daur ulang berasal dari rezim definisi 2023-2024. Hanya 281 dari 355
  daerah Capaian 2024 yang punya klaster. Nama dan klaster dibaca sebagai pola kemiripan, bukan sebab.

### 2026-12-09, hasil skenario (sesuai bagian 5, tanpa mengubah aturan)
- Daerah tercakup: 295 komposisi valid, 294 dengan sisa makanan terisi, 290 ada di Capaian dengan
  timbulan > 0 (290 dari 355 daerah Capaian 2024 = 81,7%; 34 provinsi, 1 sampai 33 daerah per provinsi,
  median 6). Timbulan tercakup 31,12 juta ton (78,6% dari 39,60 juta ton timbulan Capaian 2024); sisa
  makanan di daerah itu 13,27 juta ton (42,6% dari timbulan tercakup).
- Potensi pengurangan pada asumsi porsi dikompos (asumsi, bukan prediksi; "perkiraan pada asumsi
  tertentu, bukan target dan bukan ramalan"):
  | Porsi dikompos | Potensi (juta ton/tahun) | % timbulan tercakup |
  |---|---|---|
  | 10% | 1,33 | 4,26 |
  | 30% | 3,98 | 12,79 |
  | 50% | 6,64 | 21,32 |
- Tidak diekstrapolasi ke 65 daerah lain. Angka ini tidak boleh dijumlahkan dengan `jml_pengurangan_tahun`
  di Capaian, karena pengurangan yang sudah ada bisa mencakup sebagian pengomposan.

## 8. Persetujuan anggota
- [ ] A
- [ ] B
- [ ] C