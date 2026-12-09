# Kamus Data

Kamus ini menjelaskan setiap tabel di `data/processed/`, hasil notebook `01_data_wrangling`, `02_eda`, dan `03_modeling_evaluation`. Seluruh data adalah data dummy untuk toko pertanian multikanal, periode **1 Nov 2023 sampai 31 Okt 2026**.

## Aturan umum

| Hal | Aturan |
|---|---|
| Format berkas | CSV, pemisah koma, encoding UTF-8 |
| Tanggal | `YYYY-MM-DD`. Kolom bulan ditulis `YYYY-MM` atau tanggal 1 bulan itu (`YYYY-MM-01`) |
| Uang | Rupiah, tanpa pemisah ribuan |
| Satuan stok | `unit` untuk SKU biasa, `kg` untuk 4 SKU induk karung 50 kg (`satuan_stok` di `products`) |
| Kunci SKU | Kolom `sku` di semua tabel merujuk ke `products.sku` |
| Kanal | `Offline`, `Shopee`, `Tokopedia`, `TikTok Shop` |
| Nilai kosong | Kosong berarti tidak berlaku atau tidak diketahui, bukan 0 |
| Kolom penelusuran | `berkas` dan `baris_excel` menunjuk asal baris di data mentah. Kolom ini untuk pengecekan, bukan untuk analisis atau fitur model |

## Daftar tabel

| Kelompok | Tabel | Isi singkat | Baris |
|---|---|---|---|
| Master | `products` | Daftar SKU, relasi induk-kemasan, satuan, harga dasar | 190 |
| | `channels` | Daftar kanal penjualan | 4 |
| | `suppliers` | Daftar supplier dan lead time | 7 |
| | `bundle_components` | Isi setiap SKU paket | 13 |
| Penjualan | `transactions` | Satu baris per nota atau pesanan | 35.436 |
| | `transaction_items` | Satu baris per produk dalam nota atau pesanan | 59.946 |
| | `online_item_financials` | Rincian biaya dan laba per baris penjualan online | 5.053 |
| Stok | `stock_movements` | Semua pergerakan stok sistem | 66.541 |
| | `stock_opname` | Hasil hitung stok fisik | 1.062 |
| Harga dan marketplace | `product_price_history` | Harga jual dan harga beli per SKU per bulan | 8.349 |
| | `marketplace_metrics` | Impresi, klik, pesanan, dan rating listing marketplace | 4.130 |
| Hasil EDA dan model | `reorder_settings` | Aturan stok per SKU (EDA Q4–Q5) | 190 |
| | `forecasts` | Prediksi penjualan Nov 2026 | 186 |
| | `model_runs` | Hasil evaluasi setiap model (Q9) | 4 |
| | `rencana_pesanan` | Jumlah pesanan per SKU per 31 Okt 2026 (Q8) | 18 |
| Status dan kualitas data | `data_status` | Batas data lengkap per kanal | 6 |
| | `product_mapping` | Cara setiap teks produk di data mentah dipetakan ke SKU | 2.274 |
| | `penjualan_ambigu` | Penjualan offline yang nama produknya tidak bisa dipastikan | 331 |
| | `laporan_ditolak` | Baris data mentah yang ditolak beserta alasannya | 441 |
| | `duplikat_per_berkas` | Jumlah baris duplikat yang dibuang per berkas | 63 |
| | `change_log` | Catatan setiap perubahan saat cleaning (tidak di-commit) | 105.276 |

Relasi utama:

```
products (sku) ──< transaction_items >── transactions (transaction_id)
products (sku) ──< stock_movements, stock_opname, product_price_history, reorder_settings, forecasts
products (sku) ──< bundle_components (sku_paket, sku_komponen)
products (supplier_utama) >── suppliers (supplier_code)
transaction_items (item_id) ── online_item_financials (item_id), khusus kanal online
model_runs (run_id) ──< forecasts (run_id)
```

---

## Master

