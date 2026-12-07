# Profil Data (raw)

_Dibuat otomatis oleh etl/profile.py. Ambang bersifat eksploratif; angka baru dikutip ke slide setelah dicek._

## Baris per tabel x tahun
```
tahun_file  2020  2021  2022  2023  2024
capaian      234   232   331   393   355
komposisi    234   232   330   395   360
rth          202   246   280   275   220
sumber       234   232   330   395   360
timbulan     234   232   331   393   355
```

## Wilayah unik per tabel x tahun (kunci normalisasi ringan)
```
tahun_file  2020  2021  2022  2023  2024
capaian      234   232   331   393   355
komposisi    234   232   330   395   360
rth          202   246   280   275   220
sumber       234   232   330   395   360
timbulan     234   232   331   393   355
```

## Wilayah yang ada di SEMUA tahun, per tabel (belum dinormalisasi penuh)
```
capaian      131
komposisi    135
rth           89
sumber       135
timbulan     131
```

## [capaian] % kosong per kolom x tahun
```
tahun_file                       2020  2021  2022  2023  2024
jml_timbulan_harian               0.0   0.0   0.0   0.0   0.0
jml_timbulan_tahun                0.0   0.0   0.0   0.0   0.0
jml_pengurangan_tahun             3.0   1.3   1.5   0.0   0.0
persen_pengurangan                3.0   1.3   1.5   0.0   0.0
jml_penanganan_tahun              2.6   1.3   0.6   0.0   0.0
persen_penanganan                 2.6   1.3   0.6   0.0   0.0
jml_kelola                        0.0   0.0   0.0   0.0   0.0
persen_kelola                     0.0   0.0   0.0   0.0   0.0
jml_daur_ulang                   13.2  12.9   8.8   0.0   0.0
jml_bahan_baku                   49.1  44.8  49.8   0.0   0.0
persen_recycling_rate             0.0   0.0   0.0   0.0   0.0
jml_sampah_tpa_sanitary_control   0.0   0.0   0.0   0.0   0.0
jml_sampah_tpa_open_dumping       0.0   0.0   0.0   0.0   0.0
```

## [capaian] % baris yang SEMUA kolom nilainya kosong
```
tahun_file
2020    0.0
2021    0.0
2022    0.0
2023    0.0
2024    0.0
```

## [komposisi] % kosong per kolom x tahun
```
tahun_file     2020  2021  2022  2023  2024
Sisa Makanan   25.6  22.8  20.3  25.3  17.2
Kayu Ranting   28.6  25.4  23.9  28.9  20.3
Kertas/Karton  24.8  22.0  19.7  24.6  16.9
Plastik        24.8  22.0  19.4  24.6  16.9
Logam          27.8  24.1  22.1  26.1  18.9
Kain           29.9  25.4  25.8  28.6  21.9
Karet/Kulit    35.5  30.6  28.8  31.4  25.8
Kaca           29.9  26.3  25.5  28.1  21.4
Lainnya        29.9  26.7  26.1  28.9  22.5
```

## [komposisi] % baris yang SEMUA kolom nilainya kosong
```
tahun_file
2020    24.8
2021    21.1
2022    19.1
2023    24.6
2024    16.9
```

## [rth] % kosong per kolom x tahun
```
tahun_file           2020  2021  2022  2023  2024
luas_wa_kab_kota      0.0   0.0   0.0   0.4   0.0
luas_wa_ibukota_kab  24.3  22.8  23.2  21.1  20.9
luas_rth              1.0   0.8   1.1   1.5   0.0
persen_luas_rth       1.0   0.8   1.1   1.8   0.0
```

## [rth] % baris yang SEMUA kolom nilainya kosong
```
tahun_file
2020    0.0
2021    0.0
2022    0.0
2023    0.0
2024    0.0
```

## [sumber] % kosong per kolom x tahun
```
tahun_file        2020  2021  2022  2023  2024
rumah_tangga      36.8  35.3  29.1  34.7  28.9
perkantoran       38.9  37.5  31.5  35.9  30.3
perniagaan        41.5  40.5  36.4  39.0  33.6
pasar             36.3  34.5  30.3  34.9  28.9
fasilitas_publik  39.3  39.7  34.2  37.7  30.6
lainnya           47.0  48.3  40.6  44.3  42.8
kawasan           47.4  47.0  43.6  46.6  42.5
```

