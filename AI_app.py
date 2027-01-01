"""Data dan AI untuk dashboard: angka dihitung dari MySQL, AI hanya menjelaskan."""
import os

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from sqlalchemy import URL, create_engine

load_dotenv(override=True)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
NAMA_PRODUK = {
    "0306": "Udang dan krustasea", "1511": "Minyak sawit", "1513": "Minyak kelapa dan inti sawit",
    "1517": "Margarin", "1605": "Krustasea olahan", "2603": "Bijih tembaga", "2701": "Batu bara",
    "2702": "Lignit", "2711": "Gas", "2905": "Alkohol industri", "3823": "Asam lemak industri",
    "4001": "Karet alam", "4011": "Ban", "4412": "Kayu lapis", "4702": "Pulp larut",
    "4703": "Pulp kayu kimia", "6110": "Sweter dan kaus rajut", "6403": "Sepatu kulit",
    "6404": "Sepatu tekstil", "7112": "Limbah logam mulia", "7202": "Feroalloy",
    "7218": "Baja nirkarat setengah jadi", "7219": "Baja nirkarat lembaran", "7501": "Nikel matte",
    "8001": "Timah", "8443": "Mesin cetak", "8517": "Telepon dan perangkat jaringan",
    "8543": "Mesin listrik lainnya", "8544": "Kabel", "9403": "Furnitur"}
NAMA_NEGARA = {"China": "China", "USA": "Amerika Serikat", "Japan": "Jepang",
               "India": "India", "Rep. of Korea": "Korea Selatan"}

ATURAN = """Kamu asisten analisis perdagangan Indonesia untuk pimpinan Kementerian Luar Negeri.
Jawab dalam bahasa Indonesia yang sederhana, langsung ke inti, maksimal sekitar 150 kata.

Aturan:
1. Pakai hanya angka di DATA. Salin apa adanya dan sebut satuannya. Jangan mengarang angka.
2. Kalau yang ditanyakan tidak ada di DATA, katakan datanya tidak tersedia.
3. Data kosong berarti tidak tercatat, bukan nol.
4. DATA tidak memuat penyebab. Kalau menyebut kemungkinan penyebab dari pengetahuan umum,
   awali dengan "Kemungkinan" dan katakan itu tidak berasal dari data ini.
5. Saat menjelaskan rekomendasi, sebut alasan, tingkat keyakinan, dan kelemahannya.
6. Kalau pertanyaannya di luar perdagangan ini, tolak dengan sopan dalam satu kalimat.
7. Kalau pertanyaan menyatakan sesuatu yang bertentangan dengan DATA (misalnya "kenapa turun" padahal naik),
   koreksi di kalimat pertama dan jangan menjelaskan penyebab dari hal yang tidak terjadi.
8. Kalau angkanya tidak tertulis tetapi bisa dihitung dari DATA, hitunglah dan tunjukkan angka asalnya.
   Jangan menyebut datanya tidak tersedia."""

METODE = """Cakupan: ekspor dan impor Indonesia dengan 5 negara untuk 30 produk HS 4 digit, 2020-2025.
Ini bukan seluruh perdagangan Indonesia. Sumber: UN Comtrade. Ekspor umumnya dinilai FOB, impor CIF.
Nilai dalam dolar, jadi kenaikan bisa berasal dari harga, bukan jumlah barang.
Skor 0-100 = nilai ekspor 35%, pertumbuhan 30%, konsistensi 25%, kelengkapan data 10% (peringkat persentil).
Saringan skor: rata-rata ekspor minimal US$10 juta, data minimal 5 dari 6 tahun, dan ekspor tahun terakhir
minimal 50% dari rata-rata 3 tahun terakhir.
Rekomendasi: urut skor tertinggi, volatilitas maksimal 0,5, maksimal 2 produk per negara, 6 teratas.
Bijih tembaga (2603) dikeluarkan karena ekspor konsentrat tembaga dilarang sejak 1 Januari 2025.
Volatilitas: makin kecil makin stabil. Keyakinan: Tinggi = bertahan tanpa data tahun terakhir dan di 4 uji
hapus indikator; Sedang = memenuhi salah satunya; Rendah = tidak memenuhi keduanya."""


class GagalAI(Exception):
    """Pesan kesalahan yang aman ditampilkan ke pengguna."""


def koneksi():
    return create_engine(URL.create(
        "mysql+pymysql", username=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"], host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")), database="ekspor_indonesia"))


def baca(engine, nama):
    """Baca satu tabel dan tambahkan nama negara dan produk dalam bahasa Indonesia."""
    t = pd.read_sql(f"SELECT * FROM {nama}", engine)
    if "partner" in t:
        t["negara"] = t["partner"].map(NAMA_NEGARA).fillna(t["partner"])
    if "produk_label" in t:
        asli = t["produk_label"].fillna("").str.split(r"[;,]").str[0].str[:38]
        t["nama_produk"] = t["hs_code"].map(NAMA_PRODUK).fillna(asli)
        t["produk"] = t["hs_code"] + " " + t["nama_produk"]
    return t


