# Trade Analytics Pipeline

Menentukan produk dan negara prioritas untuk pengembangan ekspor Indonesia, dari pengambilan data sampai dashboard dan chatbot AI.

**Cakupan:** 30 produk HS 4 digit, 5 negara (China, Jepang, India, Amerika Serikat, Korea Selatan), 2020–2025.
**Sumber:** API UN Comtrade.

## Alur

| File | Fungsi |
|---|---|
| `1_penarikan_data.ipynb` | Percobaan awal API, tidak dipakai di hasil akhir |
| `2_pemilihan_data.ipynb` | Memilih 30 produk dengan ekspor terbesar, maksimal 3 per bab HS |
| `3_akuisisi_data.ipynb` | Mengambil data ke MySQL, dengan log dan anti-duplikat |
| `4_preprocessing_data.ipynb` | Mengecek kualitas data dan menghitung indikator |
| `5_potensi_data.ipynb` | Menghitung skor potensi ekspor |
| `6_clustering.ipynb` | Clustering, tuning, dan uji tiga skenario |
| `dashboard_app.py` | Dashboard Streamlit dan halaman Tanya AI |
| `AI_app.py` | Menyiapkan data untuk AI dan menghubungi Gemini |
| `AI_uji.py` | Membandingkan jawaban AI dengan hitungan database |
| `jalankan_semua.py` | Menjalankan notebook 3–6, lalu membuka dashboard |
| `siapkan_github.py` | Mengekspor dataset dan skema, serta memeriksa kebocoran key |

Dataset ada di `data/mentah` dan `data/olahan`. Skema database ada di `skema_database.sql`.

## Cara menjalankan

1. Siapkan Python 3.13 dan MySQL 8, lalu nyalakan MySQL.
2. `pip install -r requirements.txt`
3. Salin `.env.example` menjadi `.env`, lalu isi key [UN Comtrade](https://comtradedeveloper.un.org), key [Gemini](https://aistudio.google.com), dan akses MySQL.
4. `python jalankan_semua.py`

Kalau data sudah ada di MySQL: `python jalankan_semua.py --mulai 4`

## Metode

- **Anti-duplikat:** kunci unik (reporter, partner, HS, tahun, arah) dengan upsert.
- **Kegagalan sebagian:** dicoba 3 kali, dicatat di `log_akuisisi`, dan hanya yang belum sukses yang diambil ulang.
- **Skor potensi:** nilai ekspor 35%, pertumbuhan 30%, konsistensi 25%, kelengkapan 10%.
- **Clustering:** K-Means, Hierarchical, dan Gaussian Mixture dibandingkan lewat 90 kombinasi.
- **Chatbot:** angka dihitung Python dari MySQL, AI hanya menjelaskan.

## Keterbatasan

- Data mencatat nilai dolar, bukan jumlah barang, jadi kenaikan bisa berasal dari harga.
- Deret waktunya hanya enam tahun.
- Bobot skor dan batas saringan adalah pilihan penulis.
- Jawaban AI bisa salah dan baru diuji dengan lima pertanyaan.

## Penggunaan AI

| Alat | Tujuan | Bagian yang dibantu | Verifikasi | Perubahan |
|---|---|---|---|---|
| Claude | Menyusun script akuisisi | Notebook 2 dan 3 | Mengecek jumlah baris, log, dan duplikat | Daftar 30 produk usulan AI diganti dengan hasil seleksi dari data |
| Claude | Menyusun analisis | Notebook 4, 5, dan 6 | Memeriksa titik anomali di grafik cluster (HS 8543 ke Jepang) dan data tahunannya | Menambah perbandingan algoritma dan tuning, memperjelas nama kelompok |
| Claude | Membuat dashboard | `dashboard_app.py` | Mencocokkan angka dengan output notebook | Halaman Rekomendasi dirancang ulang, alasan perubahan skenario ditambahkan |
| Claude | Membuat chatbot dan pengujiannya | `AI_app.py`, `AI_uji.py` | Tiga kali uji terhadap hitungan database | Aturan AI diperbaiki dua kali setelah ditemukan jawaban yang salah |
| Gemini | Menjawab pertanyaan pengguna | Halaman Tanya AI | Dibandingkan dengan hitungan database | – |
