# Halaman Dashboard: prediksi penjualan bulan depan dari model yang dipilih dengan cross validation,
# ringkasan bulan terakhir, rencana pemesanan ke supplier, dan kinerja model.

import pandas as pd
from dash import Input, Output, callback, dash_table, dcc, html

import hitung
import pencarian
import sumber_data
from halaman_sales import label_bulan, label_rentang
from komponen import (GAYA_TABEL, WARNA_DAUN, WARNA_REDAM, WARNA_REDUP, WARNA_SOROT, angka, bagian,
                      batang_progres, deret_kpi, grafik_hero, kartu, panel, panel_utama, persen,
                      rupiah_singkat, sel_kpi, sparkline, ubin)


def label_periode(mulai, akhir):
    # satu bulan cukup ditulis sekali, misalnya "Nov 2026"
    return label_bulan(mulai) if mulai == akhir else label_rentang(mulai, akhir)


def model_aktif():
    d = sumber_data.ambil()
    return d.model_runs.loc[d.model_runs["aktif"].astype(str).str.lower() == "true"].iloc[0]


def tabel_prediksi():
    d = sumber_data.ambil()
    f = d.forecasts.copy()
    f["bulan"] = f["periode"].dt.to_period("M")
    lebar = f.pivot_table(index="sku", columns="bulan", values="qty_prediksi", aggfunc="sum")
    bulan = list(lebar.columns)
    pertama = f[f["bulan"] == bulan[0]].set_index("sku")
    tabel = pd.DataFrame({
        "sku": lebar.index,
        "nama": lebar.index.map(d.info["nama"]),
        "kategori": lebar.index.map(d.info["kategori"]),
    })
    for b in bulan:
        tabel[label_bulan(b)] = lebar[b].round(1).values
    tabel["rentang"] = [f"{angka(pertama.at[s, 'qty_bawah'], 1)} – {angka(pertama.at[s, 'qty_atas'], 1)}"
                        for s in lebar.index]
    return tabel.sort_values(label_bulan(bulan[0]), ascending=False).reset_index(drop=True), bulan


def unit_bulanan(akhir, jumlah=12):
    d = sumber_data.ambil()
    awal = akhir - (jumlah - 1)
    return d.items[(d.items["bulan"] >= awal) & (d.items["bulan"] <= akhir)].groupby("bulan")["qty"].sum()


def prediksi_bulanan():
    d = sumber_data.ambil()
    f = d.forecasts.copy()
    f["bulan"] = f["periode"].dt.to_period("M")
    return f.groupby("bulan")["qty_prediksi"].sum()


def layout():
    d = sumber_data.ambil()
    akhir = d.BULAN_LENGKAP
    lalu = akhir - 1
    ini = hitung.angka_dasar(d, akhir, akhir)
    sebelum = hitung.angka_dasar(d, lalu, lalu)
    bulan12 = pd.period_range(akhir - 11, akhir, freq="M")
    seri = [hitung.angka_dasar(d, b, b) for b in bulan12]
    label12 = [label_bulan(b) for b in bulan12]

    def garis(kunci, format_teks):
        nilai = [b[kunci] for b in seri]
        return sparkline(label12, nilai, [format_teks(v) for v in nilai], WARNA_DAUN)

    kpi = deret_kpi([
        sel_kpi("Omzet", rupiah_singkat(ini["omzet"]), hitung.ubah_persen(ini["omzet"], sebelum["omzet"]), "%",
                bawah=garis("omzet", rupiah_singkat)),
        sel_kpi("Unit terjual", angka(ini["unit"]), hitung.ubah_persen(ini["unit"], sebelum["unit"]), "%",
                bawah=garis("unit", lambda v: f"{angka(v)} unit")),
        sel_kpi("Transaksi", angka(ini["transaksi"]), hitung.ubah_persen(ini["transaksi"], sebelum["transaksi"]), "%",
                bawah=garis("transaksi", angka)),
        sel_kpi("Margin bersih", persen(ini["margin_bersih_persen"]),
                hitung.ubah_poin(ini["margin_bersih_persen"], sebelum["margin_bersih_persen"]), "poin",
                bawah=garis("margin_bersih_persen", persen)),
    ])

    tabel, bulan_prediksi = tabel_prediksi()
    rentang_prediksi = label_periode(bulan_prediksi[0], bulan_prediksi[-1])

    return html.Div(className="halaman", children=[
        html.Div(className="kepala-halaman", children=[
            html.Div([
                html.H1("Dashboard"),
                html.P("Prediksi penjualan bulan depan, ringkasan bulan terakhir, dan rencana pemesanan."),
            ]),
        ]),
        panel_utama_prediksi(akhir),

        bagian(label_bulan(akhir), f"Bulan terakhir yang datanya lengkap, dibanding {label_bulan(lalu)}. "
                                   "Arahkan kursor ke grafik untuk melihat 12 bulan terakhir.", [kpi]),

        bagian("Prediksi", f"Perkiraan unit terjual {rentang_prediksi} dari model {model_aktif()['nama_model']}, "
                           "yang dipilih dengan time series cross validation.", [
            panel([kartu_model(), kartu_kategori(rentang_prediksi)], kelas="kolom-2"),
            panel([
                kartu("Prediksi per produk",
                      f"Rentang adalah perkiraan bawah dan atas untuk {label_bulan(bulan_prediksi[0])}.",
                      [html.Div(id="db-prediksi")],
                      kanan=dcc.Input(id="db-cari", type="text", placeholder="Cari produk atau SKU", debounce=True,
                                      className="kotak-cari")),
            ]),
        ]),

        bagian("Rencana pemesanan", "SKU yang stoknya di bawah titik pesan ulang per 31 Okt 2026.", [kartu_pesanan()]),
    ])