def _angka(x, desimal=1):
    return "" if pd.isna(x) else f"{x:,.{desimal}f}".translate(str.maketrans(",.", ".,"))


def _tabel(t):
    return "\n".join(["|".join(map(str, t.columns))] + ["|".join(map(str, b)) for b in t.itertuples(index=False)])


def konteks(engine):
    """Ringkas semua hasil analisis menjadi teks. Semua penjumlahan dilakukan di sini, bukan oleh AI."""
    data = baca(engine, "data_lengkap")
    kunci = ["partner", "hs_code"]
    akhir = int(data["year"].max())

    # Total per negara dan tahun
    semua = data.assign(negara="Total 5 negara")
    total = (pd.concat([data, semua]).pivot_table(index=["negara", "year"], columns="trade_flow",
                                                  values="trade_value", aggfunc="sum") / 1e9).reset_index()
    total["Neraca"] = total["Export"] - total["Import"]
    total["ubah"] = 100 * total.groupby("negara")["Export"].pct_change()
    total = pd.DataFrame({"negara": total["negara"], "tahun": total["year"],
                          "ekspor": total["Export"].map(_angka), "impor": total["Import"].map(_angka),
                          "neraca": total["Neraca"].map(_angka),
                          "perubahan ekspor % dari tahun sebelumnya": total["ubah"].map(_angka)})

    # Satu baris per pasangan produk-negara
    ekspor = data[data["trade_flow"] == "Export"].pivot(index=kunci, columns="year", values="trade_value") / 1e6
    impor = data[(data["trade_flow"] == "Import") & (data["year"] == akhir)].set_index(kunci)["trade_value"] / 1e6
    p = baca(engine, "indikator").set_index(kunci)
    skor = baca(engine, "skor_potensi").set_index(kunci)
    p["peringkat"], p["skor"] = skor["peringkat"], skor["skor"]
    p["kelompok"] = baca(engine, "hasil_cluster").set_index(kunci)["nama_cluster"]
    rek = baca(engine, "rekomendasi").set_index(kunci)
    p["keyakinan"] = rek["keyakinan"]
    terakhir = ekspor[akhir].reindex(p.index)
    gugur = (np.where(~(p["nilai_ekspor"] >= 10e6), "nilai kecil; ", "").astype(object)
             + np.where(p["kelengkapan"] < 0.83, "data kurang; ", "").astype(object)
             + np.where(~(terakhir >= 0.5 * p["nilai_ekspor"] / 1e6), f"ekspor {akhir} anjlok/kosong; ", "").astype(object))
    pasangan = pd.DataFrame({
        "kode": p.index.get_level_values("hs_code"), "produk": p["nama_produk"], "negara": p["negara"],
        **{f"ekspor {t}": ekspor[t].reindex(p.index).map(_angka) for t in ekspor.columns},
        f"impor {akhir}": impor.reindex(p.index).map(_angka),
        "rata-rata ekspor": (p["nilai_ekspor"] / 1e6).map(_angka),
        "tumbuh %/tahun": (100 * p["pertumbuhan"]).map(_angka),
        "volatilitas": p["volatilitas"].map(lambda x: _angka(x, 2)),
        "% periode naik": (100 * p["porsi_tahun_naik"]).map(lambda x: _angka(x, 0)),
        "peringkat skor": p["peringkat"].map(lambda x: _angka(x, 0)), "skor": p["skor"].map(_angka),
        "gugur karena": np.where(p["peringkat"].isna(), gugur, ""),
        "kelompok pasar": p["kelompok"].fillna(""), "rekomendasi": p["keyakinan"].fillna("tidak")})
    pasangan = pasangan.assign(urut=p["peringkat"]).sort_values("urut").drop(columns="urut")

    uji = baca(engine, "uji_skenario")[["skenario", "tetap", "keluar", "masuk"]]
    tahan = pd.DataFrame({
        "kode": rek.index.get_level_values("hs_code"), "negara": rek["negara"], "keyakinan": rek["keyakinan"],
        f"bertahan tanpa {akhir}": np.where(rek["tahan_tanpa_tahun_akhir"].astype(bool), "ya", "tidak"),
        "bertahan dari 4 uji hapus indikator": rek["tahan_hapus_indikator"]})
    
    k, ev = baca(engine, "hasil_cluster"), baca(engine, "evaluasi_cluster")
    jumlah = k["cluster"].nunique()
    pakai = ev[ev["k"] == jumlah].iloc[0]
    profil = k.groupby("nama_cluster").agg(
        jumlah=("hs_code", "size"), nilai=("nilai_ekspor", "median"), tumbuh=("pertumbuhan", "median"),
        volatilitas=("volatilitas", "median")).reset_index()
    profil = pd.DataFrame({
        "kelompok": profil["nama_cluster"], "jumlah pasangan": profil["jumlah"],
        "median ekspor (juta US$)": (profil["nilai"] / 1e6).map(_angka),
        "median tumbuh %/tahun": (100 * profil["tumbuh"]).map(_angka),
        "median volatilitas": profil["volatilitas"].map(lambda x: _angka(x, 2))})
    ujik = pd.DataFrame({"K": ev["k"], "silhouette": ev["silhouette"].map(lambda x: _angka(x, 2)),
                         "stabilitas": ev["stabilitas"].map(lambda x: _angka(x, 2))})
    cluster = f"""Algoritma {pakai.get("algoritma", "K-Means")}, {jumlah} kelompok dari {len(k)} pasangan yang datanya cukup.
Fitur: nilai ekspor, pertumbuhan, volatilitas. Skor dan negara tidak ikut dipakai.
Dipilih dari 90 kombinasi (3 algoritma, K 2-6, peredaman nilai ekstrem, skala). Syarat: K minimal 3, tiap
kelompok minimal 5 pasangan, stabilitas minimal 0,6; lalu silhouette terbaik, dan kalau hampir sama yang paling stabil.
K = 2 tidak dipakai karena terlalu umum untuk menyusun strategi.
Silhouette mendekati 1 = kelompok terpisah jelas. Stabilitas mendekati 1 = hasil sama saat sebagian data dibuang.
Nama kelompok memakai nilai tengah, jadi anggotanya bisa berbeda dari namanya.
Clustering hanya mengelompokkan pasangan yang mirip, tidak meramal dan tidak menentukan rekomendasi.
{_tabel(profil)}

Perbandingan jumlah kelompok (K):
{_tabel(ujik)}"""
    bagian = [("METODE DAN BATASAN", METODE + f"\nPasangan yang mendapat skor: {len(skor)} dari {len(p)}."),
              ("TOTAL 30 PRODUK (miliar US$)", _tabel(total)),
              ("PASANGAN PRODUK-NEGARA (ekspor dan impor dalam juta US$)", _tabel(pasangan)),
              ("CLUSTERING (machine learning)", cluster),
              ("KETAHANAN REKOMENDASI", _tabel(tahan)),
              ("UJI SKENARIO (tetap = rekomendasi yang tidak berubah)", _tabel(uji))]
    return "\n\n".join(f"## {judul}\n{isi}" for judul, isi in bagian)