### `products`
Satu baris per SKU: 186 SKU dijual dan 4 SKU induk karung 50 kg yang hanya dipakai untuk pemecahan.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `sku` | teks | Kode SKU, kunci utama | `AGT` |
| `product_id` | angka | Nomor urut produk | `1` |
| `nama` | teks | Nama produk | `Pupuk Amazing Grow Pertumbuhan` |
| `kategori` | teks | Fungisida, Herbisida, Insektisida, Nutrisi dan ZPT, Perlengkapan, atau Pupuk | `Nutrisi dan ZPT` |
| `is_sellable` | boolean | `True` jika dijual; `False` untuk 4 SKU induk karung | `True` |
| `is_bundle` | boolean | `True` jika SKU berupa paket yang dirakit dari SKU lain | `False` |
| `satuan_stok` | teks | Satuan pencatatan stok: `unit` atau `kg` (SKU induk) | `unit` |
| `kelompok_induk` | angka | ID kelompok produk sejenis (berbagai ukuran satu produk). Kosong untuk paket | `1` |
| `nama_induk` | teks | Nama kelompok produk | `Pupuk Amazing Grow Pertumbuhan` |
| `sku_induk` | teks | SKU asal kemasan ini dipecah (karung 50 kg atau kemasan pabrik 1 kg). Kosong jika tidak dipecah dari SKU lain | `UREA50KG` |
| `faktor_ke_induk` | angka | Banyaknya isi induk yang terpakai untuk satu kemasan: kg untuk induk karung, unit untuk induk 1 kg | `0.5` |
| `is_induk_pemecahan` | boolean | `True` jika SKU ini dipecah menjadi kemasan lain | `False` |
| `base_unit` | teks | Satuan isi: `pcs` atau `kg`. Kosong untuk paket | `kg` |
| `faktor` | angka | Isi satu unit jual dalam `base_unit` (misalnya 0,5 kg per kemasan, 50 kg per karung) | `0.5` |
| `isi_per_pembelian` | angka | Kelipatan pembelian ke supplier: 10 pcs, 50 kg (1 karung), atau 100 pcs | `10` |
| `satuan_beli` | teks | Keterangan satuan pembelian | `pcs (min. beli 10)` |
| `harga_kulakan` | angka (Rp) | Harga beli dari supplier per unit | `8500` |
| `hpp` | angka (Rp) | Harga pokok penjualan per unit | `9000` |
| `harga_jual_online` | angka (Rp) | Harga jual dasar di marketplace | `24938` |
| `harga_jual_offline` | angka (Rp) | Harga jual dasar di toko. Kosong untuk SKU yang tidak dijual offline | `20000` |
| `sumber_harga` | teks | `PRIMER` jika harga dari UMKM, `DUMMY` jika dibuat tim | `PRIMER` |
| `supplier_utama` | teks | Kode supplier, merujuk ke `suppliers`. Kosong untuk SKU yang tidak dipesan langsung (paket, kemasan pecahan, dan beberapa SKU lain) | `SUP-03` |

### `channels`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `channel_id` | angka | Nomor kanal | `1` |
| `kanal` | teks | Nama kanal | `Offline` |
| `kode` | teks | Kode singkat yang dipakai di ID transaksi | `OFF` |
| `jenis` | teks | `toko fisik` atau `marketplace` | `toko fisik` |
| `dasar_pendapatan` | teks | Dasar perhitungan pendapatan: `subtotal nota` (offline) atau `netto` (online) | `subtotal nota` |
| `frekuensi_data` | teks | `harian (nota)` atau `laporan bulanan` | `harian (nota)` |

### `suppliers`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `supplier_code` | teks | Kode supplier, kunci utama | `SUP-01` |
| `nama_supplier` | teks | Nama supplier (dummy) | `Supplier 01 (dummy)` |
| `kelompok_produk` | teks | Jenis produk yang dipasok | `Pupuk curah dan karung` |
| `lead_time_hari` | angka | Lama barang datang sejak dipesan, dalam hari | `3` |

