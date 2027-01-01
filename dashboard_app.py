from itertools import chain

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import AI_app as ai
from AI_app import NAMA_NEGARA, NAMA_PRODUK

st.set_page_config(page_title="Potensi Ekspor Indonesia", page_icon="🚢", layout="wide")
BIRU, ORANYE, ABU, TEKS = "#257de0", "#f47230", "#cfcfcf", "#666666"
WARNA_NEGARA = {"China": "#257de0", "USA": "#f47230", "Japan": "#00b894",
                "India": "#f2a600", "Rep. of Korea": "#ee7fac"}
st.markdown("""<style>
.block-container {padding-top: 2.5rem; max-width: 1280px;}
[data-testid="stMetric"] {
    background: #fff; border: 1px solid #e7e7e7; border-radius: 10px; padding: 14px 18px;}
[data-testid="stPlotlyChart"] {border: 1px solid #e7e7e7; border-radius: 10px; overflow: hidden;}
.jawaban {background: #fff; border-left: 4px solid #257de0; border-radius: 6px;
    padding: 14px 18px; margin-bottom: 1rem; font-size: 1.05rem;}
.grid3 {display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 18px; color: #191919;}
.panel {background: #fff; border: 1px solid #e7e7e7; border-radius: 12px;}
.kepala {padding: 18px 20px 14px; font-size: 17px; font-weight: 600;}
.item {border-top: 1px solid #f0f0f0; padding: 18px 20px;}
.nama {font-size: 16px; font-weight: 600;}
.kode {color: #767676; font-size: 13px; font-weight: 400; margin-left: 7px;}
.kecil {color: #666; font-size: 13.5px; font-weight: 400; line-height: 1.45;}
.duo {display: flex; gap: 28px; margin: 14px 0 12px;}
.duo b {display: block; font-size: 19px;}
.duo span {color: #767676; font-size: 12.5px;}
.duo b {color: #191919;}
.uji {padding: 22px;}
.tanya {color: #666; font-size: 14.5px; min-height: 44px; margin-bottom: 8px;}
.besar {font-size: 36px; font-weight: 700; line-height: 1.1;}
.besar small {font-size: 15px; font-weight: 400; color: #666; margin-left: 8px;}
.segmen {display: flex; gap: 6px; margin: 18px 0;}
.segmen i {flex: 1; height: 10px; border-radius: 5px; background: #e9e9e9;}
.jalur {height: 10px; border-radius: 5px; background: #e9e9e9; overflow: hidden;}
.jalur i {display: block; height: 100%; border-radius: 5px;}
.segmen i.ya, .jalur i {background: #257de0;}
.baris {display: grid; grid-template-columns: 138px 1fr 30px; gap: 10px; align-items: center;
    font-size: 14px; margin-bottom: 12px;}
#MainMenu, footer {visibility: hidden;}
</style>""", unsafe_allow_html=True)


# DATA
@st.cache_resource
def koneksi():
    return ai.koneksi()


@st.cache_data(ttl=600)
def tabel(nama):
    return ai.baca(koneksi(), nama)


def angka(x, desimal=1, tanda=""):
    """Format Indonesia: 1.234,5"""
    return f"{x:{tanda},.{desimal}f}".translate(str.maketrans(",.", ".,"))


def uang(x):
    return f"US${angka(x / 1e9)} miliar" if abs(x) >= 1e9 else f"US${angka(x / 1e6, 0)} juta"


def persen(x, tanda="+"):
    return angka(100 * x, 1, tanda) + "%"


def tabel_rapi(t):
    t = t.assign(nilai_ekspor=t["nilai_ekspor"] / 1e6, pertumbuhan=100 * t["pertumbuhan"])
    K = st.column_config
    st.dataframe(t, hide_index=True, width="stretch", height=300, column_config={
        "peringkat": "Peringkat", "negara": "Negara", "produk": "Produk",
        "skor": K.NumberColumn("Skor", format="%.1f"),
        "nilai_ekspor": K.NumberColumn("Ekspor/tahun (juta US$)", format="%.1f"),
        "pertumbuhan": K.NumberColumn("Tumbuh/tahun (%)", format="%.1f"),
        "volatilitas": K.NumberColumn("Volatilitas", format="%.2f"),
        "kelengkapan": K.NumberColumn("Kelengkapan data", format="percent")})


def kesimpulan(teks):
    st.markdown(f'<div class="jawaban">{teks}</div>', unsafe_allow_html=True)


