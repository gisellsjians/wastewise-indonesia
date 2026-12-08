# Draf kamus data gold (otomatis, isi kolom Arti dan Satuan manual)

## agg_nasional_tahun (5 baris)

| kolom | tipe | % kosong | contoh | arti | satuan | status |
|---|---|---|---|---|---|---|
| tahun | int64 | 0.0 | 2020 |  |  | perlu dicek |
| n_daerah_melapor | int64 | 0.0 | 234 |  |  | perlu dicek |
| timbulan_juta_ton | float64 | 0.0 | 27.59 |  |  | perlu dicek |
| dalam_panel_tetap | int64 | 0.0 | 133 |  |  | perlu dicek |

## agg_panel_tren (5 baris)

| kolom | tipe | % kosong | contoh | arti | satuan | status |
|---|---|---|---|---|---|---|
| tahun | int64 | 0.0 | 2020 |  |  | perlu dicek |
| rezim_definisi | str | 0.0 | 2020-2022 |  |  | perlu dicek |
| n_daerah | int64 | 0.0 | 133 |  |  | perlu dicek |
| timbulan_juta_ton | float64 | 0.0 | 18.46 |  |  | perlu dicek |
| kelola_berbobot_pct | float64 | 0.0 | 64.45 |  |  | perlu dicek |
| kelola_median_pct | float64 | 0.0 | 65.99 |  |  | perlu dicek |

## dim_waktu (5 baris)

| kolom | tipe | % kosong | contoh | arti | satuan | status |
|---|---|---|---|---|---|---|
| tahun | int64 | 0.0 | 2020 |  |  | perlu dicek |
| rezim_definisi | str | 0.0 | 2020-2022 |  |  | perlu dicek |

## dim_wilayah (475 baris)

| kolom | tipe | % kosong | contoh | arti | satuan | status |
|---|---|---|---|---|---|---|
| id_kabkota | str | 0.0 | aceh__kabacehbarat |  |  | perlu dicek |
| provinsi | str | 0.0 | Aceh |  |  | perlu dicek |
| kabkota | str | 0.0 | Kab. Aceh Barat |  |  | perlu dicek |
| id_district | str | 19.4 | 11.05 |  |  | perlu dicek |

## fact_capaian (1545 baris)

| kolom | tipe | % kosong | contoh | arti | satuan | status |
|---|---|---|---|---|---|---|
| periode | int64 | 0.0 | 2 |  |  | perlu dicek |
| jml_timbulan_harian | float64 | 0.0 | 57.5986 |  |  | perlu dicek |
| jml_timbulan_tahun | float64 | 0.0 | 21023.4875 |  |  | perlu dicek |
| jml_pengurangan_tahun | float64 | 1.0 | 95.4548 |  |  | perlu dicek |
| persen_pengurangan | float64 | 1.0 | 0.454039 |  |  | perlu dicek |
| jml_penanganan_tahun | float64 | 0.7 | 9274.6503 |  |  | perlu dicek |
| persen_penanganan | float64 | 0.7 | 44.11566 |  |  | perlu dicek |
| jml_kelola | float64 | 0.0 | 9370.1051 |  |  | perlu dicek |
| persen_kelola | float64 | 0.0 | 44.569699 |  |  | perlu dicek |
| jml_daur_ulang | float64 | 5.8 | 91.25 |  |  | perlu dicek |
| jml_bahan_baku | float64 | 24.9 | 145.635 |  |  | perlu dicek |
| persen_recycling_rate | float64 | 0.0 | 0.434038 |  |  | perlu dicek |
| jml_sampah_tpa_sanitary_control | float64 | 51.6 | 0.0 |  |  | perlu dicek |
| jml_sampah_tpa_open_dumping | float64 | 51.6 | 12775.0 |  |  | perlu dicek |
| id_kabkota | str | 0.0 | aceh__kabacehtimur |  |  | perlu dicek |
| tahun | int64 | 0.0 | 2020 |  |  | perlu dicek |
| rezim_definisi | str | 0.0 | 2020-2022 |  |  | perlu dicek |
| tpa_nol | bool | 0.0 | False |  |  | perlu dicek |
| persen_di_luar_rentang | bool | 0.0 | False |  |  | perlu dicek |

## fact_komposisi (1190 baris)

| kolom | tipe | % kosong | contoh | arti | satuan | status |
|---|---|---|---|---|---|---|
| periode | int64 | 0.0 | 2 |  |  | perlu dicek |
| Sisa Makanan | float64 | 0.5 | 37.0 |  |  | perlu dicek |
| Kayu Ranting | float64 | 4.3 | 14.0 |  |  | perlu dicek |
| Kertas/Karton | float64 | 0.1 | 5.0 |  |  | perlu dicek |
| Plastik | float64 | 0.0 | 26.0 |  |  | perlu dicek |
| Logam | float64 | 2.5 | 5.0 |  |  | perlu dicek |
| Kain | float64 | 5.1 | 3.0 |  |  | perlu dicek |
| Karet/Kulit | float64 | 10.0 | 2.0 |  |  | perlu dicek |
| Kaca | float64 | 5.6 | 4.0 |  |  | perlu dicek |
| Lainnya | float64 | 5.8 | 4.0 |  |  | perlu dicek |
| id_kabkota | str | 0.0 | aceh__kabacehtimur |  |  | perlu dicek |
| tahun | int64 | 0.0 | 2020 |  |  | perlu dicek |
| rezim_definisi | str | 0.0 | 2020-2022 |  |  | perlu dicek |
| jumlah_baris | float64 | 0.0 | 100.0 |  |  | perlu dicek |
| jumlah_valid | bool | 0.0 | True |  |  | perlu dicek |

## fact_rth (1223 baris)

| kolom | tipe | % kosong | contoh | arti | satuan | status |
|---|---|---|---|---|---|---|
| luas_wa_kab_kota | float64 | 0.4 | 6041.0 |  |  | perlu dicek |
| luas_wa_ibukota_kab | float64 | 22.4 | 77.6 |  |  | perlu dicek |
| luas_rth | float64 | 0.9 | 0.0757 |  |  | perlu dicek |
| persen_luas_rth | float64 | 1.0 | 0.0 |  |  | perlu dicek |
| id_kabkota | str | 0.0 | aceh__kabacehtimur |  |  | perlu dicek |
| tahun | int64 | 0.0 | 2020 |  |  | perlu dicek |
| rezim_definisi | str | 0.0 | 2020-2022 |  |  | perlu dicek |
| persen_di_luar_rentang | bool | 0.0 | False |  |  | perlu dicek |
| rth_valid | bool | 0.0 | True |  |  | perlu dicek |