### `bundle_components`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `sku_paket` | teks | SKU paket | `PAKETTUMBUH250` |
| `sku_komponen` | teks | SKU isi paket | `ULTRDP` |
| `qty_komponen_per_paket` | angka | Jumlah komponen per satu paket, dalam satuan stok komponen. 0,25 berarti seperempat unit komponen (250 gram dari kemasan 1 kg) | `0.25` |

---

## Penjualan

### `transactions`
Satu baris per nota offline atau pesanan online.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `transaction_id` | teks | ID nota atau pesanan, kunci utama. Diawali kode kanal | `OFF-2311-0001` |
| `kanal` | teks | Kanal penjualan | `Offline` |
| `tanggal` | tanggal | Tanggal nota (offline) atau tanggal pesanan dibuat pembeli (online) | `2023-11-01` |
| `jumlah_item` | angka | Banyaknya baris produk dalam transaksi | `1` |
| `total_qty` | angka | Total unit terjual | `1` |
| `total_revenue` | angka (Rp) | Total pendapatan transaksi | `19000` |
| `order_no_generated` | boolean | `True` jika nota offline tidak punya nomor sehingga ID dibuat sistem (`OFF-TANPA-NOTA-...`) | `False` |

### `transaction_items`
Satu baris per produk dalam transaksi. Sumber utama analisis penjualan dan target model.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `item_id` | teks | ID baris, kunci utama | `OFF-2023-11-2` |
| `transaction_id` | teks | Merujuk ke `transactions` | `OFF-2311-0001` |
| `kanal` | teks | Kanal penjualan | `Offline` |
| `tanggal` | tanggal | Tanggal penjualan. Untuk online dipakai tanggal pesanan, bukan tanggal laporan | `2023-11-01` |
| `sku` | teks | SKU yang terjual | `AGT` |
| `qty` | angka | Unit terjual (selalu positif) | `1` |
| `harga_satuan` | angka (Rp) | Harga per unit | `19000` |
| `diskon_rp` | angka (Rp) | Potongan harga untuk baris ini | `0` |
| `revenue` | angka (Rp) | Pendapatan baris: subtotal nota untuk offline, netto untuk online | `19000` |
| `berkas`, `baris_excel` | teks, angka | Asal baris di data mentah | `rekap_penjualan_offline_2023-11.xlsx`, `2` |

### `online_item_financials`
Rincian biaya per baris penjualan online. Satu baris per `item_id` online di `transaction_items`.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `item_id`, `transaction_id` | teks | Merujuk ke `transaction_items` dan `transactions` | `SHP-2025-02-2` |
| `kanal` | teks | Shopee, Tokopedia, atau TikTok Shop | `Shopee` |
| `bulan_laporan` | teks | Bulan laporan marketplace tempat baris ini tercatat | `2025-02` |
| `order_date` | tanggal | Tanggal pesanan dibuat pembeli | `2025-02-01` |
| `sku`, `qty` | teks, angka | SKU dan unit terjual | `DANGKE100`, `1` |
| `bruto` | angka (Rp) | Harga × qty sebelum diskon | `38798` |
| `rp_diskon` | angka (Rp) | Diskon yang ditanggung toko | `3103.84` |
| `rp_diskon_platform` | angka (Rp) | Diskon yang ditanggung platform | `0` |
| `netto` | angka (Rp) | Bruto − diskon toko; menjadi `revenue` online | `35694.16` |
| `ongkir`, `promo_ongkir` | angka (Rp) | Ongkos kirim dan promo ongkir | `0` |
| `biaya_program_ongkir` | angka (Rp) | Biaya program ongkir yang dipotong platform | `980` |
| `sisa_ongkir_pembeli` | angka (Rp) | Sisa ongkir yang dibayar pembeli | `0` |
| `komisi_platform` | angka (Rp) | Komisi yang dipotong platform | `2856` |
| `komisi_dihitung_balik` | boolean | `True` jika komisi kosong di data mentah dan dihitung balik dari laba kotor | `False` |
| `komisi_affiliator` | angka (Rp) | Komisi affiliator atau cashback | `0` |
| `laba_kotor` | angka (Rp) | Netto − biaya program ongkir − komisi platform − komisi affiliator | `31858.16` |
| `hpp_total` | angka (Rp) | Harga kulakan × qty | `23000` |
| `biaya_packing` | angka (Rp) | Biaya kemasan pengiriman | `1000` |
| `laba_bersih` | angka (Rp) | Laba kotor − HPP total − biaya packing | `7858.16` |

