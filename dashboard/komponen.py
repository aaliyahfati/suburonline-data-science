# Bagian tampilan yang dipakai di kedua halaman: format angka, panel, angka perubahan, dan gaya grafik.

from dash import dcc, html
import plotly.graph_objects as go

# Warna kanal dan kategori sudah dicek supaya tetap bisa dibedakan oleh pembaca buta warna.
WARNA_KANAL = {"Offline": "#2f6f3a", "Shopee": "#ea8a2c", "Tokopedia": "#119c8f", "TikTok Shop": "#8250b8"}
WARNA_KATEGORI = ["#2f7d3a", "#d9952a", "#3b6fc4", "#c2513b", "#7a5cc0", "#139a92"]
WARNA_DAUN = "#24563a"        # warna utama: hijau daun tua
WARNA_PADI = "#e3c46b"        # sorotan di atas latar hijau
WARNA_SOROT = "#2f7d3a"       # sorotan di atas latar putih
WARNA_REDAM = "#cdd3c6"       # batang yang tidak disorot
WARNA_TEKS = "#1d2620"
WARNA_REDUP = "#6b7268"
WARNA_GRID = "#e8eae3"
FONT = "'Public Sans', system-ui, sans-serif"


# ---------- format angka (gaya Indonesia) ----------
def angka(nilai, desimal=0):
    if nilai is None:
        return "-"
    teks = f"{nilai:,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


def rupiah(nilai):
    if nilai is None:
        return "-"
    return "Rp" + angka(nilai)


def rupiah_singkat(nilai):
    if nilai is None:
        return "-"
    if abs(nilai) >= 1e9:
        return f"Rp{angka(nilai / 1e9, 2)} M"
    if abs(nilai) >= 1e6:
        return f"Rp{angka(nilai / 1e6, 1)} jt"
    if abs(nilai) >= 1e3:
        return f"Rp{angka(nilai / 1e3, 1)} rb"
    return rupiah(nilai)


def persen(nilai, desimal=1):
    return "-" if nilai is None else f"{angka(nilai, desimal)}%"


# ---------- komponen ----------
def ubah(perubahan, satuan="%"):
    # Angka perubahan sebagai teks berwarna: +1,2 poin (hijau) atau −1,7% (merah).
    if perubahan is None:
        return html.Span("tanpa pembanding", className="ubah ubah-netral")
    tanda = "+" if perubahan > 0 else "−" if perubahan < 0 else "±"
    teks = f"{tanda}{angka(abs(perubahan), 1)}{'%' if satuan == '%' else ' poin'}"
    kelas = "ubah-naik" if perubahan > 0 else "ubah-turun" if perubahan < 0 else "ubah-netral"
    return html.Span(teks, className=f"ubah {kelas}")


