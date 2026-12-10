# Halaman Sales Analytics: performa penjualan per kanal, kategori, marketplace, dan produk
# untuk periode yang dipilih (minimal 3 bulan).

import io

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dash_table, dcc, html, no_update

import hitung
import pencarian
import sumber_data
from komponen import (GAYA_TABEL, WARNA_KANAL, WARNA_KATEGORI, WARNA_REDAM, WARNA_REDUP, WARNA_SOROT, angka,
                      bagian, batang_progres, deret_kpi, donat, grafik_hero, jalur, kartu, kosong, legenda,
                      legenda_porsi, panel, panel_utama, persen, rapikan, rupiah, rupiah_singkat, sel_kpi, sparkline,
                      ubah, ubin)

MINIMAL_BULAN = 3
NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def label_bulan(periode):
    return f"{NAMA_BULAN[periode.month - 1]} {periode.year}"


def label_rentang(mulai, akhir):
    return f"{label_bulan(mulai)} – {label_bulan(akhir)}"


def pilihan_bulan():
    d = sumber_data.ambil()
    semua = pd.period_range(d.BULAN_AWAL, d.BULAN_AKHIR, freq="M")
    return [{"label": label_bulan(b), "value": str(b)} for b in semua]


def baca_periode(mulai, akhir):
    # Kembalikan (mulai, akhir, pesan_error). Pesan error None jika periode sah.
    if not mulai or not akhir:
        return None, None, "Pilih bulan awal dan bulan akhir."
    bulan_mulai, bulan_akhir = pd.Period(mulai, freq="M"), pd.Period(akhir, freq="M")
    if bulan_mulai > bulan_akhir:
        return None, None, "Bulan awal tidak boleh setelah bulan akhir."
    if (bulan_akhir - bulan_mulai).n + 1 < MINIMAL_BULAN:
        return None, None, f"Periode minimal {MINIMAL_BULAN} bulan supaya tren masih bisa dibandingkan."
    return bulan_mulai, bulan_akhir, None


def toggle(id_komponen):
    return dcc.RadioItems(
        id=id_komponen, value="omzet", inline=True, className="toggle",
        options=[{"label": "Omzet", "value": "omzet"}, {"label": "Unit", "value": "unit"}],
    )


def pilih_cakupan():
    return dcc.Dropdown(
        id="sa-tren-cakupan", value="semua", clearable=False, searchable=False, className="pilih-cakupan",
        options=[{"label": "Semua kanal", "value": "semua"}, {"label": "Online saja", "value": "online"}],
    )


def pilihan_kategori():
    d = sumber_data.ambil()
    dijual = d.products[d.products["is_sellable"]]
    jumlah = dijual["kategori"].value_counts()
    return ([{"label": html.Span(["Semua", html.Span(len(dijual), className="jumlah")]), "value": "Semua"}]
            + [{"label": html.Span([k, html.Span(n, className="jumlah")]), "value": k}
               for k, n in jumlah.sort_index().items()])