---

## Stok

### `stock_movements`
Semua pergerakan stok sistem. Stok sebuah SKU pada suatu tanggal = jumlah `qty` sampai tanggal itu.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `movement_id` | angka | Nomor pergerakan, kunci utama | `1` |
| `tanggal` | tanggal | Tanggal stok berubah. Untuk penjualan online: hari terakhir bulan laporan | `2023-11-01` |
| `sku` | teks | SKU | `ABACEL` |
| `jenis` | teks | Jenis pergerakan (lihat tabel di bawah) | `RESTOCK_IN` |
| `qty` | angka | Perubahan stok dalam `satuan_stok`: positif menambah, negatif mengurangi | `20` |
| `ref` | teks | Rujukan: ID transaksi, kode supplier, tanggal opname, atau SKU pasangan pemecahan/rakit | `SUP-01` |
| `sumber` | teks | Berkas asal (dan sheet) | `stok_masuk_keluar.xlsx[2025]` |
| `order_date` | tanggal | Tanggal pesanan, khusus `SALE_ONLINE` | `2025-02-21` |

| `jenis` | Arti | Tanda qty |
|---|---|---|
| `OPENING` | Stok awal dari opname 1 Nov 2023 | + |
| `RESTOCK_IN` | Barang masuk dari supplier | + |
| `RETURN_IN` | Retur dari pembeli | + |
| `DAMAGED_OUT` | Barang rusak atau kedaluwarsa | − |
| `SALE_OFFLINE`, `SALE_ONLINE` | Penjualan | − |
| `SPLIT_OUT`, `SPLIT_IN` | Pemecahan: induk berkurang, kemasan bertambah | −, + |
| `ASSEMBLE_OUT`, `ASSEMBLE_IN` | Rakit paket: komponen berkurang, paket bertambah | −, + |
| `ADJUSTMENT` | Koreksi dari selisih stok opname | + atau − |

### `stock_opname`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `tanggal` | tanggal | Tanggal opname | `2023-11-01` |
| `sku` | teks | SKU | `ABACEL` |
| `stok_fisik` | angka | Hasil hitung fisik dalam `satuan_stok` | `20` |
| `stok_sistem` | angka | Stok menurut `stock_movements` sebelum opname. Kosong pada opname pertama | `12` |
| `selisih` | angka | Stok fisik − stok sistem | `-3` |
| `satuan_stok` | teks | `unit` atau `kg` | `unit` |
| `catatan` | teks | Catatan dari lembar opname | `ada yang rusak` |
| `aturan_sku` | teks | Cara SKU dikenali dari teks di lembar opname | `kode` |
| `berkas`, `baris_excel` | teks, angka | Asal baris | `stok_opname_2023-11-01.xlsx`, `44` |

---

## Harga dan Marketplace

### `product_price_history`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `jenis_harga` | teks | `jual_offline`, `jual_online` (dari transaksi), atau `beli` (dari restok) | `jual_offline` |
| `sku` | teks | SKU | `ABACEL` |
| `bulan` | tanggal | Tanggal 1 bulan itu | `2023-11-01` |
| `harga` | angka (Rp) | Median harga per unit pada bulan itu. Harga beli dihitung per satuan stok | `33000` |
| `jumlah_transaksi` | angka | Banyaknya transaksi yang mendasari harga itu | `9` |

