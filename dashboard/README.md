# TakarTani

**Predictive Analytics, Optimized Growth.** Dashboard analitik penjualan dan prediksi stok untuk toko pertanian multikanal, dibuat dengan Dash.

## TakarTani dan dashboard SuburOnline

TakarTani **berbeda** dengan dashboard di aplikasi SuburOnline.

| | Dashboard SuburOnline | TakarTani |
| --- | --- | --- |
| Tujuan | Bagian dari aplikasi capstone SuburOnline | Dibuat untuk pengajuan HKI |
| Tempat dibuat | Langsung di frontend aplikasi, supaya tampilannya lebih *seamless* dan menyatu dengan halaman lain | Aplikasi Dash terpisah (folder ini) |
| Perhitungan dan data | Masih dalam pemantauan learning path Data Science | Mengikuti notebook di repo ini |
| Model prediksi | Model terpilih dari deep learning | Model terpilih di `notebooks/eksplorasi/modeling_cross_validation.ipynb`, yang pemodelannya memakai time series cross validation |

Karena model prediksinya berbeda, angka prediksi, kinerja model, dan rencana pemesanan di TakarTani tidak sama dengan yang tampil di dashboard SuburOnline.

Dashboard web untuk toko pertanian multikanal (offline, Shopee, Tokopedia, TikTok Shop). Isinya dua halaman:

| Halaman | Isi |
| --- | --- |
| **Dashboard** (`/`) | Penjualan 12 bulan terakhir dan prediksi bulan depan, ringkasan bulan terakhir (omzet, unit, transaksi, margin), prediksi per produk dan per kategori, kinerja model, rencana pemesanan ke supplier |
| **Sales Analytics** (`/sales-analytics`) | Filter periode (minimal 3 bulan), 4 KPI dibanding periode sebelumnya, tren omzet atau unit per kanal, proporsi dan margin per kanal dan kategori, performa marketplace, produk yang sering diklik tetapi jarang dibeli, peringkat produk, export Excel |

Semua data adalah **data dummy**. Angka dihitung dengan aturan yang sama dengan notebook di folder `notebooks/`:
- penjualan, margin, dan marketplace dari `01_data_wrangling.ipynb` dan `02_eda.ipynb` (`data/processed/`);
- prediksi Nov 2026, kinerja model, dan rencana pemesanan dari `eksplorasi/modeling_cross_validation.ipynb` (`data/interim/forecasts_cv.csv`, `model_runs_cv.csv`, `rencana_pesanan_cv.csv`). Model yang dipakai adalah model terpilih dengan time series cross validation empat lipatan, yaitu **CatBoost** (WAPE 0,258 di data uji Agu–Okt 2026).

Dashboard hanya membaca hasil yang sudah jadi. Model tidak dijalankan di server.

## Isi folder

| File | Isi |
| --- | --- |
| `app.py` | Titik masuk aplikasi, navigasi, dan pengaturan halaman |
| `halaman_dashboard.py` | Halaman Dashboard |
| `halaman_sales.py` | Halaman Sales Analytics dan export Excel |
| `hitung.py` | Rumus setiap section Sales Analytics |
| `sumber_data.py` | Memuat CSV di `data/` dan menghitung laba per baris penjualan |
| `komponen.py` | Format angka, kartu, badge, dan gaya grafik |
| `assets/style.css` | Tampilan (dimuat otomatis oleh Dash) |
| `siapkan_data.py` | Menyalin kolom yang dibutuhkan dari `../data/processed/` dan `../data/interim/*_cv.csv` ke `data/` |
| `data/` | CSV yang dibaca dashboard (ikut ke GitHub supaya bisa dibaca saat deploy) |
| `requirements.txt` | Library yang dibutuhkan |

## Menjalankan di laptop

Semua perintah dijalankan dari dalam folder `dashboard`.

```powershell
py -3.12 -m venv venv
.\venv\Scripts\activate          # Git Bash: source venv/Scripts/activate
pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:8050`.

## Memperbarui data

Jika notebook `01_data_wrangling`, `02_eda`, atau `eksplorasi/modeling_cross_validation` dijalankan ulang, salin ulang datanya lalu commit isi folder `data/`:

```powershell
python siapkan_data.py
```

Skrip ini hanya menyalin kolom yang dibutuhkan. Data mentah dan data olahan lengkap tidak ikut. Folder `data/interim/` tidak ikut ke GitHub, jadi `siapkan_data.py` dijalankan di laptop setelah notebook cross validation dijalankan.

## Deploy ke Render

1. Push repo ke GitHub, termasuk folder `dashboard/data/`.
2. Di [render.com](https://render.com), pilih **New → Web Service**, lalu hubungkan repo ini.
3. Isi pengaturan:

   | Pengaturan | Nilai |
   | --- | --- |
   | Root Directory | `dashboard` |
   | Runtime | Python |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `gunicorn app:server` |
   | Instance Type | Free |

4. Klik **Create Web Service**. Setelah build selesai, alamatnya berbentuk `https://<nama-service>.onrender.com`.

Versi Python ditetapkan lewat file `.python-version` (3.12). Jika Render memakai versi lain, tambahkan Environment Variable `PYTHON_VERSION` dengan nilai versi 3.12 yang lengkap, misalnya `3.12.8`.

Catatan paket gratis Render: layanan dimatikan setelah 15 menit tanpa pengunjung dan butuh sekitar satu menit untuk menyala lagi. Buka alamatnya sebentar sebelum demo.