def warna_rgba(hex_warna, alpha):
    h = hex_warna.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def sparkline(label, nilai, teks, warna, tinggi=52):
    # Grafik garis mini dengan area gradasi yang memudar ke bawah; arahkan kursor untuk melihat angka tiap bulan.
    angka_ada = [v for v in nilai if v is not None]
    bawah, atas = (min(angka_ada), max(angka_ada)) if angka_ada else (0, 1)
    jarak = (atas - bawah) or abs(atas) or 1
    batas_bawah, batas_atas = bawah - jarak * 0.35, atas + jarak * 0.2
    # Area diisi sampai batas bawah grafik (bukan sampai nol) supaya gradasinya terlihat utuh.
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=label, y=[batas_bawah] * len(label), mode="lines", line=dict(width=0),
                             hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(
        x=label, y=nilai, mode="lines", line=dict(color=warna, width=1.8, shape="spline", smoothing=0.9),
        fill="tonexty",
        fillgradient=dict(type="vertical", start=batas_bawah, stop=atas,
                          colorscale=[[0, warna_rgba(warna, 0)], [1, warna_rgba(warna, 0.3)]]),
        customdata=teks, hovertemplate="%{x}<br><b>%{customdata}</b><extra></extra>",
    ))
    fig.update_yaxes(range=[batas_bawah, batas_atas])
    fig.update_layout(height=tinggi, margin=dict(l=0, r=0, t=2, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", showlegend=False, hovermode="x",
                      hoverlabel=dict(bgcolor="white", bordercolor=WARNA_GRID,
                                      font=dict(color=WARNA_TEKS, family=FONT, size=11)))
    fig.update_xaxes(visible=False, showspikes=True, spikemode="across", spikethickness=1,
                     spikecolor=WARNA_REDAM, spikedash="solid")
    fig.update_yaxes(visible=False)
    return dcc.Graph(figure=fig, config={"displayModeBar": False}, className="sparkline")


def sel_kpi(judul, nilai, perubahan=None, satuan="%", keterangan=None, bawah=None):
    # Satu sel dalam deret KPI. Deret KPI dibungkus satu permukaan dan dipisah garis tipis.
    baris = [html.Span(nilai, className="kpi-nilai")]
    if perubahan is not False:
        baris.append(ubah(perubahan, satuan))
    return html.Div(className="kpi", children=[
        html.Div(judul, className="kpi-judul"),
        html.Div(baris, className="kpi-baris"),
        html.Div(keterangan, className="kpi-ket") if keterangan else None,
        html.Div(bawah, className="kpi-bawah") if bawah is not None else None,
    ])


def deret_kpi(sel):
    return html.Div(sel, className="deret-kpi")


def jalur(lebar_persen, warna):
    return html.Div(className="jalur", children=[
        html.Div(style={"width": f"{max(min(lebar_persen, 100), 1.5):.1f}%", "background": warna})])


def bagian(judul, deskripsi, isi):
    # Satu bagian halaman: judul di atas latar, lalu panel berisi blok-blok.
    return html.Section(className="bagian", children=[
        html.Div(className="bagian-kepala", children=[html.H2(judul), html.P(deskripsi) if deskripsi else None]),
        *isi,
    ])


def panel(blok, kelas=""):
    return html.Div(blok, className=f"panel {kelas}")


def kartu(judul, deskripsi, isi, kanan=None, kelas=""):
    # Satu blok di dalam panel (nama fungsi tetap "kartu" supaya mudah dikenali).
    kepala = [html.Div([html.H3(judul), html.P(deskripsi, className="deskripsi") if deskripsi else None])]
    if kanan is not None:
        kepala.append(html.Div(kanan, className="blok-kanan"))
    return html.Div(className=f"blok {kelas}", children=[html.Div(kepala, className="blok-kepala"), *isi])


def batang_progres(label, nilai_teks, lebar_persen, warna):
    return html.Div(className="progres", children=[
        html.Div([html.Span(label), html.Span(nilai_teks, className="progres-nilai")], className="progres-label"),
        jalur(lebar_persen, warna),
    ])


def legenda(baris):
    # baris: daftar (warna, label); legenda sebaris untuk grafik garis
    return html.Div(className="legenda", children=[
        html.Span(className="legenda-item", children=[html.Span(className="titik", style={"background": w}), label])
        for w, label in baris
    ])


def legenda_porsi(baris):
    # baris: daftar (warna, label, nilai_teks, persen_teks); kolom nilai dan persen dibuat sejajar.
    return html.Div(className="porsi", children=[
        html.Div(className="porsi-baris", children=[
            html.Span(className="titik", style={"background": warna}),
            html.Span(label, className="porsi-label"),
            html.Span(nilai, className="porsi-nilai"),
            html.Span(persen_teks, className="porsi-persen"),
        ]) for warna, label, nilai, persen_teks in baris
    ])


def ubin(judul, nilai, ket=None):
    return html.Div(className="ubin", children=[
        html.Div(judul, className="ubin-judul"), html.Div(nilai, className="ubin-nilai"),
        html.Div(ket, className="ubin-ket") if ket else None])


def kosong(pesan):
    return html.Div(pesan, className="kosong")


# ---------- gaya grafik ----------
def rapikan(fig, tinggi=320):
    fig.update_layout(
        height=tinggi,
        margin=dict(l=4, r=4, t=8, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=11.5, color=WARNA_TEKS),
        hoverlabel=dict(bgcolor="white", bordercolor=WARNA_GRID, font=dict(color=WARNA_TEKS, family=FONT)),
        showlegend=False,
        separators=",.",            # koma untuk desimal, titik untuk ribuan
    )
    fig.update_xaxes(showgrid=False, linecolor=WARNA_GRID, tickfont=dict(color=WARNA_REDUP, size=10.5))
    fig.update_yaxes(gridcolor=WARNA_GRID, zeroline=False, tickfont=dict(color=WARNA_REDUP, size=10.5))
    return fig


def donat(label, nilai, warna, teks_hover, teks_tengah, tinggi=176):
    # Angka tidak ditulis di irisan karena sudah ada di legenda; bagian tengah berisi total.
    fig = go.Figure(go.Pie(
        labels=label, values=nilai, hole=0.72, sort=False, direction="clockwise",
        marker=dict(colors=warna, line=dict(color="white", width=2)),
        textinfo="none", customdata=teks_hover,
        hovertemplate="<b>%{label}</b><br>%{customdata}<br>%{percent:.1%} dari total<extra></extra>",
    ))
    fig.add_annotation(text=f"<span style='font-size:11px;color:{WARNA_REDUP}'>Total</span><br>"
                            f"<span style='font-size:15px'>{teks_tengah}</span>",
                       showarrow=False, x=0.5, y=0.5, font=dict(color=WARNA_TEKS, family=FONT))
    fig = rapikan(fig, tinggi=tinggi)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    return fig


def grafik_hero(label, nilai, teks, jumlah_sorot=1, tinggi=176):
    # Batang bulanan di panel utama (latar hijau). Kuning hanya dipakai untuk batang prediksi (jumlah_sorot).
    batas = len(nilai) - jumlah_sorot
    warna = ["rgba(243,244,239,0.30)"] * batas + [WARNA_PADI] * jumlah_sorot
    fig = go.Figure(go.Bar(
        x=label, y=nilai, marker=dict(color=warna, cornerradius=3), customdata=teks,
        hovertemplate="%{x}<br><b>%{customdata}</b><extra></extra>",
    ))
    fig.update_layout(height=tinggi, margin=dict(l=0, r=0, t=6, b=0), bargap=0.32,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                      font=dict(family=FONT), separators=",.",
                      hoverlabel=dict(bgcolor="white", bordercolor=WARNA_GRID, font=dict(color=WARNA_TEKS, family=FONT)))
    # Label sumbu: nama bulan saja, tahun ditulis di bulan pertama dan setiap Januari.
    langkah = max(1, -(-len(label) // 12))
    pendek = [l if i == 0 or l.startswith("Jan") else l.split()[0] for i, l in enumerate(label)]
    fig.update_xaxes(showgrid=False, showline=False, tickangle=0, tickfont=dict(color="rgba(243,244,239,0.62)", size=10.5),
                     tickvals=label[::langkah], ticktext=pendek[::langkah])
    fig.update_yaxes(visible=False)
    return dcc.Graph(figure=fig, config={"displayModeBar": False}, className="hero-grafik")


def panel_utama(judul, nilai, kalimat, info, grafik):
    # Panel pembuka halaman: satu angka terpenting dan grafik bulanannya, berlatar hijau daun.
    return html.Div(className="utama", children=[
        html.Div(className="utama-kiri", children=[
            html.Div(judul, className="utama-judul"),
            html.Div(nilai, className="utama-nilai"),
            html.P(kalimat, className="utama-kalimat"),
            html.Dl(className="utama-info", children=[
                html.Div([html.Dt(j), html.Dd(v)]) for j, v in info]),
        ]),
        html.Div(grafik, className="utama-kanan"),
    ])


GAYA_TABEL = dict(
    style_as_list_view=True,
    style_table={"overflowX": "auto"},
    style_header={"backgroundColor": "white", "color": WARNA_REDUP, "fontWeight": "500", "fontSize": "12px",
                  "border": "none", "borderBottom": f"1px solid {WARNA_GRID}", "padding": "10px 10px"},
    style_cell={"fontFamily": FONT, "fontSize": "13px", "padding": "11px 10px", "color": WARNA_TEKS,
                "border": "none", "borderBottom": "1px solid #f0f1ec", "textAlign": "left",
                "whiteSpace": "normal", "height": "auto", "minWidth": "80px"},
)