def panel_utama_prediksi(akhir):
    aktual = unit_bulanan(akhir)
    prediksi = prediksi_bulanan()
    total = prediksi.sum()
    pembanding = aktual.iloc[-len(prediksi):]                 # bulan terakhir sebanyak bulan yang diprediksi
    perubahan = hitung.ubah_persen(total, pembanding.sum())
    arah = "lebih tinggi" if perubahan >= 0 else "lebih rendah"
    label = [label_bulan(b) for b in list(aktual.index) + list(prediksi.index)]
    nilai = list(aktual.values) + list(prediksi.values)
    teks = [f"{angka(v)} unit terjual" for v in aktual.values] + [f"Prediksi {angka(v)} unit" for v in prediksi.values]
    return panel_utama(
        f"Prediksi unit terjual {label_periode(prediksi.index[0], prediksi.index[-1])}",
        f"{angka(total)} unit",
        f"{persen(abs(perubahan))} {arah} dari penjualan {label_periode(pembanding.index[0], pembanding.index[-1])}. "
        "Batang kuning adalah prediksi.",
        [(f"{label_bulan(b)}, terjual", f"{angka(aktual[b])} unit")      # pembanding: bulan lalu dan tahun lalu
         for b in [akhir, prediksi.index[0] - 12] if b in aktual.index],
        grafik_hero(label, nilai, teks, jumlah_sorot=len(prediksi)))


def kartu_model():
    d = sumber_data.ambil()
    runs = d.model_runs.set_index("nama_model")
    aktif = model_aktif()                                      # model yang dipakai untuk prediksi
    base = runs.loc["Baseline rata-rata 3 bulan"]
    meleset_model, meleset_manual = aktif["wape"] * 100, base["wape"] * 100
    lebih_kecil = (base["wape"] - aktif["wape"]) / base["wape"] * 100
    terbesar = max(aktif["wape"], base["wape"])
    uji = label_rentang(aktif["test_mulai"].to_period("M"), aktif["test_selesai"].to_period("M"))

    selisih = meleset_manual - meleset_model
    if selisih <= 0:
        banding = "belum lebih baik"
    elif selisih < 5:                                      # beda kurang dari 5 poin: jangan dilebih-lebihkan
        banding = "sedikit lebih baik"
    else:
        banding = "lebih baik"

    return kartu("Kinerja model",
                 f"Kesalahan prediksi pada data uji {uji}. Makin kecil makin baik.",
                 [html.P(f"Rata-rata prediksi meleset {angka(meleset_model)}%, {banding} dari cara manual "
                         f"({angka(meleset_manual)}%).", className="model-ringkas"),
                  html.Div(className="ubin-2", children=[
                      ubin("WAPE", persen(meleset_model), f"{angka(lebih_kecil, 1)}% lebih kecil dari baseline"),
                      ubin("MAE", angka(aktif["mae"], 2), "unit per SKU per bulan")]),
                  batang_progres(aktif["nama_model"], persen(meleset_model), aktif["wape"] / terbesar * 100, WARNA_SOROT),
                  batang_progres("Baseline rata-rata 3 bulan", persen(meleset_manual), base["wape"] / terbesar * 100,
                                 WARNA_REDAM),
                  html.Div(className="model-insight", children=[
                      html.Span("Insight", className="model-insight-judul"),
                      html.Span("Saat memesan barang, pakai kolom Rentang di tabel prediksi per produk sebagai batas "
                                "aman, bukan hanya angka prediksinya.")]),
                  html.P("WAPE adalah total selisih prediksi dengan penjualan asli, dibagi total penjualan asli.",
                         className="catatan-kecil")])