def layout():
    d = sumber_data.ambil()
    return html.Div(className="halaman", children=[
        html.Div(className="kepala-halaman", children=[
            html.Div([
                html.H1("Sales Analytics"),
                html.P("Tren penjualan dan performa omzet tiap kanal, kategori, dan produk."),
            ]),
            html.Div(className="kontrol", children=[
                html.Div(className="kontrol-periode", children=[
                    dcc.Dropdown(id="sa-mulai", options=pilihan_bulan(), clearable=False, searchable=False,
                                 value=str(max(d.BULAN_AWAL, d.BULAN_LENGKAP - 11)), className="pilih-bulan"),
                    html.Span("sampai", className="kontrol-teks"),
                    dcc.Dropdown(id="sa-akhir", options=pilihan_bulan(), value=str(d.BULAN_LENGKAP), clearable=False,
                                 searchable=False, className="pilih-bulan"),
                ]),
                html.Button("Export Excel", id="sa-export", className="tombol"),
                dcc.Download(id="sa-unduh"),
            ]),
        ]),
        html.Div(id="sa-peringatan"),
        html.Div(id="sa-hero"),
        html.Div(id="sa-kpi"),

        bagian("Kanal penjualan", "Dari mana omzet datang, dan kanal mana yang paling menguntungkan.", [
            panel([
                kartu("Tren per kanal", "Perubahan tiap kanal dibanding periode sebelumnya yang sama panjang.",
                      [html.Div(id="sa-tren-kanal", className="tumbuh-kanal"),
                       dcc.Graph(id="sa-tren", config={"displayModeBar": False})],
                      kanan=html.Div([pilih_cakupan(), toggle("sa-tren-mode")], className="dua-toggle"),
                      kelas="lebar-2"),
                kartu("Porsi tiap kanal", None, [html.Div(id="sa-kanal-donat", className="donat-tumpuk")],
                      kanan=toggle("sa-kanal-mode")),
            ], kelas="kolom-3"),
            panel([
                kartu("Keuntungan bersih per kanal", "Margin bersih tiap kanal, dari yang tertinggi.",
                      [html.Div(id="sa-kanal-margin", className="margin-kanal"),
                       html.P("Margin offline belum dikurangi biaya operasional toko. Margin online sudah dikurangi "
                              "komisi platform, program ongkir, dan biaya packing.", className="catatan-kecil")]),
            ]),
        ]),

        bagian("Kategori produk", "Porsi omzet dan keuntungan bersih tiap kategori.", [
            panel([
                kartu("Porsi omzet", None, [html.Div(id="sa-kategori-donat", className="donat-samping")]),
                kartu("Keuntungan bersih", "Bagian omzet yang tersisa setelah modal barang dan biaya platform.",
                      [html.Div(id="sa-kategori-margin")]),
            ], kelas="kolom-2"),
        ]),

        bagian("Marketplace", "Seberapa efektif trafik di Shopee, Tokopedia, dan TikTok Shop berubah jadi pesanan.", [
            panel([
                kartu("Performa tiap marketplace", None, [html.Div(id="sa-marketplace")]),
                kartu("Sering diklik, jarang dibeli",
                      "Klik terbanyak dengan konversi di bawah median. Periksa foto, deskripsi, dan harganya.",
                      [html.Div(id="sa-klik")], kelas="lebar-2"),
            ], kelas="kolom-3 kiri-lebar"),
        ]),

        bagian("Produk", "Urutan produk dari omzet terbesar pada periode yang dipilih.", [
            panel([
                kartu("Peringkat produk", None,
                      [html.Div(className="baris-filter", children=[
                          dcc.RadioItems(id="sa-kategori", options=pilihan_kategori(), value="Semua", inline=True,
                                         className="pilihan-kategori"),
                          dcc.Input(id="sa-cari", type="text", placeholder="Cari produk atau SKU", debounce=True,
                                    className="kotak-cari")]),
                       html.Div(id="sa-peringkat")]),
            ]),
        ]),
    ])


# ---------- isi section ----------
def seri_bulanan(m, a):
    # Angka dasar per bulan untuk sparkline kartu KPI.
    d = sumber_data.ambil()
    return [hitung.angka_dasar(d, b, b) for b in pd.period_range(m, a, freq="M")]


def isi_hero(m, a):
    d = sumber_data.ambil()
    t = hitung.tren_kanal(m, a)
    dasar = hitung.angka_dasar(d, m, a)
    lalu = hitung.periode_sebelumnya(d, m, a)
    ubah_omzet = t["perubahan_omzet_persen"]
    if lalu and ubah_omzet is not None:
        arah = "naik" if ubah_omzet >= 0 else "turun"
        kalimat = f"{arah.capitalize()} {persen(abs(ubah_omzet))} dibanding {label_rentang(*lalu)}."
    else:
        kalimat = "Belum ada periode sebelumnya yang sama panjang untuk dibandingkan."
    label = [label_bulan(pd.Period(b["bulan"], freq="M")) for b in t["bulanan"]]
    nilai = [b["total_omzet"] for b in t["bulanan"]]
    return panel_utama(
        f"Omzet {label_rentang(m, a)}", rupiah_singkat(t["total_omzet"]), kalimat,
        [("Unit terjual", angka(dasar["unit"])), ("Transaksi", angka(dasar["transaksi"])),
         ("Lama periode", f"{(a - m).n + 1} bulan")],
        grafik_hero(label, nilai, [rupiah(v) for v in nilai], jumlah_sorot=0))


