# Menyalin kolom yang dibutuhkan dashboard ke dashboard/data.
# - Data penjualan, produk, dan marketplace dari data/processed (hasil notebook 01 dan 02).
# - Prediksi, kinerja model, dan rencana pesanan dari data/interim/*_cv.csv, yaitu hasil
#   notebooks/eksplorasi/modeling_cross_validation.ipynb (model terpilih dengan cross validation).
# Jalankan setelah notebook-notebook itu dijalankan:
#     python siapkan_data.py
# Folder dashboard/data ikut ke GitHub supaya bisa dibaca saat di-deploy.
# Data mentah dan data olahan lengkap tidak ikut disalin.

from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent
PROCESSED = FOLDER.parent / "data" / "processed"
INTERIM = FOLDER.parent / "data" / "interim"
DARI_CV = {"forecasts", "rencana_pesanan", "model_runs"}      # dibaca dari data/interim/<nama>_cv.csv
TUJUAN = FOLDER / "data"

KOLOM = {
    "products": ["sku", "nama", "kategori", "is_sellable", "is_bundle", "sku_induk", "faktor_ke_induk", "hpp"],
    "transaction_items": ["transaction_id", "kanal", "tanggal", "sku", "qty", "revenue"],
    "online_item_financials": ["kanal", "order_date", "sku", "netto", "laba_bersih"],
    "marketplace_metrics": ["periode_mulai", "kanal", "sku", "impresi", "klik", "pesanan"],
    "product_price_history": ["jenis_harga", "sku", "bulan", "harga"],
    "bundle_components": ["sku_paket", "sku_komponen", "qty_komponen_per_paket"],
    "data_status": ["kanal", "periode_mulai", "data_complete_until"],
    "forecasts": ["run_id", "sku", "periode", "qty_prediksi", "qty_bawah", "qty_atas"],
    "rencana_pesanan": ["sku", "nama", "supplier_utama", "lead_time_hari", "permintaan_harian", "kebutuhan",
                        "stok_31okt", "jumlah_pesan", "satuan", "jumlah_karung", "catatan"],
    "model_runs": ["run_id", "nama_model", "train_mulai", "train_selesai", "test_mulai", "test_selesai",
                   "wape", "mae", "rmse", "aktif"],
}

TUJUAN.mkdir(exist_ok=True)
for nama, kolom in KOLOM.items():
    sumber = INTERIM / f"{nama}_cv.csv" if nama in DARI_CV else PROCESSED / f"{nama}.csv"
    tabel = pd.read_csv(sumber, usecols=kolom)
    tabel[kolom].to_csv(TUJUAN / f"{nama}.csv", index=False)
    print(f"{nama:24s} {len(tabel):>7} baris dari {sumber.parent.name}/{sumber.name} -> data/{nama}.csv")