def kartu_kategori(rentang_prediksi):
    d = sumber_data.ambil()
    f = d.forecasts.copy()
    f["kategori"] = f["sku"].map(d.info["kategori"])
    per_kategori = f.groupby("kategori")["qty_prediksi"].sum().sort_values(ascending=False)
    terbesar = per_kategori.max()
    return kartu("Prediksi per kategori", f"Total perkiraan unit terjual {rentang_prediksi}.",
                 [batang_progres(k, f"{angka(v)} unit", v / terbesar * 100, WARNA_SOROT if i == 0 else WARNA_REDAM)
                  for i, (k, v) in enumerate(per_kategori.items())])


def kartu_pesanan():
    d = sumber_data.ambil()
    r = d.rencana_pesanan.copy()
    perlu_cek = r["catatan"].notna().sum()
    deret_ubin = html.Div(className="ubin-3", children=[
        ubin("SKU perlu dipesan", angka(len(r))),
        ubin("Supplier dihubungi", angka(r["supplier_utama"].nunique())),
        ubin("Perlu cek stok fisik", angka(perlu_cek), "stok di sistem negatif"),
    ])
    tampil = pd.DataFrame({
        "Produk": r["nama"],
        "SKU": r["sku"],
        "Supplier": r["supplier_utama"],
        "Lead time": r["lead_time_hari"].map(lambda v: f"{angka(v)} hari"),
        "Stok 31 Okt": r["stok_31okt"].map(lambda v: angka(v, 0)),
        "Kebutuhan": r["kebutuhan"].map(lambda v: angka(v, 1)),
        "Jumlah pesan": [f"{angka(j)} {s}" for j, s in zip(r["jumlah_pesan"], r["satuan"])],
        "Catatan": r["catatan"].fillna(""),
    })
    return panel([kartu("Daftar pesanan ke supplier",
                 "Kebutuhan = permintaan harian × (lead time + 30 hari) + stok pengaman. "
                 "Jumlah pesan dibulatkan ke kelipatan pembelian.",
                 [deret_ubin, dash_table.DataTable(
                     data=tampil.to_dict("records"), columns=[{"name": c, "id": c} for c in tampil.columns],
                     page_size=10, **GAYA_TABEL,
                    style_cell_conditional=[
                         {"if": {"column_id": "Produk"}, "minWidth": "150px"},
                         {"if": {"column_id": "Catatan"}, "minWidth": "220px"},
                     ],
                     style_data_conditional=[
                         {"if": {"column_id": "Produk"}, "fontWeight": "600"},
                         {"if": {"column_id": "SKU"}, "color": WARNA_REDUP, "fontSize": "12px"},
                         {"if": {"column_id": "Jumlah pesan"}, "fontWeight": "600", "color": WARNA_SOROT},
                         {"if": {"filter_query": "{Catatan} != ''", "column_id": "Catatan"}, "color": "#b8432f"},
                     ])])])


@callback(Output("db-prediksi", "children"), Input("db-cari", "value"))
def tampil_prediksi(cari):
    tabel, bulan = tabel_prediksi()
    ket_cari = None
    if cari and cari.strip():
        skor = pencarian.cari(cari)
        tabel = tabel[tabel["sku"].isin(skor.index)]
        tabel = tabel.assign(skor=tabel["sku"].map(skor)).sort_values("skor", ascending=False, kind="stable")
        ket_cari = (f"Menampilkan {len(tabel)} produk yang cocok dengan \"{cari.strip()}\", diurutkan dari yang paling mirip."
                    if len(tabel) else f"Tidak ada produk yang cocok dengan \"{cari.strip()}\". Coba kata lain atau periksa ejaannya.")
    kolom_bulan = [label_bulan(b) for b in bulan]
    tampil = tabel.rename(columns={"sku": "SKU", "nama": "Produk", "kategori": "Kategori",
                                   "rentang": f"Rentang {kolom_bulan[0]}"})
    kolom = ([{"name": "Produk", "id": "Produk"}, {"name": "SKU", "id": "SKU"}, {"name": "Kategori", "id": "Kategori"}]
             + [{"name": k, "id": k, "type": "numeric",
                 "format": {"locale": {"decimal": ",", "group": "."}, "specifier": ",.1f"}} for k in kolom_bulan]
             + [{"name": f"Rentang {kolom_bulan[0]}", "id": f"Rentang {kolom_bulan[0]}"}])
    tabel_dash = dash_table.DataTable(
        data=tampil.to_dict("records"), columns=kolom, page_size=8, sort_action="native", **GAYA_TABEL,
        style_data_conditional=[
            {"if": {"column_id": "Produk"}, "fontWeight": "600"},
            {"if": {"column_id": "SKU"}, "color": WARNA_REDUP, "fontSize": "12px"},
            {"if": {"column_id": kolom_bulan[0]}, "fontWeight": "600", "color": WARNA_SOROT},
        ],
    )
    if ket_cari is None:
        return tabel_dash
    return [tabel_dash, html.P(ket_cari, className="catatan-kecil")]
