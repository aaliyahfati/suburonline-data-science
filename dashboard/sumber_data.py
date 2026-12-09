# Memuat data dashboard dari folder data/ (hasil siapkan_data.py) sekali saat aplikasi dinyalakan,
# lalu menyiapkan tabel laba per baris penjualan untuk menghitung margin.
#
# Aturan perhitungan sama dengan notebook 02_eda.ipynb:
# - Angka penjualan hanya dari transaction_items.
# - Omzet offline = subtotal, omzet online = netto.
# - Laba online = laba_bersih di online_item_financials (sudah dikurangi HPP dan biaya platform).
# - Laba offline = omzet - qty x HPP per unit, HPP dari harga beli terakhir sampai bulan transaksi.

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"

KANAL = ["Offline", "Shopee", "Tokopedia", "TikTok Shop"]
KANAL_ONLINE = ["Shopee", "Tokopedia", "TikTok Shop"]


def baca(nama, tanggal=()):
    return pd.read_csv(DATA / f"{nama}.csv", parse_dates=list(tanggal))


def hitung_laba(items, finansial, products, riwayat_harga, bundle, bulan_akhir):
    info = products.set_index("sku")

    # harga beli per SKU per bulan; bulan tanpa restok memakai harga terakhir
    semua_bulan = pd.period_range(riwayat_harga["bulan"].min().to_period("M"), bulan_akhir, freq="M")
    beli = riwayat_harga[riwayat_harga["jenis_harga"] == "beli"].copy()
    beli["bulan"] = beli["bulan"].dt.to_period("M")
    harga_beli = beli.pivot_table(index="bulan", columns="sku", values="harga")
    harga_beli = harga_beli.reindex(semua_bulan).ffill()

    def harga_beli_bulan(sku, bulan):
        if sku in harga_beli.columns:
            return harga_beli.at[bulan, sku]
        return np.nan

    def hpp_dari_beli(sku, bulan):
        if pd.notna(info.at[sku, "sku_induk"]):                 # kemasan hasil pemecahan
            return harga_beli_bulan(info.at[sku, "sku_induk"], bulan) * info.at[sku, "faktor_ke_induk"]
        if info.at[sku, "is_bundle"]:                            # paket = jumlah HPP komponen
            komponen = bundle[bundle["sku_paket"] == sku]
            total = 0
            for sku_komponen, qty in zip(komponen["sku_komponen"], komponen["qty_komponen_per_paket"]):
                total = total + harga_beli_bulan(sku_komponen, bulan) * qty
            return total
        return harga_beli_bulan(sku, bulan)

    offline = items[items["kanal"] == "Offline"].copy()
    pasangan = offline[["sku", "bulan"]].drop_duplicates()
    pasangan["hpp_unit"] = [hpp_dari_beli(s, b) for s, b in zip(pasangan["sku"], pasangan["bulan"])]
    offline = offline.merge(pasangan, on=["sku", "bulan"], how="left")
    offline["hpp_unit"] = offline["hpp_unit"].fillna(offline["sku"].map(info["hpp"]))  # belum pernah dibeli: HPP master
    offline["laba_bersih"] = offline["revenue"] - offline["qty"] * offline["hpp_unit"]

    online = finansial.copy()
    online["bulan"] = online["order_date"].dt.to_period("M")
    online["kategori"] = online["sku"].map(info["kategori"])
    online = online.rename(columns={"netto": "revenue"})

    return pd.concat([
        offline[["bulan", "kanal", "kategori", "sku", "revenue", "laba_bersih"]],
        online[["bulan", "kanal", "kategori", "sku", "revenue", "laba_bersih"]],
    ], ignore_index=True)


def muat():
    products = baca("products")
    items = baca("transaction_items", ["tanggal"])
    finansial = baca("online_item_financials", ["order_date"])
    metrik = baca("marketplace_metrics", ["periode_mulai"])
    riwayat_harga = baca("product_price_history", ["bulan"])
    bundle = baca("bundle_components")

    info = products.set_index("sku")
    items["bulan"] = items["tanggal"].dt.to_period("M")
    items["kategori"] = items["sku"].map(info["kategori"])
    items["nama"] = items["sku"].map(info["nama"])
    metrik["bulan"] = metrik["periode_mulai"].dt.to_period("M")

    bulan_akhir = items["bulan"].max()
    bulan_terakhir_kanal = items.groupby("kanal")["bulan"].max()

    return SimpleNamespace(
        products=products,
        info=info,
        items=items,
        metrik=metrik,
        laba=hitung_laba(items, finansial, products, riwayat_harga, bundle, bulan_akhir),
        forecasts=baca("forecasts", ["periode"]),
        rencana_pesanan=baca("rencana_pesanan"),
        model_runs=baca("model_runs", ["train_mulai", "train_selesai", "test_mulai", "test_selesai"]),
        data_status=baca("data_status", ["periode_mulai", "data_complete_until"]),
        BULAN_AWAL=items["bulan"].min(),
        BULAN_AKHIR=bulan_akhir,
        BULAN_LENGKAP=bulan_terakhir_kanal.min(),
        BULAN_MULAI_KANAL=items.groupby("kanal")["bulan"].min(),
        BULAN_TERAKHIR_KANAL=bulan_terakhir_kanal,
    )


_data = muat()


def ambil():
    return _data
