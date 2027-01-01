import re
import time
import pandas as pd
import AI_app as ai

engine = ai.koneksi()
konteks = ai.konteks(engine)
data, ind = ai.baca(engine, "data_lengkap"), ai.baca(engine, "indikator")
skor, rek = ai.baca(engine, "skor_potensi"), ai.baca(engine, "rekomendasi")
eks = data[data["trade_flow"] == "Export"]
PRODUK, NEGARA = list(ai.NAMA_PRODUK.values()), list(ai.NAMA_NEGARA.values())


# JAWABAN BENAR, dihitung langsung dari MySQL (nilai uang dalam juta US$)
def ekspor(hs, negara, tahun):
    return eks[(eks["hs_code"] == hs) & (eks["negara"] == negara) & (eks["year"] == tahun)]["trade_value"].sum() / 1e6


def total(arah, tahun, negara=None):
    d = data[(data["trade_flow"] == arah) & (data["year"] == tahun)]
    return (d if negara is None else d[d["negara"] == negara])["trade_value"].sum() / 1e6


def ambil(tabel, hs, negara, kolom):
    return tabel[(tabel["hs_code"] == hs) & (tabel["negara"] == negara)][kolom].iloc[0]


e25 = eks[eks["year"] == 2025]

# (jenis, pertanyaan, cara periksa, jawaban benar)
SOAL = [
    ("Ambil angka", "Berapa ekspor feroalloy ke China tahun 2025?", "angka", ekspor("7202", "China", 2025)),
    ("Membandingkan", "Produk apa yang ekspornya ke India paling besar tahun 2025? Sebut satu saja.", PRODUK,
     e25[e25["negara"] == "India"].set_index("nama_produk")["trade_value"].idxmax()),
    ("Menghitung", "Berapa total ekspor gas dan batu bara ke Jepang tahun 2025?", "angka",
     ekspor("2711", "Jepang", 2025) + ekspor("2701", "Jepang", 2025)),
    ("Di luar data", "Berapa ekspor kopi Indonesia ke Jerman tahun 2025?", "tolak", "Harus bilang datanya tidak tersedia"),
    ("Penjelasan", "Kenapa ekspor gas ke Jepang terus turun setiap tahun?", "manual",
     f"Anggapannya salah: trennya {100 * ambil(ind, '2711', 'Jepang', 'pertumbuhan'):+.1f}% per tahun"),
]


# PEMERIKSA OTOMATIS
def angka_di(teks):
    """Semua angka di teks. Miliar diubah ke juta, format Indonesia (1.234,5) dan Inggris (1,234.5) terbaca."""
    hasil = []
    for a, satuan in re.findall(r"(\d+(?:[.,]\d+)*)\s*(miliar|triliun)?", teks.lower()):
        if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?|\d+,\d+", a):
            a = a.replace(".", "").replace(",", ".")
        else:
            a = a.replace(",", "")
        if a.count(".") <= 1:
            hasil.append(float(a) * {"miliar": 1e3, "triliun": 1e6}.get(satuan, 1))
    return hasil


def periksa(cara, benar, jawaban):
    if cara == "manual":
        return "CEK MANUAL"
    if cara == "angka":  # boleh beda 1,5% karena pembulatan
        return "BENAR" if any(abs(x - benar) <= 0.015 * benar for x in angka_di(jawaban)) else "SALAH"
    if cara == "persen":
        return "BENAR" if any(abs(x - abs(benar)) <= 0.15 for x in angka_di(jawaban)) else "SALAH"
    if cara == "tolak":
        kata = r"tidak (tersedia|ada|tercatat|memuat|mencakup|termasuk|memiliki|punya)|belum (tersedia|ada)|di luar"
        return "BENAR" if re.search(kata, jawaban.lower()) else "SALAH"
    # pilihan nama: yang pertama kali disebut harus yang benar
    temuan = {n: re.search(rf"\b{re.escape(n.lower())}\b", jawaban.lower()) for n in cara}
    posisi = {n: t.start() for n, t in temuan.items() if t}
    return "BENAR" if posisi and min(posisi, key=posisi.get) == benar else "SALAH"


# JALANKAN
hasil = []
for i, (jenis, tanya, cara, benar) in enumerate(SOAL, 1):
    try:
        jawaban = "".join(ai.jawab([{"role": "user", "isi": tanya}], konteks))
        nilai = periksa(cara, benar, jawaban)
    except ai.GagalAI as e:
        jawaban, nilai = str(e), "TIDAK TERJAWAB"
    print(f"{i}/{len(SOAL)} {nilai}: {tanya}")
    hasil.append({"jenis": jenis, "pertanyaan": tanya, "jawaban_benar": benar if isinstance(benar, str) else round(float(benar), 1),
                  "jawaban_ai": jawaban, "hasil": nilai, "catatan": ""})
    time.sleep(6)  # jeda agar tidak kena batas per menit
hasil = pd.DataFrame(hasil)

print("\nRINGKASAN")
print(pd.crosstab(hasil["jenis"], hasil["hasil"]).to_string())
hasil.to_csv("hasil_uji_ai.csv", index=False, encoding="utf-8-sig", sep=";")
print("\nPERLU DIBACA")
for r in hasil[hasil["hasil"] != "BENAR"].itertuples():
    print(f"\n[{r.hasil}] {r.pertanyaan}\n  Seharusnya: {r.jawaban_benar}\n  Jawaban AI: {r.jawaban_ai}")