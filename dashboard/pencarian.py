# Pencarian produk untuk kotak "Cari produk atau SKU" di Prediksi per produk (Dashboard)
# dan Peringkat produk (Sales Analytics).
# Cara kerja dan pemilihan pengaturannya ada di notebooks/eksplorasi/pencarian_produk_tfidf.ipynb:
# - dokumen = nama produk + kode SKU, dinormalisasi (huruf kecil, tanda baca jadi spasi)
# - token = potongan karakter 2 sampai 4 huruf, dibobot TF-IDF, dibandingkan dengan cosine similarity
# - hasil = produk dengan skor >= BATAS_SKOR, ditambah produk yang nama/SKU-nya memuat teks kueri
#   (supaya kueri yang baru diketik sebagian, misalnya "gan", tetap menemukan Gandasil)
# - semua hasil diurutkan dari skor TF-IDF tertinggi

import re

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

import sumber_data

BATAS_SKOR = 0.40      # batas dengan F1 tertinggi di notebook
_indeks = None         # dibuat sekali saat pencarian pertama dipakai


def normalisasi(teks):
    return re.sub(r"[^a-z0-9]+", " ", str(teks).lower()).strip()


def _siapkan_indeks():
    global _indeks
    if _indeks is None:
        produk = sumber_data.ambil().products
        produk = produk[produk["is_sellable"]].reset_index(drop=True)
        vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
        matriks = vectorizer.fit_transform((produk["nama"] + " " + produk["sku"]).map(normalisasi))
        _indeks = (vectorizer, matriks, produk)
    return _indeks


def cari(kueri):
    """Mengembalikan skor relevansi per SKU yang cocok, urut dari yang paling relevan."""
    vectorizer, matriks, produk = _siapkan_indeks()
    skor = pd.Series((matriks @ vectorizer.transform([normalisasi(kueri)]).T).toarray().ravel(),
                     index=produk["sku"].to_numpy())
    teks = str(kueri).strip().lower()
    memuat = (produk["nama"].str.lower().str.contains(teks, regex=False)
              | produk["sku"].str.lower().str.contains(teks, regex=False)).to_numpy()
    hasil = skor[(skor >= BATAS_SKOR).to_numpy() | memuat]
    return hasil.sort_values(ascending=False, kind="stable")