### `marketplace_metrics`
Hanya untuk 70 SKU, mulai Feb 2025.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `periode` | teks | Bulan metrik | `2025-02` |
| `periode_mulai`, `periode_akhir` | tanggal | Awal dan akhir periode | `2025-02-01`, `2025-02-28` |
| `kanal` | teks | Shopee, Tokopedia, atau TikTok Shop | `Shopee` |
| `sku` | teks | SKU listing | `ABACEL` |
| `impresi` | angka | Berapa kali listing tampil | `1031` |
| `klik` | angka | Berapa kali listing diklik | `14` |
| `pesanan` | angka | Jumlah pesanan menurut dashboard platform | `0` |
| `rating` | angka | Rating listing (1–5). Kosong jika belum ada ulasan | `4.6` |
| `jumlah_ulasan` | angka | Jumlah ulasan | `0` |
| `harga_tayang` | angka (Rp) | Harga yang ditampilkan di listing | `42333` |
| `aturan_sku` | teks | Cara SKU dikenali: `kode`, `nama`, atau `nama + harga` | `kode` |
| `sku_inferred` | boolean | `True` jika SKU ditentukan dari kecocokan harga | `False` |
| `berkas`, `baris_excel` | teks, angka | Asal baris | `metrik_marketplace_OPSIONAL.xlsx[Shopee]`, `35` |

---

## Hasil EDA dan Model

### `reorder_settings`
Hasil `02_eda` (Q4–Q5). Satu baris per SKU, dihitung dari 90 hari terakhir.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `sku`, `nama`, `kategori` | teks | Identitas SKU | `AGT` |
| `jenis_stok` | teks | `beli` (dipesan ke supplier), `induk` (karung 50 kg), `kemasan pecahan`, `paket`, atau `bukan stok` | `beli` |
| `satuan_stok` | teks | `unit` atau `kg` | `unit` |
| `sku_induk`, `faktor_ke_induk` | teks, angka | Sama dengan di `products` | `UREA50KG`, `0.5` |
| `rata_harian_90h` | angka | Rata-rata penjualan (atau pemakaian, untuk induk) per hari dalam 90 hari terakhir | `0.922` |
| `supplier_utama` | teks | Kode supplier | `SUP-03` |
| `lead_time_hari` | angka | Lead time yang dipakai. Kosong untuk SKU yang tidak dipesan | `4` |
| `lead_time_asumsi` | boolean | `True` jika lead time memakai aturan pengganti 7 hari | `False` |
| `stok_pengaman` | angka | 2 unit untuk SKU per unit, 50 kg untuk induk karung | `2` |
| `titik_pesan_ulang` | angka | Rata-rata harian × lead time + stok pengaman. Pesan ulang jika stok di bawah angka ini | `5.7` |
| `batas_memecah` | angka | Pecah induk jika stok kemasan ≤ angka ini. Hanya untuk kemasan pecahan | `2` |
| `batas_merakit` | angka | Rakit paket jika stok paket ≤ angka ini. Hanya untuk paket | `2` |
| `catatan` | teks | Mis. `tidak laku 90 hari` atau `bukan barang stok` | `tidak laku 90 hari` |
| `periode_dasar` | teks | Periode 90 hari yang dipakai | `2026-08-03 s.d. 2026-10-31` |

### `forecasts`
Hasil `03_modeling_evaluation` (Q7). Prediksi satu bulan ke depan dari model aktif di `model_runs`.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `run_id` | teks | Merujuk ke `model_runs` | `XGB-202610` |
| `sku` | teks | SKU (186 SKU dijual) | `ABACEL` |
| `kanal` | teks | Selalu kosong: prediksi untuk total semua kanal | |
| `periode` | tanggal | Tanggal 1 bulan yang diprediksi | `2026-11-01` |
| `granularitas` | teks | Selalu `bulanan` | `bulanan` |
| `qty_prediksi` | angka | Perkiraan unit terjual pada bulan itu | `30.48` |
| `qty_bawah`, `qty_atas` | angka | Rentang perkiraan dari sebaran kesalahan di data uji (sekitar 80% penjualan aktual masuk rentang) | `21.58`, `46.76` |