def isi_kpi(m, a):
    r = hitung.ringkasan(m, a)
    seri = seri_bulanan(m, a)
    label = [label_bulan(b) for b in pd.period_range(m, a, freq="M")]
    sku = r["sku_terjual"]

    def garis(kunci, format_teks, warna):
        nilai = [b[kunci] for b in seri]
        return sparkline(label, nilai, [format_teks(v) for v in nilai], warna)

    return deret_kpi([
        sel_kpi("Margin bersih", persen(r["margin_bersih"]["nilai_persen"]), r["margin_bersih"]["perubahan_poin"],
                "poin", bawah=garis("margin_bersih_persen", persen, "#24563a")),
        sel_kpi("Nilai per transaksi", rupiah_singkat(r["rata_nilai_transaksi"]["nilai_rp"]),
                r["rata_nilai_transaksi"]["perubahan_persen"], "%",
                bawah=garis("rata_nilai_transaksi", rupiah_singkat, "#24563a")),
        sel_kpi("SKU terjual", f"{sku['jumlah']} dari {sku['total_sku_dijual']}", False,
                keterangan=f"{persen(sku['jumlah'] / sku['total_sku_dijual'] * 100)} SKU yang dijual laku",
                bawah=jalur(sku["jumlah"] / sku["total_sku_dijual"] * 100, "#24563a")),
        sel_kpi("Porsi omzet online", persen(r["porsi_omzet_online"]["nilai_persen"]),
                r["porsi_omzet_online"]["perubahan_poin"], "poin",
                bawah=garis("porsi_online_persen", persen, "#24563a")),
    ])


def isi_tumbuh_kanal(m, a, mode, daftar_kanal):
    # Satu baris per kanal: warna, nama, dan perubahan dibanding periode sebelumnya.
    d = sumber_data.ambil()
    sekarang = {b["kanal"]: b[mode] for b in hitung.kanal(m, a)["kanal"]}
    lalu = hitung.periode_sebelumnya(d, m, a)
    sebelum = {b["kanal"]: b[mode] for b in hitung.kanal(*lalu)["kanal"]} if lalu else {}
    isi = []
    for nama in daftar_kanal:
        if not lalu:
            perubahan = ubah(None)
        elif sebelum.get(nama, 0) == 0:
            perubahan = html.Span("baru dibuka", className="ubah ubah-netral")
        else:
            perubahan = ubah(hitung.ubah_persen(sekarang[nama], sebelum[nama]))
        isi.append(html.Span(className="tumbuh-item", children=[
            html.Span(className="titik", style={"background": WARNA_KANAL[nama]}),
            html.Span(nama), perubahan]))
    return isi


