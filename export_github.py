"""Ekspor dataset dan skema dari MySQL, lalu pastikan tidak ada key atau password di file proyek."""
import os
import subprocess
from pathlib import Path

import pandas as pd
from dotenv import dotenv_values, load_dotenv
from sqlalchemy import URL, create_engine, text

FOLDER = Path(__file__).resolve().parent
load_dotenv(FOLDER / ".env", override=True)
engine = create_engine(URL.create(
    "mysql+pymysql", username=os.environ["MYSQL_USER"],
    password=os.environ["MYSQL_PASSWORD"], host=os.getenv("MYSQL_HOST", "localhost"),
    port=int(os.getenv("MYSQL_PORT", "3306")), database="ekspor_indonesia"))

# 1. DATASET DAN SKEMA
MENTAH = ["perdagangan", "log_akuisisi"]
with engine.connect() as db:
    semua = [b[0] for b in db.execute(text("SHOW TABLES"))]
    skema = [db.execute(text(f"SHOW CREATE TABLE `{t}`")).fetchone()[1] + ";" for t in semua]
(FOLDER / "skema_database.sql").write_text(
    "CREATE DATABASE IF NOT EXISTS ekspor_indonesia CHARACTER SET utf8mb4;\nUSE ekspor_indonesia;\n\n"
    + "\n\n".join(skema) + "\n", encoding="utf-8")
for t in semua:
    tujuan = FOLDER / "data" / ("mentah" if t in MENTAH else "olahan")
    tujuan.mkdir(parents=True, exist_ok=True)
    d = pd.read_sql(f"SELECT * FROM `{t}`", engine)
    d.to_csv(tujuan / f"{t}.csv", index=False, encoding="utf-8-sig")
    print(f"{tujuan.name}/{t}.csv: {len(d)} baris")

# 2. CEK RAHASIA: hanya file yang akan diunggah (menghormati .gitignore)
daftar = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                        cwd=FOLDER, capture_output=True, check=True).stdout.decode("utf-8").split("\0")
rahasia = {k: v for k, v in dotenv_values(FOLDER / ".env").items()
           if v and len(v) >= 6 and ("KEY" in k or "PASSWORD" in k)}
bocor = [f"{f} memuat {k}" for f in daftar if f and (FOLDER / f).is_file()
         for k, v in rahasia.items() if v.encode() in (FOLDER / f).read_bytes()]
if ".env" in daftar:
    bocor.append(".env ikut terunggah, cek .gitignore")
print("\nJANGAN PUSH DULU:\n  " + "\n  ".join(bocor) if bocor else "\nAMAN: key dan password tidak ditemukan di file yang akan diunggah")