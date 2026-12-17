import json
import sqlite3
import time
import pandas as pd
from config.pengaturan import DB_NOSQL, DB_SQLITE

NAMA_TABEL_LOG = "log_tontonan"

# Satu sumber kebenaran untuk skema tabel SQL: dipakai untuk memilih kolom
# yang ditulis ke SQLite, membangun DDL, dan menampilkan kartu skema di UI.
SKEMA_LOG_TONTONAN = [
    {"kolom": "log_id", "tipe": "TEXT", "batasan": ["PRIMARY KEY"], "deskripsi": "ID unik setiap event tontonan"},
    {"kolom": "user_id", "tipe": "TEXT", "batasan": ["NOT NULL"], "deskripsi": "Akun penonton yang memutar tayangan"},
    {"kolom": "show_id", "tipe": "TEXT", "batasan": ["NOT NULL"], "deskripsi": "Kunci relasi ke tabel katalog"},
    {"kolom": "judul", "tipe": "TEXT", "batasan": [], "deskripsi": "Judul film atau serial"},
    {"kolom": "kategori", "tipe": "TEXT", "batasan": [], "deskripsi": "Format tayangan: Movie atau TV Show"},
    {"kolom": "genre_utama", "tipe": "TEXT", "batasan": [], "deskripsi": "Genre pertama dari katalog"},
    {"kolom": "negara_utama", "tipe": "TEXT", "batasan": [], "deskripsi": "Negara produksi utama"},
    {"kolom": "durasi_menit", "tipe": "INTEGER", "batasan": [], "deskripsi": "Lama menonton dalam menit"},
    {"kolom": "persen_selesai", "tipe": "INTEGER", "batasan": [], "deskripsi": "Porsi tayangan yang selesai (%)"},
    {"kolom": "perangkat", "tipe": "TEXT", "batasan": [], "deskripsi": "Perangkat yang dipakai menonton"},
    {"kolom": "waktu_akses", "tipe": "TEXT", "batasan": [], "deskripsi": "Waktu event (format ISO-8601)"},
]


def bangun_ddl_sql(nama_tabel=NAMA_TABEL_LOG, skema=SKEMA_LOG_TONTONAN):
    baris_kolom = []
    for kolom in skema:
        definisi = f"    {kolom['kolom']} {kolom['tipe']}"
        if kolom["batasan"]:
            definisi += " " + " ".join(kolom["batasan"])
        baris_kolom.append(definisi)
    return f"CREATE TABLE {nama_tabel} (\n" + ",\n".join(baris_kolom) + "\n);"


def jalankan_uji_penyimpanan(data_bersih, kumpulan_log, batas_maksimal):
    batas_aktual = min(int(batas_maksimal), len(kumpulan_log))
    titik_uji = sorted(
        list(
            {
                max(250, batas_aktual // 4),
                max(500, batas_aktual // 2),
                max(750, (batas_aktual * 3) // 4),
                batas_aktual,
            }
        )
    )
    hasil_uji = []

    for jumlah in titik_uji:
        potongan_log = kumpulan_log[:jumlah]
        df_potongan = pd.DataFrame(potongan_log)
        kolom_aman = [kolom["kolom"] for kolom in SKEMA_LOG_TONTONAN]
        df_sql = df_potongan[[k for k in kolom_aman if k in df_potongan.columns]]

        mulai_tulis_sql = time.perf_counter()
        koneksi = sqlite3.connect(DB_SQLITE)
        df_sql.to_sql(NAMA_TABEL_LOG, koneksi, if_exists="replace", index=False)
        koneksi.commit()
        waktu_tulis_sql = (time.perf_counter() - mulai_tulis_sql) * 1000

        mulai_baca_sql = time.perf_counter()
        kursor = koneksi.cursor()
        kursor.execute(
            "SELECT genre_utama, AVG(persen_selesai) FROM log_tontonan GROUP BY genre_utama"
        )
        _ = kursor.fetchall()
        koneksi.close()
        waktu_baca_sql = (time.perf_counter() - mulai_baca_sql) * 1000

        mulai_tulis_nosql = time.perf_counter()
        with open(DB_NOSQL, "w", encoding="utf-8") as berkas:
            json.dump(potongan_log, berkas)
        waktu_tulis_nosql = (time.perf_counter() - mulai_tulis_nosql) * 1000

        mulai_baca_nosql = time.perf_counter()
        with open(DB_NOSQL, "r", encoding="utf-8") as berkas:
            dokumen_dimuat = json.load(berkas)
        _ = [item for item in dokumen_dimuat if item.get("persen_selesai", 0) >= 80]
        waktu_baca_nosql = (time.perf_counter() - mulai_baca_nosql) * 1000

        hasil_uji.append(
            {
                "volume_label": f"{jumlah:,} Log",
                "arsitektur": "SQL (SQLite)",
                "tulis_ms": round(waktu_tulis_sql, 2),
                "baca_ms": round(waktu_baca_sql, 2),
            }
        )
        hasil_uji.append(
            {
                "volume_label": f"{jumlah:,} Log",
                "arsitektur": "NoSQL (JSON Doc)",
                "tulis_ms": round(waktu_tulis_nosql, 2),
                "baca_ms": round(waktu_baca_nosql, 2),
            }
        )

    koneksi_katalog = sqlite3.connect(DB_SQLITE)
    data_bersih.head(500).to_sql(
        "katalog_netflix", koneksi_katalog, if_exists="replace", index=False
    )
    koneksi_katalog.commit()
    koneksi_katalog.close()

    df_benchmark = pd.DataFrame(hasil_uji)

    skema_sql = bangun_ddl_sql()

    contoh_nosql = json.dumps(kumpulan_log[:2], indent=2)

    ringkasan_metrik = {
        "rata_tulis_sql": round(
            df_benchmark[df_benchmark["arsitektur"] == "SQL (SQLite)"][
                "tulis_ms"
            ].mean(),
            2,
        ),
        "rata_tulis_nosql": round(
            df_benchmark[df_benchmark["arsitektur"] == "NoSQL (JSON Doc)"][
                "tulis_ms"
            ].mean(),
            2,
        ),
        "rata_baca_sql": round(
            df_benchmark[df_benchmark["arsitektur"] == "SQL (SQLite)"][
                "baca_ms"
            ].mean(),
            2,
        ),
        "rata_baca_nosql": round(
            df_benchmark[df_benchmark["arsitektur"] == "NoSQL (JSON Doc)"][
                "baca_ms"
            ].mean(),
            2,
        ),
    }

    return df_benchmark, skema_sql, contoh_nosql, ringkasan_metrik