Satu baris per SKU dijual. SKU ANTILA500, ISADORA400, dan PAKETAG belum pernah terjual, jadi diberi 0 dengan rentang 0 dan perlu dibaca sebagai "data tidak cukup".

### `model_runs`
Hasil `03_modeling_evaluation` (Q9). Satu baris per model yang dinilai: baseline rata-rata 3 bulan, Random Forest, XGBoost, CatBoost, dan N-HiTS jika berkas prediksinya tersedia.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `run_id` | teks | ID model, kunci utama | `XGB-202610` |
| `nama_model` | teks | Nama model | `XGBoost` |
| `train_mulai`, `train_selesai` | tanggal | Rentang data latih model yang dipakai untuk prediksi | `2023-11-01`, `2026-10-31` |
| `test_mulai`, `test_selesai` | tanggal | Rentang data uji; setiap bulan diprediksi dari data sampai bulan sebelumnya | `2026-08-01`, `2026-10-31` |
| `wape` | angka | Weighted Absolute Percentage Error di data uji (metrik utama, makin kecil makin baik) | `0.2591` |
| `mae` | angka | Rata-rata selisih mutlak dalam unit | `5.1787` |
| `rmse` | angka | Akar rata-rata kuadrat selisih dalam unit | `10.4074` |
| `aktif` | boolean | `True` untuk model yang dipakai di `forecasts` | `True` |

### `rencana_pesanan`
Hasil `03_modeling_evaluation` (Q8). Satu baris per SKU yang perlu dipesan ulang per 31 Okt 2026.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `sku`, `nama` | teks | Identitas SKU | `FRTPHS50KG` |
| `supplier_utama` | teks | Supplier tujuan pesanan | `SUP-01` |
| `lead_time_hari`, `lead_time_asumsi` | angka, boolean | Sama dengan di `reorder_settings` | `3`, `False` |
| `permintaan_harian` | angka | Prediksi Nov 2026 ÷ 30, termasuk pemakaian untuk paket dan pemecahan | `1.24` |
| `kebutuhan` | angka | Permintaan harian × (lead time + 30) + stok pengaman | `90.9` |
| `stok_31okt` | angka | Stok sistem per 31 Okt 2026 | `50` |
| `jumlah_pesan` | angka | Kekurangan, dibulatkan ke atas ke kelipatan `isi_per_pembelian` | `50` |
| `satuan` | teks | `unit` atau `kg` | `kg` |
| `jumlah_karung` | angka | Jumlah karung, khusus induk 50 kg | `1` |
| `catatan` | teks | Diisi jika stok sistem negatif dan perlu dicek fisik | `stok sistem negatif, cek stok fisik dulu` |

`forecasts`, `model_runs`, dan `rencana_pesanan` di folder ini berasal dari model yang dipilih dengan satu periode validasi (sama dengan N-HiTS). Versi dari model yang dipilih dengan time series cross validation dibuat oleh `notebooks/eksplorasi/modeling_cross_validation.ipynb` di `data/interim/` dengan akhiran `_cv` (formatnya sama), dan dipakai oleh dashboard TakarTani.

---

## Status dan Kualitas Data

### `data_status`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `kanal` | teks | Kanal atau sumber data | `Offline` |
| `periode_mulai` | tanggal | Data pertama | `2023-11-01` |
| `data_complete_until` | tanggal | Data dianggap lengkap sampai tanggal ini | `2026-10-31` |
| `catatan` | teks | Keterangan cara data tercatat | `rekap harian dari nota toko` |

