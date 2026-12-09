# TakarTani: Dashboard dan Sales Analytics untuk toko pertanian multikanal,
# dengan tampilan yang lebih tenang: satu warna utama, panel berkelompok, dan tipografi yang jelas.
#
# Jalankan di laptop (dari dalam folder dashboard):
#     python app.py
# lalu buka http://127.0.0.1:8050
#
# Di server (Render) aplikasi dijalankan dengan gunicorn lewat variabel `server`.

from dash import Dash, Input, Output, dcc, html

import halaman_dashboard
import halaman_sales
import sumber_data
from halaman_sales import label_bulan

app = Dash(
    __name__,
    title="TakarTani: Predictive Analytics, Optimized Growth",
    suppress_callback_exceptions=True,
)
server = app.server

HALAMAN = {
    "/": ("Dashboard", halaman_dashboard.layout),
    "/sales-analytics": ("Sales Analytics", halaman_sales.layout),
}


def bar_atas(path):
    d = sumber_data.ambil()
    lengkap = d.data_status["data_complete_until"].min()
    return html.Header(className="bar-atas", children=[
        html.Div(className="merek", children=[
            html.Span(className="merek-tanda"),
            html.Div(className="merek-teks", children=[
                html.Span("TakarTani", className="merek-nama"),
                html.Span("Predictive Analytics, Optimized Growth", className="merek-tagline"),
            ]),
        ]),
        html.Nav(className="nav", children=[
            dcc.Link(nama, href=alamat, className="tautan aktif" if alamat == path else "tautan")
            for alamat, (nama, _) in HALAMAN.items()
        ]),
        html.Div(className="status-data", children=[
            html.Span(f"Data lengkap sampai {lengkap.day} {label_bulan(lengkap.to_period('M'))}"),
            html.Span("Data dummy", className="status-dummy"),
        ]),
    ])


app.layout = html.Div(className="bingkai", children=[
    dcc.Location(id="alamat"),
    html.Div(id="bar"),
    html.Main(id="isi", className="isi"),
    html.Footer("TakarTani. Semua angka berasal dari data dummy toko pertanian untuk demonstrasi.", className="kaki"),
])


@app.callback(Output("bar", "children"), Output("isi", "children"), Input("alamat", "pathname"))
def tampil_halaman(path):
    if path not in HALAMAN:
        path = "/"
    return bar_atas(path), HALAMAN[path][1]()


if __name__ == "__main__":
    app.run(debug=True)