def jawab(riwayat, data):
    """Kirim percakapan dan data ke Gemini. Kalau model utama macet, pindah ke model cadangan."""
    kunci = os.getenv("GEMINI_API_KEY")
    if not kunci:
        raise GagalAI("GEMINI_API_KEY belum ada di file .env.")
    isi = [types.Content(role="user" if m["role"] == "user" else "model",
                         parts=[types.Part(text=m["isi"])]) for m in riwayat[-9:]]
    pengaturan = types.GenerateContentConfig(
        system_instruction=f"{ATURAN}\n\nDATA\n{data}",
        thinking_config=types.ThinkingConfig(thinking_level="low"))  # lebih cepat dan hemat token
    klien = genai.Client(api_key=kunci, http_options=types.HttpOptions(timeout=40_000))
    pesan = "AI tidak memberi jawaban. Coba ubah pertanyaannya."
    for model in dict.fromkeys([MODEL, "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.1-flash-lite"]):
        ada, u = False, None
        try:
            for potongan in klien.models.generate_content_stream(
                    model=model, contents=isi, config=pengaturan):
                u = potongan.usage_metadata or u
                if potongan.text:
                    ada = True
                    yield potongan.text
        except errors.APIError as e:
            print(f"[AI] {model}: kesalahan {e.code}")
            pesan = {400: "Permintaan ditolak. Biasanya karena API key salah.",
                     401: "API key tidak dikenali.", 403: "API key tidak punya izin.",
                     404: f"Model {model} tidak tersedia. Ganti GEMINI_MODEL di .env.",
                     429: "Kuota gratis sedang habis. Tunggu sebentar, lalu coba lagi.",
                     503: "Server Gemini sedang penuh. Coba lagi sebentar."
                     }.get(e.code, f"Gemini mengembalikan kesalahan {e.code}.")
            if e.code in (400, 401, 403):
                break  # masalah key, ganti model tidak akan membantu
        except Exception as e:
            print(f"[AI] {model}: {type(e).__name__}")
            pesan = ("Gemini terlalu lama menjawab. Coba lagi sebentar." if "Timeout" in type(e).__name__
                     else f"Tidak bisa menghubungi Gemini ({type(e).__name__}). Cek koneksi internet.")
        if ada:
            if u:
                print(f"[AI] {model}: token masuk {u.prompt_token_count}, keluar {u.candidates_token_count}")
            return
    raise GagalAI(pesan)