### `product_mapping`
Cara setiap teks produk di data mentah dipetakan ke SKU.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `sumber` | teks | Asal teks: `offline`, `online`, `opname`, `stok_masuk_keluar`, dan lain-lain | `offline` |
| `teks` | teks | Teks produk yang sudah dirapikan (huruf kecil, spasi dirapikan) | `aabcel` |
| `contoh_teks_asli` | teks | Contoh teks seperti tertulis di data mentah | `AABCEL` |
| `jumlah_baris` | angka | Banyaknya baris dengan teks ini | `1` |
| `baris_masuk` | angka | Banyaknya baris yang berhasil masuk ke tabel bersih | `1` |
| `aturan` | teks | Aturan pemetaan, mis. `kode`, `nama`, `nama terpotong`, `mapping tersimpan -> kode` | `mapping tersimpan -> kode` |
| `sku_hasil` | teks | SKU hasil pemetaan. Kosong jika tidak dikenali | `ABACEL` |
| `status` | teks | `masuk`, `sebagian ditolak`, atau `ditolak` | `masuk` |

### `penjualan_ambigu`
Penjualan offline yang nama produknya cocok ke beberapa SKU. Tidak masuk `transaction_items` dan tidak dipakai sebagai target model.

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `tanggal`, `bulan`, `kanal` | tanggal, teks, teks | Waktu dan kanal penjualan | `2023-11-02`, `2023-11`, `Offline` |
| `teks_asli` | teks | Nama produk di nota | `Pupuk Amazing` |
| `qty`, `subtotal` | angka | Unit dan nilai penjualan | `1`, `18500` |
| `sku_kandidat` | teks | SKU yang mungkin dimaksud | `AGB, AGT` |
| `alasan` | teks | Alasan tidak bisa dipastikan | `nama dipakai beberapa SKU: harga cocok ke lebih dari satu kandidat` |
| `berkas`, `baris_excel` | teks, angka | Asal baris | |

### `laporan_ditolak`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `tahap` | teks | Jenis data: `offline`, `online`, `opname`, `stok_masuk_keluar` | `offline` |
| `berkas`, `baris_excel` | teks, angka | Asal baris | |
| `teks` | teks | Teks produk di data mentah | `Pupuk Amazing` |
| `alasan` | teks | Alasan lengkap baris ditolak | |
| `rincian_harga` | teks | Perbandingan harga dengan SKU kandidat, jika relevan | `AGB (rasio 1.00, bulan yang sama); ...` |
| `jenis_alasan` | teks | Kelompok alasan: `nama dipakai beberapa SKU`, `SKU tidak dikenal`, `harga tidak sesuai SKU hasil mapping salah ketik`, `qty kosong dan tidak bisa dihitung` | `SKU tidak dikenal` |

### `duplikat_per_berkas`

| Kolom | Tipe | Arti | Contoh |
|---|---|---|---|
| `tahap` | teks | Jenis data | `offline` |
| `berkas` | teks | Berkas mentah | `rekap_penjualan_offline_2023-11.xlsx` |
| `jenis` | teks | `duplikat mentah` (persis sama) atau `duplikat setelah dibersihkan` | `duplikat mentah` |
| `baris_dibuang` | angka | Banyaknya baris yang dibuang | `14` |

### `change_log`
Catatan setiap perubahan saat cleaning. Berkas ini besar dan dapat dibuat ulang dengan notebook 01, jadi tidak di-commit ke repo.

| Kolom | Tipe | Arti |
|---|---|---|
| `tahap` | teks | Jenis data yang dibersihkan |
| `berkas`, `baris_excel` | teks, angka | Asal baris |
| `kolom` | teks | Kolom yang berubah |
| `masalah` | teks | Masalah yang ditemukan |
| `tindakan` | teks | Tindakan yang dilakukan |
| `nilai_lama`, `nilai_baru` | teks | Nilai sebelum dan sesudah |
| `kategori` | teks | `diperbaiki`, `dibuang`, `dipetakan otomatis`, `ditolak (dilaporkan)`, dan lain-lain |
