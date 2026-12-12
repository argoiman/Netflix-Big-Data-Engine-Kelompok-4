import json
import sqlite3
import time
import pandas as pd
from config.pengaturan import DB_NOSQL, DB_SQLITE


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
        kolom_aman = [
            "log_id",
            "user_id",
            "show_id",
            "judul",
            "kategori",
            "genre_utama",
            "negara_utama",
            "durasi_menit",
            "persen_selesai",
            "perangkat",
            "waktu_akses",
        ]
        df_sql = df_potongan[[k for k in kolom_aman if k in df_potongan.columns]]

        mulai_tulis_sql = time.perf_counter()
        koneksi = sqlite3.connect(DB_SQLITE)
        df_sql.to_sql("log_tontonan", koneksi, if_exists="replace", index=False)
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

    skema_sql = """CREATE TABLE log_tontonan (
    log_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    show_id TEXT NOT NULL,
    judul TEXT,
    kategori TEXT,
    genre_utama TEXT,
    negara_utama TEXT,
    durasi_menit INTEGER,
    persen_selesai INTEGER,
    perangkat TEXT,
    waktu_akses TEXT
);"""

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