def isi_tren(m, a, mode, cakupan):
    t = hitung.tren_kanal(m, a)
    daftar_kanal = [k for k in sumber_data.KANAL if cakupan == "semua" or k != "Offline"]

    label = [label_bulan(pd.Period(b["bulan"], freq="M")) for b in t["bulanan"]]
    fig = go.Figure()
    for nama in daftar_kanal:
        nilai = [b["kanal"][nama][mode] for b in t["bulanan"]]
        teks = [None if v is None else (rupiah(v) if mode == "omzet" else f"{angka(v)} unit") for v in nilai]
        if mode == "omzet":                               # sumbu y dalam juta rupiah supaya mudah dibaca
            nilai = [None if v is None else v / 1e6 for v in nilai]
        fig.add_trace(go.Scatter(
            x=label, y=nilai, name=nama, mode="lines", customdata=teks,
            line=dict(color=WARNA_KANAL[nama], width=2, shape="spline", smoothing=0.55),
            hovertemplate=f"{nama}: %{{customdata}}<extra></extra>",
        ))
    kanal_per_bulan = {}
    for buka in t["kanal_dibuka"]:
        kanal_per_bulan.setdefault(buka["bulan_mulai"], []).append(buka["kanal"])
    for bulan_mulai, daftar in kanal_per_bulan.items():
        x = label_bulan(pd.Period(bulan_mulai, freq="M"))
        fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=1, yref="paper", line=dict(color=WARNA_REDUP, width=1, dash="dot"))
        fig.add_annotation(x=x, y=1.07, yref="paper", text=" & ".join(daftar) + " mulai", showarrow=False,
                           font=dict(size=10, color=WARNA_REDUP))
    fig = rapikan(fig, tinggi=250)
    langkah = max(1, -(-len(label) // 12))                 # paling banyak sekitar 12 label sumbu x
    fig.update_layout(margin=dict(t=24, l=4, r=4, b=4), hovermode="x unified")
    fig.update_xaxes(tickvals=label[::langkah], ticktext=label[::langkah])
    fig.update_yaxes(ticksuffix=" jt" if mode == "omzet" else "", tickformat=",.0f")
    return isi_tumbuh_kanal(m, a, mode, daftar_kanal), fig


def isi_kanal_donat(m, a, mode):
    k = hitung.kanal(m, a)["kanal"]
    if sum(b["omzet"] for b in k) == 0:
        return kosong("Tidak ada penjualan pada periode ini.")
    nilai = [b[mode] for b in k]
    teks = [rupiah_singkat(b["omzet"]) if mode == "omzet" else f"{angka(b['unit'])} unit" for b in k]
    warna = [WARNA_KANAL[b["kanal"]] for b in k]
    total = sum(nilai)
    teks_total = rupiah_singkat(total) if mode == "omzet" else f"{angka(total)} unit"
    fig = donat([b["kanal"] for b in k], nilai, warna, teks, teks_total)
    return [dcc.Graph(figure=fig, config={"displayModeBar": False}, className="donat"),
            legenda_porsi([(w, b["kanal"], t, persen(v / total * 100)) for w, b, t, v in zip(warna, k, teks, nilai)])]


def isi_kanal_margin(m, a):
    k = [b for b in hitung.kanal(m, a)["kanal"] if b["margin_bersih_persen"] is not None]
    if not k:
        return kosong("Tidak ada penjualan pada periode ini.")
    k = sorted(k, key=lambda b: b["margin_bersih_persen"], reverse=True)
    terbesar = max(b["margin_bersih_persen"] for b in k)
    return [batang_progres(b["kanal"], persen(b["margin_bersih_persen"]),
                           b["margin_bersih_persen"] / terbesar * 100, WARNA_KANAL[b["kanal"]]) for b in k]


def isi_kategori_donat(m, a):
    k = [b for b in hitung.kategori(m, a)["kategori"] if b["omzet"] > 0]
    if not k:
        return kosong("Tidak ada penjualan pada periode ini.")
    warna = WARNA_KATEGORI[:len(k)]
    teks = [rupiah_singkat(b["omzet"]) for b in k]
    total = sum(b["omzet"] for b in k)
    fig = donat([b["kategori"] for b in k], [b["omzet"] for b in k], warna, teks, rupiah_singkat(total))
    return [dcc.Graph(figure=fig, config={"displayModeBar": False}, className="donat"),
            legenda_porsi([(w, b["kategori"], t, persen(b["omzet"] / total * 100)) for w, b, t in zip(warna, k, teks)])]


def isi_kategori_margin(m, a):
    k = [b for b in hitung.kategori(m, a)["kategori"] if b["margin_bersih_persen"] is not None]
    if not k:
        return kosong("Tidak ada penjualan pada periode ini.")
    k = sorted(k, key=lambda b: b["margin_bersih_persen"], reverse=True)
    terbesar = max(b["margin_bersih_persen"] for b in k)
    return [batang_progres(b["kategori"], persen(b["margin_bersih_persen"]), b["margin_bersih_persen"] / terbesar * 100,
                           WARNA_SOROT if b["margin_bersih_persen"] == terbesar else WARNA_REDAM) for b in k] + [
        html.P("Batang hijau menandai kategori dengan margin bersih tertinggi pada periode ini.", className="catatan-kecil")]


def isi_marketplace(m, a):
    mp = hitung.marketplace(m, a)
    if mp["periode_data_tersedia"] is None:
        return kosong(mp["keterangan"])
    t = mp["total"]
    deret_ubin = html.Div(className="ubin-3", children=[
        ubin("Impresi", angka(t["impresi"])),
        ubin("Klik", angka(t["klik"]), f"CTR {persen(t['ctr_persen'], 2)}"),
        ubin("Pesanan", angka(t["pesanan"]), f"Konversi {persen(t['konversi_persen'], 2)}"),
    ])
    konversi_terbaik = max((b["konversi_persen"] or 0) for b in mp["kanal"])
    baris = [html.Tr([html.Th(h) for h in ["Kanal", "Klik", "Pesanan", "CTR", "Konversi"]])]
    for b in mp["kanal"]:
        terbaik = b["konversi_persen"] == konversi_terbaik and b["konversi_persen"]
        baris.append(html.Tr([
            html.Td(html.Span([html.Span(className="titik", style={"background": WARNA_KANAL[b["kanal"]]}), b["kanal"]],
                              className="sel-kanal")),
            html.Td(angka(b["klik"])), html.Td(angka(b["pesanan"])), html.Td(persen(b["ctr_persen"], 2)),
            html.Td(html.Span(persen(b["konversi_persen"], 2), className="sorot" if terbaik else "")),
        ]))
    keterangan = f"Data marketplace tersedia {mp['periode_data_tersedia']['mulai']} sampai " \
                 f"{mp['periode_data_tersedia']['akhir']}. CTR = klik ÷ impresi, konversi = pesanan ÷ klik."
    return [deret_ubin, html.Table([html.Thead(baris[0]), html.Tbody(baris[1:])], className="tabel"),
            html.P(keterangan, className="catatan-kecil")]


def isi_klik(m, a):
    k = hitung.klik_tinggi_konversi_rendah(m, a)
    if not k["produk"]:
        return kosong(k["keterangan"] or "Tidak ada produk yang memenuhi kriteria.")
    klik_max = max(p["klik"] for p in k["produk"])
    baris = [html.Tr([html.Th(h) for h in ["#", "Produk", "Klik", "Pesanan", "Konversi"]])]
    for i, p in enumerate(k["produk"], start=1):
        baris.append(html.Tr([
            html.Td(i, className="nomor"),
            html.Td([html.Div(p["nama"], className="tebal"), html.Div(p["sku"], className="sku")]),
            html.Td(html.Div(className="klik-sel", children=[
                html.Div(className="klik-batang", children=[
                    html.Div(className="klik-isi", style={"width": f"{p['klik'] / klik_max * 100:.0f}%"})]),
                html.Span(angka(p["klik"]))])),
            html.Td(angka(p["pesanan"])),
            html.Td(persen(p["konversi_persen"], 2), className="angka-merah"),
        ]))
    return [html.P(f"Median konversi periode ini {persen(k['median_konversi_persen'], 2)}, "
                   f"dari {k['jumlah_produk_dinilai']} produk yang dinilai.", className="catatan-kecil atas"),
            html.Table([html.Thead(baris[0]), html.Tbody(baris[1:])], className="tabel tabel-rapat")]


def isi_peringkat(m, a, kategori_dipilih, cari):
    p = hitung.peringkat_produk(m, a)
    tabel = pd.DataFrame(p["produk"])
    if kategori_dipilih and kategori_dipilih != "Semua":
        tabel = tabel[tabel["kategori"] == kategori_dipilih]
    if cari and cari.strip():
        skor = pencarian.cari(cari)
        tabel = tabel[tabel["sku"].isin(skor.index)]
        tabel = tabel.assign(skor=tabel["sku"].map(skor)).sort_values("skor", ascending=False, kind="stable")
        ket_cari = (f"Menampilkan {len(tabel)} produk yang cocok dengan \"{cari.strip()}\", diurutkan dari yang paling mirip. "
                    if len(tabel) else f"Tidak ada produk yang cocok dengan \"{cari.strip()}\". Coba kata lain atau periksa ejaannya. ")
    else:
        ket_cari = ""

    def teks_perubahan(nilai):
        if pd.isna(nilai):
            return "–"
        nilai = int(nilai)
        return f"▲ {nilai}" if nilai > 0 else f"▼ {abs(nilai)}" if nilai < 0 else "="

    tampil = pd.DataFrame({
        "Peringkat": tabel["peringkat"].map(lambda v: "Belum terjual" if pd.isna(v) else f"#{int(v)}"),
        "Produk": tabel["nama"],
        "SKU": tabel["sku"],
        "Kategori": tabel["kategori"],
        "Unit": tabel["unit"].map(angka),
        "Omzet": tabel["omzet"].map(rupiah_singkat),
        "Kontribusi": tabel["kontribusi_persen"].map(persen),
        "Perubahan": tabel["perubahan_peringkat"].map(teks_perubahan),
        "arah": tabel["perubahan_peringkat"].map(
            lambda v: "tetap" if pd.isna(v) else "naik" if v > 0 else "turun" if v < 0 else "tetap"),
        "atas": tabel["peringkat"].map(lambda v: "ya" if not pd.isna(v) and v <= 3 else "tidak"),
    })
    info = p["periode"]
    if info["pembanding_mulai"]:
        ket_perubahan = (f"Perubahan peringkat dibandingkan dengan periode sebelumnya yang panjangnya sama "
                         f"({label_rentang(pd.Period(info['pembanding_mulai'], 'M'), pd.Period(info['pembanding_akhir'], 'M'))}). "
                         "Tanda \"–\" berarti produk belum terjual pada periode pembanding.")
    else:
        ket_perubahan = (f"Kolom Perubahan kosong karena periode {info['jumlah_bulan']} bulan sebelum "
                         f"{label_bulan(pd.Period(info['mulai'], 'M'))} berada di luar data (data dimulai "
                         f"{label_bulan(sumber_data.ambil().BULAN_AWAL)}). Perkecil rentang periode "
                         "agar ada periode pembanding.")
    return [
        dash_table.DataTable(
            data=tampil.to_dict("records"),
            columns=[{"name": c, "id": c} for c in tampil.columns if c not in ("arah", "atas")],
            page_size=10, sort_action="none", **GAYA_TABEL,
            style_data_conditional=[
                {"if": {"filter_query": "{arah} = naik", "column_id": "Perubahan"}, "color": "#2f7d3a", "fontWeight": "600"},
                {"if": {"filter_query": "{arah} = turun", "column_id": "Perubahan"}, "color": "#b8432f", "fontWeight": "600"},
                {"if": {"column_id": "Peringkat"}, "color": WARNA_REDUP, "width": "110px"},
                {"if": {"filter_query": "{atas} = ya", "column_id": "Peringkat"}, "color": WARNA_SOROT, "fontWeight": "600"},
                {"if": {"column_id": "Produk"}, "fontWeight": "600"},
                {"if": {"column_id": "SKU"}, "color": WARNA_REDUP, "fontSize": "12px"},
            ],
        ),
        html.P(ket_cari + f"{p['jumlah_sku_terjual']} dari {p['jumlah_sku_dijual']} SKU dijual terjual pada periode ini. "
               "SKU tanpa penjualan ditaruh paling bawah dengan label \"Belum terjual\". " + ket_perubahan,
               className="catatan-kecil"),
    ]


# ---------- callback ----------
@callback(Output("sa-peringatan", "children"), Input("sa-mulai", "value"), Input("sa-akhir", "value"))
def tampil_peringatan(mulai, akhir):
    m, a, error = baca_periode(mulai, akhir)
    if error:
        return html.Div(error, className="peringatan")
    info = hitung.info_periode(sumber_data.ambil(), m, a)
    if info["peringatan"]:
        return html.Div(info["peringatan"], className="peringatan")
    return None


@callback(Output("sa-hero", "children"), Output("sa-kpi", "children"),
          Input("sa-mulai", "value"), Input("sa-akhir", "value"))
def tampil_kpi(mulai, akhir):
    m, a, error = baca_periode(mulai, akhir)
    return (no_update, no_update) if error else (isi_hero(m, a), isi_kpi(m, a))


@callback(Output("sa-tren-kanal", "children"), Output("sa-tren", "figure"),
          Input("sa-mulai", "value"), Input("sa-akhir", "value"), Input("sa-tren-mode", "value"),
          Input("sa-tren-cakupan", "value"))
def tampil_tren(mulai, akhir, mode, cakupan):
    m, a, error = baca_periode(mulai, akhir)
    return (no_update,) * 2 if error else isi_tren(m, a, mode, cakupan)


@callback(Output("sa-kanal-donat", "children"), Input("sa-mulai", "value"), Input("sa-akhir", "value"),
          Input("sa-kanal-mode", "value"))
def tampil_kanal_donat(mulai, akhir, mode):
    m, a, error = baca_periode(mulai, akhir)
    return no_update if error else isi_kanal_donat(m, a, mode)


@callback(Output("sa-kanal-margin", "children"), Output("sa-kategori-donat", "children"),
          Output("sa-kategori-margin", "children"), Output("sa-marketplace", "children"), Output("sa-klik", "children"),
          Input("sa-mulai", "value"), Input("sa-akhir", "value"))
def tampil_section(mulai, akhir):
    m, a, error = baca_periode(mulai, akhir)
    if error:
        return (no_update,) * 5
    return isi_kanal_margin(m, a), isi_kategori_donat(m, a), isi_kategori_margin(m, a), isi_marketplace(m, a), isi_klik(m, a)


@callback(Output("sa-peringkat", "children"), Input("sa-mulai", "value"), Input("sa-akhir", "value"),
          Input("sa-kategori", "value"), Input("sa-cari", "value"))
def tampil_peringkat(mulai, akhir, kategori_dipilih, cari):
    m, a, error = baca_periode(mulai, akhir)
    return no_update if error else isi_peringkat(m, a, kategori_dipilih, cari)


@callback(Output("sa-unduh", "data"), Input("sa-export", "n_clicks"), State("sa-mulai", "value"),
          State("sa-akhir", "value"), prevent_initial_call=True)
def export_excel(n_klik, mulai, akhir):
    m, a, error = baca_periode(mulai, akhir)
    if error:
        return no_update
    r = hitung.ringkasan(m, a)
    lembar_ringkasan = pd.DataFrame([
        {"indikator": "Margin bersih (%)", "nilai": r["margin_bersih"]["nilai_persen"],
         "periode sebelumnya": r["margin_bersih"]["sebelumnya_persen"], "perubahan": r["margin_bersih"]["perubahan_poin"]},
        {"indikator": "Rata-rata nilai per transaksi (Rp)", "nilai": r["rata_nilai_transaksi"]["nilai_rp"],
         "periode sebelumnya": r["rata_nilai_transaksi"]["sebelumnya_rp"], "perubahan": r["rata_nilai_transaksi"]["perubahan_persen"]},
        {"indikator": "SKU yang terjual", "nilai": r["sku_terjual"]["jumlah"], "periode sebelumnya": None, "perubahan": None},
        {"indikator": "Porsi omzet online (%)", "nilai": r["porsi_omzet_online"]["nilai_persen"],
         "periode sebelumnya": r["porsi_omzet_online"]["sebelumnya_persen"], "perubahan": r["porsi_omzet_online"]["perubahan_poin"]},
    ])
    tren = hitung.tren_kanal(m, a)
    lembar_tren = pd.DataFrame([
        {"bulan": b["bulan"], **{f"omzet {k}": v["omzet"] for k, v in b["kanal"].items()},
         **{f"unit {k}": v["unit"] for k, v in b["kanal"].items()},
         "total omzet": b["total_omzet"], "total unit": b["total_unit"]}
        for b in tren["bulanan"]
    ])
    mp = hitung.marketplace(m, a)
    lembar = {
        "Ringkasan": lembar_ringkasan,
        "Tren Kanal": lembar_tren,
        "Kanal": pd.DataFrame(hitung.kanal(m, a)["kanal"]),
        "Kategori": pd.DataFrame(hitung.kategori(m, a)["kategori"]),
        "Marketplace": pd.DataFrame(mp["kanal"] + [{"kanal": "Total", **mp["total"]}]),
        "Klik Tinggi Konversi Rendah": pd.DataFrame(hitung.klik_tinggi_konversi_rendah(m, a)["produk"]),
        "Peringkat Produk": pd.DataFrame(hitung.peringkat_produk(m, a)["produk"]),
    }
    berkas = io.BytesIO()
    with pd.ExcelWriter(berkas, engine="openpyxl") as writer:
        for nama, tabel in lembar.items():
            tabel.to_excel(writer, sheet_name=nama, index=False)
            sheet = writer.sheets[nama]
            for kolom in sheet.columns:
                panjang = max(len(str(sel.value)) if sel.value is not None else 0 for sel in kolom)
                sheet.column_dimensions[kolom[0].column_letter].width = min(panjang + 2, 40)
    return dcc.send_bytes(berkas.getvalue(), f"sales_analytics_{m}_{a}.xlsx")
