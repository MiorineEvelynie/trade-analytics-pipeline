"""Jalankan semua notebook berurutan, lalu buka dashboard.

python jalankan_semua.py              semua, mulai dari notebook nomor 3
python jalankan_semua.py --mulai 4    lewati akuisisi, mulai dari nomor 4
python jalankan_semua.py --dashboard  langsung buka dashboard
"""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import nbformat
import pymysql
from dotenv import load_dotenv
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

FOLDER = Path(__file__).resolve().parent
HASIL = FOLDER / "hasil_jalan"  # salinan notebook beserta output terbarunya
TABEL = ["perdagangan", "data_lengkap", "indikator", "skor_potensi",
         "hasil_cluster", "evaluasi_cluster", "rekomendasi", "uji_skenario"]

arg = argparse.ArgumentParser()
arg.add_argument("--mulai", type=int, default=3)
arg.add_argument("--dashboard", action="store_true")
arg = arg.parse_args()
sys.stdout.reconfigure(errors="replace")
load_dotenv(FOLDER / ".env", override=True)


def sambung(**tambahan):
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"), port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"], **tambahan)


# 1. CEK MYSQL
try:
    sambung().close()
except KeyError as e:
    sys.exit(f"BERHENTI: {e} belum ada di file .env")
except pymysql.err.OperationalError as e:
    sys.exit(f"BERHENTI: MySQL tidak bisa dihubungi. Nyalakan dulu, atau cek .env.\n{e}")
print("MySQL: siap")

# 2. JALANKAN NOTEBOOK SESUAI NOMOR DI NAMA FILE
if not arg.dashboard:
    daftar = []
    for f in FOLDER.glob("*.ipynb"):
        nomor = re.match(r"(\d+)_", f.name)
        if nomor and int(nomor[1]) >= arg.mulai:
            daftar.append((int(nomor[1]), f.name, f))
    daftar.sort()
    if not daftar:
        sys.exit(f"BERHENTI: tidak ada notebook bernomor {arg.mulai} ke atas di {FOLDER}")
    print("Urutan:", " -> ".join(nama for _, nama, _ in daftar))
    HASIL.mkdir(exist_ok=True)
    for i, (_, nama, f) in enumerate(daftar, 1):
        print(f"\n[{i}/{len(daftar)}] {nama} ...", flush=True)
        mulai = time.time()
        nb = nbformat.read(f, as_version=4)
        try:
            NotebookClient(nb, timeout=None, kernel_name="python3",
                           resources={"metadata": {"path": str(FOLDER)}}).execute()
        except CellExecutionError as e:
            sys.exit(f"GAGAL di {nama}: {e.ename}: {e.evalue}\n"
                     f"Notebook berikutnya tidak dijalankan. Detailnya ada di {HASIL / nama}")
        finally:
            nbformat.write(nb, HASIL / nama)
        print(f"    selesai, {time.time() - mulai:.0f} detik")

# 3. CEK HASIL DI DATABASE
try:
    db = sambung(database="ekspor_indonesia")
    cur = db.cursor()
    print("\nIsi database:")
    for t in TABEL:
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        print(f"  {t}: {cur.fetchone()[0]} baris")
    cur.execute("SELECT negara, tahun, status FROM log_akuisisi WHERE id IN "
                "(SELECT MAX(id) FROM log_akuisisi GROUP BY negara, tahun) AND status <> 'SUKSES'")
    for negara, tahun, status in cur.fetchall():
        print(f"  PERINGATAN: data {negara} {tahun} berstatus {status}, hasil analisis belum lengkap")
    db.close()
except pymysql.err.MySQLError as e:
    sys.exit(f"BERHENTI: hasil di database belum lengkap.\n{e}")

# 4. BUKA DASHBOARD
print("\nMembuka dashboard. Tekan Ctrl+C untuk berhenti.", flush=True)
try:
    subprocess.run([sys.executable, "-m", "streamlit", "run", "dashboard_app.py"], cwd=FOLDER)
except KeyboardInterrupt:
    pass