## [sumber] % baris yang SEMUA kolom nilainya kosong
```
tahun_file
2020    35.9
2021    33.6
2022    28.5
2023    33.9
2024    28.1
```

## [timbulan] % kosong per kolom x tahun
```
tahun_file           2020  2021  2022  2023  2024
jml_timbulan_harian   0.0   0.0   0.0   0.0   0.0
jml_timbulan_tahun    0.0   0.0   0.0   0.0   0.0
```

## [timbulan] % baris yang SEMUA kolom nilainya kosong
```
tahun_file
2020    0.0
2021    0.0
2022    0.0
2023    0.0
2024    0.0
```

## Kolom dengan nilai >= 99.999 atau negatif
```
       tabel                            kolom       min           max  n_>=99999  n_negatif
1    capaian               jml_timbulan_tahun  4143.334  1.026931e+06        536          0
2    capaian            jml_pengurangan_tahun     0.000  2.218023e+05         21          0
4    capaian             jml_penanganan_tahun     0.000  8.152742e+05        172          0
6    capaian                       jml_kelola     0.000  8.441327e+05        216          0
8    capaian                   jml_daur_ulang     0.000  2.021965e+05          9          0
9    capaian                   jml_bahan_baku     0.000  2.330846e+05         24          0
11   capaian  jml_sampah_tpa_sanitary_control     0.000  6.150250e+05         32          0
12   capaian      jml_sampah_tpa_open_dumping     0.000  5.518800e+05         49          0
22       rth                 luas_wa_kab_kota     1.810  6.737960e+07         34          0
23       rth              luas_wa_ibukota_kab     0.000  9.909100e+05          4          0
24       rth                         luas_rth     0.000  4.233417e+06          2          0
25       rth                  persen_luas_rth     0.000  2.408498e+06          2          0
26    sumber                     rumah_tangga     0.000  9.999999e+04          3          0
31    sumber                          lainnya     0.000  9.999999e+04          1          0
32    sumber                          kawasan     0.000  9.999999e+04          1          0
34  timbulan               jml_timbulan_tahun  4143.334  1.026931e+06        536          0
```

## Nilai ekstrem paling sering muncul (kandidat sentinel)
```
99999.9900     9
193583.4440    8
169511.2925    6
245922.3270    4
414581.9650    4
176454.7240    4
263666.3640    4
411211.0075    4
186444.7375    4
366937.6025    4
```

## Kolom persen/komposisi di luar rentang 0-100
```
        tabel                  kolom  n_terisi  n_>100  n_<0
0     capaian     persen_pengurangan      1530       3     0
1     capaian      persen_penanganan      1534       1     0
2     capaian          persen_kelola      1545       4     0
3     capaian  persen_recycling_rate      1545       4     0
4   komposisi           Sisa Makanan      1209       0     0
5   komposisi           Kayu Ranting      1159       0     0
6   komposisi          Kertas/Karton      1219       0     0
7   komposisi                Plastik      1220       0     0
8   komposisi                  Logam      1186       0     0
9   komposisi                   Kain      1145       0     0
10  komposisi            Karet/Kulit      1085       0     0
11  komposisi                   Kaca      1148       0     0
12  komposisi                Lainnya      1138       0     0
13        rth        persen_luas_rth      1211       8     0
```

## % nilai 0 di antara sel terisi, kolom yang 100% nol di tahun tertentu (kandidat nol struktural)
```
tahun_file                                2020   2021   2022  2023  2024
capaian.jml_sampah_tpa_sanitary_control  100.0  100.0  100.0  64.9  58.0
capaian.jml_sampah_tpa_open_dumping      100.0  100.0  100.0  31.3  39.4
```

## [komposisi] sebaran jumlah per baris (baris terisi)
```
count    1223.00
mean       99.00
std        13.90
min         0.00
1%         26.38
5%         99.99
50%       100.00
95%       100.00
99%       100.00
max       440.00
```