def rapikan(fig, judul, tinggi=380, legenda=False):
    fig.update_layout(
        title={"text": judul, "font": {"size": 15, "color": "#191919"}, "x": 0.03, "xref": "container", "y": 0.96, "yanchor": "top", "yref": "container"},
        height=tinggi, margin={"l": 20, "r": 25, "t": 85 if legenda else 55, "b": 20},
        paper_bgcolor="#fff", plot_bgcolor="#fff", showlegend=legenda, separators=",.",
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
        font={"color": TEKS, "size": 12}, hoverlabel={"bgcolor": "#fff"})
    fig.update_xaxes(showgrid=False, linecolor="#c4c4c4", automargin=True)
    fig.update_yaxes(gridcolor="#eeeeee", zeroline=False, automargin=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def batang(data, x, y, judul, sorot=None, tinggi=380, hover="%{y}<br>%{x:,.1f}<extra></extra>"):
    warna = [BIRU if sorot is None or s else ABU for s in (sorot if sorot is not None else data[x])]
    fig = go.Figure(go.Bar(x=data[x], y=data[y], orientation="h", marker={"color": warna, "cornerradius": 4},
                           text=data[x].map(angka), textposition="outside",
                           cliponaxis=False, hovertemplate=hover))
    kecil, besar = min(data[x].min(), 0), max(data[x].max(), 0)
    ruang = 0.16 * (besar - kecil)  # tempat untuk label angka
    fig.update_xaxes(range=[kecil - (ruang if kecil < 0 else 0), besar + (ruang if besar > 0 else 0)],
                     showticklabels=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    rapikan(fig, judul, tinggi)


data = tabel("data_lengkap")
skor = tabel("skor_potensi")


# HALAMAN
def ringkasan():
    st.title("Ringkasan perdagangan")
    c1, c2 = st.columns([1, 3])
    tahun = c1.selectbox("Tahun", sorted(data["year"].unique(), reverse=True))
    negara = c2.multiselect("Negara", sorted(data["negara"].unique()), placeholder="Semua negara")
    d = data[data["negara"].isin(negara)] if negara else data
    total = d.pivot_table(index="year", columns="trade_flow", values="trade_value", aggfunc="sum")
    total["Neraca"] = total["Export"] - total["Import"]
    ini, lalu = total.loc[tahun], total.loc[tahun - 1] if tahun - 1 in total.index else None
    per_negara = (d[(d["year"] == tahun) & (d["trade_flow"] == "Export")]
                  .groupby("negara")["trade_value"].sum().sort_values(ascending=False))
    kesimpulan(f"Pada {tahun}, ekspor Indonesia untuk 30 produk ini bernilai <b>{uang(ini['Export'])}</b>, "
               f"dengan neraca <b>{'surplus' if ini['Neraca'] >= 0 else 'defisit'} {uang(abs(ini['Neraca']))}</b>. "
               f"Pasar terbesarnya <b>{per_negara.index[0]}</b> ({per_negara.iloc[0] / per_negara.sum():.0%}).")
    for kol, (nama, label) in zip(st.columns(3), [("Export", "Ekspor"), ("Import", "Impor"),
                                                  ("Neraca", "Neraca dagang")]):
        beda = None
        if lalu is not None:
            beda = (f"{persen(ini[nama] / lalu[nama] - 1)} dari {tahun - 1}" if nama != "Neraca"
                    else f"{angka((ini[nama] - lalu[nama]) / 1e9, 1, '+')} miliar dari {tahun - 1}")
        kol.metric(label, uang(ini[nama]), beda, delta_color="off" if nama == "Import" else "normal")
    a, b = st.columns(2)
    with a:
        fig = go.Figure([go.Bar(x=total.index, y=total[k] / 1e9, name=n, marker={"color": w, "cornerradius": 4},
                                hovertemplate="%{x}: US$%{y:,.1f} miliar<extra>" + n + "</extra>")
                         for k, n, w in [("Export", "Ekspor", BIRU), ("Import", "Impor", ORANYE)]])
        fig.update_layout(bargap=0.3, bargroupgap=0.06)
        rapikan(fig, "Ekspor dan impor (miliar US$)", legenda=True)
    with b:
        batang((per_negara / 1e9).rename("nilai").reset_index(), "nilai", "negara",
               f"Ekspor per negara, {tahun} (miliar US$)")
    st.caption("Cakupan: 5 negara dan 30 produk HS 4 digit, bukan seluruh perdagangan Indonesia. "
               "Ekspor umumnya dinilai FOB dan impor CIF. Sumber: UN Comtrade.")


def tren():
    st.title("Tren ekspor")
    eks = data[data["trade_flow"] == "Export"]
    c1, c2 = st.columns(2)
    produk = c1.selectbox("Produk", ["Semua produk"] + sorted(eks["produk"].unique()))
    negara = c2.selectbox("Negara untuk rincian produk", ["Semua negara"] + sorted(eks["negara"].unique()))
    e = eks if produk == "Semua produk" else eks[eks["produk"] == produk]
    garis = e.pivot_table(index="year", columns="partner", values="trade_value",
                          aggfunc=lambda s: s.sum(min_count=1)) / 1e9
    awal, akhir = garis.index.min(), garis.index.max()
    ubah = (garis.loc[akhir] - garis.loc[awal]).dropna().sort_values()
    if len(ubah):
        kesimpulan(f"<b>{produk}</b>, {awal}–{akhir}: perubahan terbaik di <b>{NAMA_NEGARA[ubah.index[-1]]}</b> "
                   f"({angka(ubah.iloc[-1], 2, '+')} miliar US$), terlemah di <b>{NAMA_NEGARA[ubah.index[0]]}</b> "
                   f"({angka(ubah.iloc[0], 2, '+')} miliar US$).")
    fig = go.Figure([go.Scatter(x=garis.index, y=garis[p], name=NAMA_NEGARA[p], mode="lines+markers",
                                line={"color": WARNA_NEGARA[p], "width": 2}, marker={"size": 8},
                                hovertemplate="US$%{y:,.2f} miliar") for p in WARNA_NEGARA if p in garis])
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(dtick=1)
    rapikan(fig, f"Ekspor per negara: {produk} (miliar US$)", 400, legenda=True)
    n = eks if negara == "Semua negara" else eks[eks["negara"] == negara]
    p = n.pivot_table(index="produk", columns="year", values="trade_value", aggfunc="sum") / 1e6
    naik = (p[akhir] - p[akhir - 1]).dropna().sort_values()
    a, b = st.columns(2)
    for kol, t, judul in [(a, naik.iloc[::-1].head(7), "Naik terbesar"), (b, naik.head(7), "Turun terbesar")]:
        with kol:
            batang(t.rename("ubah").reset_index(), "ubah", "produk",
                   f"{judul} {akhir - 1}–{akhir}, {negara} (juta US$)", tinggi=340)


def potensi():
    st.title("Potensi pengembangan ekspor")
    negara = st.multiselect("Negara", sorted(skor["negara"].unique()), placeholder="Semua negara")
    s = skor[skor["negara"].isin(negara)] if negara else skor
    s = s.assign(pasangan=s["produk"] + " → " + s["negara"]).sort_values("peringkat")
    at = s.iloc[0]
    kesimpulan(f"Dari <b>{len(s)}</b> pasangan yang lolos saringan, skor tertinggi adalah "
               f"<b>{at['pasangan']}</b> ({angka(at['skor'])}). Skor menggabungkan nilai ekspor 35%, "
               f"pertumbuhan 30%, konsistensi 25%, dan kelengkapan data 10%.")
    batang(s.head(12), "skor", "pasangan", "12 skor tertinggi (0–100)", tinggi=460)
    pilih = st.selectbox("Kenapa skornya segitu? Pilih pasangan", s["pasangan"])
    r = s[s["pasangan"] == pilih].iloc[0]
    rinci = pd.DataFrame({
        "komponen": ["Nilai ekspor", "Pertumbuhan", "Konsistensi", "Kelengkapan"],
        "nilai": [100 * r[k] for k in ["s_nilai", "s_pertumbuhan", "s_konsistensi", "s_kelengkapan"]]})
    batang(rinci, "nilai", "komponen", f"Nilai tiap komponen (100 = terbaik): {pilih}", tinggi=260)
    st.caption(f"Ekspor rata-rata {uang(r['nilai_ekspor'])} per tahun, tren {persen(r['pertumbuhan'])} per tahun, "
               f"naik di {r['porsi_tahun_naik']:.0%} periode.")
    with st.expander("Lihat semua angka"):
        tabel_rapi(s[["peringkat", "negara", "produk", "skor", "nilai_ekspor", "pertumbuhan",
                      "volatilitas", "kelengkapan"]])


def model():
    st.title("Kelompok pasar (machine learning)")
    k, ev = tabel("hasil_cluster"), tabel("evaluasi_cluster")
    jumlah = k["nama_cluster"].value_counts().sort_index()
    pakai = ev[ev["k"] == k["cluster"].nunique()].iloc[0]
    alg = pakai.get("algoritma", "K-Means")
    kesimpulan(f"{alg} membagi {len(k)} pasangan produk-negara menjadi <b>{len(jumlah)} tipe pasar</b>. "
               f"Silhouette {angka(pakai['silhouette'], 2)} dan stabilitas {angka(pakai['stabilitas'], 2)}: "
               f"{'batas antar kelompok tidak tegas, jadi pakai sebagai panduan' if pakai['silhouette'] < 0.5 else 'batas antar kelompok cukup jelas'}.")
    pilih = st.radio("Kelompok yang disorot", jumlah.index, horizontal=True,
                     format_func=lambda n: f"{n} ({jumlah[n]})")
    batas = k["pertumbuhan"].quantile([0.03, 0.97])
    k["y"] = 100 * k["pertumbuhan"].clip(*batas)
    k["label"] = k["produk"] + " → " + k["negara"]
    fig = go.Figure()
    for bagian, warna, ukuran in [(k[k["nama_cluster"] != pilih], ABU, 7), (k[k["nama_cluster"] == pilih], BIRU, 11)]:
        fig.add_scatter(x=bagian["nilai_ekspor"] / 1e6, y=bagian["y"], mode="markers", text=bagian["label"],
                        customdata=bagian[["pertumbuhan", "volatilitas", "nama_cluster"]],
                        marker={"color": warna, "size": ukuran, "line": {"color": "#fff", "width": 1}},
                        hovertemplate="<b>%{text}</b><br>US$%{x:,.1f} juta<br>Tumbuh %{customdata[0]:.1%}"
                                      "<br>Volatilitas %{customdata[1]:.2f}<br>%{customdata[2]}<extra></extra>")
    fig.add_hline(y=0, line={"color": "#9c9c9c", "width": 1})
    fig.update_xaxes(type="log", dtick=1, title="Nilai ekspor per tahun (juta US$, skala log)")
    fig.update_yaxes(title="Pertumbuhan per tahun (%)")
    rapikan(fig, f"Peta pasar, disorot {pilih}", 480)
    st.caption("Pertumbuhan ekstrem digeser ke tepi grafik. Volatilitas ikut menentukan kelompok, "
               "tetapi hanya terlihat saat titik disentuh.")
    isi = k[k["nama_cluster"] == pilih].sort_values("nilai_ekspor", ascending=False)
    tabel_rapi(isi[["negara", "produk", "nilai_ekspor", "pertumbuhan", "volatilitas"]])


KOSONG = '<div class="item kecil">Tidak ada</div>'
KELOMPOK = {"Tinggi": ("Prioritas utama", "#0aac23"), "Sedang": ("Prioritas pendukung", "#fbb315"),
            "Rendah": ("Perlu kajian lanjut", "#dc3c3d")}


def sebut(teks):
    """Ubah '3823 -> USA, 7501 -> Japan' menjadi nama produk dan negara."""
    if teks == "-":
        return []
    pasangan = [x.split(" -> ") for x in teks.split(", ")]
    return [f"{NAMA_PRODUK.get(hs, hs)} ke {NAMA_NEGARA.get(n, n)}" for hs, n in pasangan]


def gabung(daftar):
    return " dan ".join([", ".join(daftar[:-1]), daftar[-1]]) if len(daftar) > 1 else "".join(daftar)


def hasil_uji(b, tahun):
    if not b.tahan_tanpa_tahun_akhir:
        return f"Gugur tanpa data {tahun}"
    if b.tahan_hapus_indikator < 4:
        return f"Berubah di {4 - b.tahan_hapus_indikator} dari 4 uji hapus indikator"
    return "Bertahan di skenario 1 dan 3"


def kartu_prioritas(r, tahun):
    kolom = ""
    for tingkat, (judul, warna) in KELOMPOK.items():
        isi = "".join(
            f'<div class="item"><div class="nama">{b.nama_produk}<span class="kode">{b.hs_code}</span></div>'
            f'<div class="kecil">ke {b.negara}</div>'
            f'<div class="duo"><span><b>{uang(b.nilai_ekspor)}</b>per tahun</span>'
            f'<span><b>{persen(b.pertumbuhan)}</b>tumbuh</span></div>'
            f'<div class="kecil">{hasil_uji(b, tahun)}</div></div>'
            for b in r[r["keyakinan"] == tingkat].itertuples())
        kolom += (f'<div class="panel" style="border-top: 3px solid {warna}"><div class="kepala">{judul}'
                  f'<div class="kecil">Keyakinan {tingkat.lower()}</div></div>'
                  f'{isi or KOSONG}</div>')
    st.html(f'<div class="grid3">{kolom}</div>')


def kartu_uji(u, jumlah, tahun):
    u = u.assign(n=u["tetap"].str.split("/").str[0].astype(int))
    satu = u[u["skenario"].str.startswith("1.")].iloc[0]
    tiga = u[u["skenario"].str.startswith("3.")].sort_values("n", ascending=False)
    keluar = sebut(satu["keluar"])
    segmen = "".join(f'<i class="{"ya" if i < satu["n"] else ""}"></i>' for i in range(jumlah))
    kartu1 = (f'<div class="tanya">Kalau data {tahun} tidak ada</div>'
              f'<div class="besar">{satu["n"]} dari {jumlah}<small>tetap sama</small></div>'
              f'<div class="segmen">{segmen}</div><div class="kecil">'
              + (f"Yang keluar: {gabung(keluar)}." if keluar else "Tidak ada yang berganti.") + "</div>")
    try:
        naik = tabel("uji_naik").iloc[0]
        porsi = 1 - naik["berubah"] / naik["percobaan"]
        kartu2 = (f'<div class="besar">{persen(porsi, "")}<small>tidak berubah</small></div>'
                  f'<div class="jalur" style="margin: 18px 0"><i style="width: {100 * porsi:.1f}%"></i></div>'
                  f'<div class="kecil">Dari {naik["percobaan"]} percobaan, {naik["berubah"]} mengubah daftar.</div>')
    except pd.errors.DatabaseError:
        kartu2 = '<div class="kecil">Belum ada data. Jalankan ulang 6_clustering sampai cell terakhir.</div>'
    nama = {"nilai": "nilai ekspor", "kelengkapan": "kelengkapan"}
    batang3 = "".join(
        f'<div class="baris"><span>Tanpa {nama.get(x, x)}</span>'
        f'<div class="jalur"><i style="width: {100 * n / jumlah:.0f}%"></i></div><b>{n}/{jumlah}</b></div>'
        for x, n in zip(tiga["skenario"].str.replace("3. Tanpa ", ""), tiga["n"]))
    st.html(f'<div class="grid3"><div class="panel uji">{kartu1}</div>'
            f'<div class="panel uji"><div class="tanya">Kalau satu nilai ekspor naik 100%</div>{kartu2}</div>'
            f'<div class="panel uji"><div class="tanya">Kalau satu indikator dihapus, berapa yang tetap sama?</div>'
            f'{batang3}<div class="kecil">Makin pendek batangnya, makin besar pengaruh indikator itu.</div></div></div>')


def rekomendasi():
    st.title("Rekomendasi prioritas")
    r = tabel("rekomendasi").drop(columns="negara").merge(skor, on=["partner", "hs_code"])
    k = tabel("hasil_cluster")[["partner", "hs_code", "nama_cluster"]]
    r = r.merge(k, on=["partner", "hs_code"], how="left").sort_values("peringkat")
    r["tipe"] = r["nama_cluster"].str.replace(r"^K\d+: ", "", regex=True).str.lower()
    tahun = int(data["year"].max())
    satu_tipe = r["tipe"].nunique() == 1 and r["tipe"].notna().all()
    st.caption(f"{len(r)} pasangan produk dan negara"
               + (f", semuanya bertipe pasar {r['tipe'].iloc[0]}." if satu_tipe else "."))
    kartu_prioritas(r, tahun)
    st.caption("Nilai ekspor: rata-rata 3 tahun terakhir. Tumbuh: tren per tahun, "
               f"{data['year'].min()}–{tahun}.")
    with st.expander("Lihat alasan tiap rekomendasi"):
        for b in r.itertuples():
            tipe = f" Termasuk tipe pasar {b.tipe}." if isinstance(b.tipe, str) else ""
            st.markdown(
                f"**{b.nama_produk} ke {b.negara}** (peringkat skor {b.peringkat} dari {len(skor)})  \n"
                f"Ekspornya rata-rata {uang(b.nilai_ekspor)} per tahun, lebih besar atau sama dengan "
                f"{b.s_nilai:.0%} pasangan yang dinilai. Trennya {persen(b.pertumbuhan)} per tahun dan naik di "
                f"{b.porsi_tahun_naik:.0%} periode, dengan volatilitas {angka(b.volatilitas, 2)}.{tipe} "
                f"{hasil_uji(b, tahun)}.".replace("$", "\\$"))

    st.header("Seberapa bisa dipercaya?")
    st.caption(f"Kondisinya diubah, lalu dihitung ulang. Berapa dari {len(r)} rekomendasi yang tetap sama?")
    u = tabel("uji_skenario")
    kartu_uji(u, len(r), tahun)
    with st.expander("Lihat apa yang berubah dan kenapa"):
        try:
            alasan = tabel("uji_alasan")
        except pd.errors.DatabaseError:
            alasan = None
            st.info("Alasannya belum ada. Jalankan ulang 6_clustering sampai cell terakhir.")
        if alasan is not None:
            skenario = sorted(set(u["skenario"]) | set(alasan["skenario"]))
            for s in skenario:
                st.markdown(f"**{s.replace('Tanpa nilai', 'Tanpa nilai ekspor')}**")
                isi = alasan[alasan["skenario"] == s]
                if isi.empty:
                    st.markdown("Tidak ada yang berganti.")
                for b in isi.itertuples():
                    siapa = f"{b.status}: **{NAMA_PRODUK.get(b.hs_code, b.hs_code)} ke {b.negara}**. " if b.hs_code else ""
                    st.markdown(f"- {siapa}{b.alasan}")
    st.caption("Konsentrat tembaga (2603) dikeluarkan karena ekspornya dilarang sejak 1 Januari 2025. "
               "Nilai dalam dolar, jadi kenaikan bisa berasal dari harga, bukan jumlah barang.")


@st.cache_data(ttl=600, show_spinner="Menyiapkan data...")
def data_ai():
    return ai.konteks(koneksi())


def tanya_ai():
    a, b = st.columns([5, 1], vertical_alignment="bottom")
    a.title("Tanya AI")
    if b.button("Hapus obrolan", width="stretch"):
        st.session_state.obrolan = []
    st.caption("Angka diambil dari database, AI hanya menjelaskannya. AI tetap bisa salah, "
               "jadi cocokkan angka penting dengan halaman lain.")
    obrolan = st.session_state.setdefault("obrolan", [])
    contoh = None
    if not obrolan:
        st.markdown("**Coba tanyakan:**")
        for kol, teks in zip(st.columns(3), ["Kenapa feroalloy ke China direkomendasikan?",
                                             "Kenapa bijih tembaga tidak masuk?",
                                             "Rekomendasi mana yang paling lemah?"]):
            if kol.button(teks, width="stretch"):
                contoh = teks
    for pesan in obrolan:
        st.chat_message(pesan["role"]).markdown(pesan["isi"].replace("$", "\\$"))
    tanya = st.chat_input("Tanya tentang produk, negara, atau rekomendasi") or contoh
    if tanya:
        st.chat_message("user").markdown(tanya.replace("$", "\\$"))
        riwayat = obrolan + [{"role": "user", "isi": tanya}]
        with st.chat_message("assistant"):
            try:
                with st.spinner("Membaca data..."):
                    potongan = ai.jawab(riwayat, data_ai())
                    awal = next(potongan, "")
                jawaban = st.write_stream(p.replace("$", "\\$") for p in chain([awal], potongan))
                jawaban = jawaban.replace("\\$", "$")
            except ai.GagalAI as e:
                st.error(str(e))
                return
        st.session_state.obrolan = riwayat + [{"role": "assistant", "isi": jawaban}]
        if contoh:
            st.rerun()


st.navigation([
    st.Page(ringkasan, title="Ringkasan", icon="📊", default=True),
    st.Page(tren, title="Tren ekspor", icon="📈"),
    st.Page(potensi, title="Potensi ekspor", icon="🎯"),
    st.Page(model, title="Kelompok pasar", icon="🧩"),
    st.Page(rekomendasi, title="Rekomendasi", icon="✅"),
    st.Page(tanya_ai, title="Tanya AI", icon="💬"),
]).run()