## [komposisi] jumlah baris per rentang jumlah x tahun (rentang eksploratif)
```
col_0       <=95  95-105  >105
tahun_file                    
2020           4     171     1
2021           5     177     1
2022           8     259     0
2023           9     288     1
2024           4     295     0
```

## [sumber] sebaran jumlah per baris (baris terisi)
```
count      1060.00
mean       2626.72
std       19053.76
min           0.00
1%            0.75
5%           11.99
50%         100.00
95%        1346.81
99%       93003.04
max      334802.18
```

## [sumber] jumlah baris per rentang jumlah x tahun (rentang eksploratif)
```
col_0       <=95  95-105  >105
tahun_file                    
2020          66      12    72
2021          57      22    75
2022          95      37   104
2023          99      45   117
2024         104      41   114
```

## Konsistensi nama provinsi per tabel
```
       tabel  provinsi_unik  ada_di_semua_tahun                                                           tidak_di_semua_tahun                                   varian_yogya
0    capaian             39                  35  [D.I. Yogyakarta, Daerah Istimewa Yogyakarta, Papua Pegunungan, Papua Tengah]  [D.I. Yogyakarta, Daerah Istimewa Yogyakarta]
1  komposisi             38                  36                                               [Papua Pegunungan, Papua Tengah]                   [Daerah Istimewa Yogyakarta]
2        rth             36                  31    [Maluku Utara, Papua Barat, Papua Barat Daya, Papua Tengah, Sulawesi Barat]                   [Daerah Istimewa Yogyakarta]
3     sumber             38                  36                                               [Papua Pegunungan, Papua Tengah]                   [Daerah Istimewa Yogyakarta]
4   timbulan             39                  35  [D.I. Yogyakarta, Daerah Istimewa Yogyakarta, Papua Pegunungan, Papua Tengah]  [D.I. Yogyakarta, Daerah Istimewa Yogyakarta]
```

## Nama yang sama setelah buang spasi/tanda baca/huruf besar tapi tulisan mentahnya beda
```
{'capaian.nama_kabkota': [['Kota Pematang Siantar', 'Kota Pematangsiantar']], 'timbulan.nama_kabkota': [['Kota Pematang Siantar', 'Kota Pematangsiantar']]}
```

## [capaian] nilai kolom periode x tahun
```
periode       2
tahun_file     
2020        234
2021        232
2022        331
2023        393
2024        355
```

## [capaian] baris dengan kolom 'tahun' != tahun folder
```
0
```

## [komposisi] nilai kolom periode x tahun
```
periode       2
tahun_file     
2020        234
2021        232
2022        330
2023        395
2024        360
```

## [komposisi] baris dengan kolom 'tahun' != tahun folder
```
0
```

## [rth] baris dengan kolom 'tahun' != tahun folder
```
0
```

## [sumber] nilai kolom periode x tahun
```
periode       2
tahun_file     
2020        234
2021        232
2022        330
2023        395
2024        360
```

## [sumber] baris dengan kolom 'tahun' != tahun folder
```
0
```

## [timbulan] nilai kolom periode x tahun
```
periode       2
tahun_file     
2020        234
2021        232
2022        331
2023        393
2024        355
```

## [timbulan] baris dengan kolom 'tahun' != tahun folder
```
0
```

## Baris duplikat kunci (tahun, wilayah) per tabel
```
capaian      0
komposisi    0
rth          0
sumber       0
timbulan     0
```

## Capaian: |tahun - harian*365| (ton)
```
count    1545.000000
mean        0.002328
std         0.004892
min         0.000000
50%         0.000000
95%         0.014600
99%         0.018200
max         0.018200
```

## Capaian: jumlah baris dengan selisih relatif > 1% (eksploratif)
```
0
```

## Capaian vs Timbulan: kunci ada di kedua tabel / hanya satu
```
_merge
both          1545
left_only        0
right_only       0
```

## Capaian vs Timbulan: proporsi jml_timbulan_harian yang sama
```
1.0
```

## Capaian vs Timbulan: proporsi jml_timbulan_tahun yang sama
```
1.0
```
