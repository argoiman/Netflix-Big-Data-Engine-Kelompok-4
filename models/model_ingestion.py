import json
import random
import sqlite3
from datetime import datetime, timedelta
import pandas as pd
from config.pengaturan import (
    DB_SQLITE,
    FILE_BERSIH,
    FILE_KARANTINA_JSON,
    FILE_LOG_JSON,
    FILE_MENTAH,
)


def nomor_id_berikutnya(kumpulan, awalan):
    """Nomor urut ID baru = nomor terbesar yang sudah dipakai + 1.

    Jangan pakai len(kumpulan) + 1: nomor log yang ada tidak selalu mulai
    dari 1 (data saat ini mulai LOG-100001) dan record bisa saja terhapus,
    sehingga hitungan berbasis jumlah data menghasilkan ID kembar.
    """
    nomor_maks = 0
    for item in kumpulan:
        log_id = str(item.get("log_id", ""))
        if log_id.startswith(awalan):
            sisa = log_id[len(awalan):]
            if sisa.isdigit():
                nomor_maks = max(nomor_maks, int(sisa))
    return nomor_maks + 1


def pastikan_dataset_tersedia():
    return FILE_MENTAH.exists() or FILE_BERSIH.exists()


def bersihkan_dataframe_katalog(df_sumber):
    df = df_sumber.copy()
    if "title" not in df.columns:
        raise ValueError("File CSV wajib memiliki kolom 'title'.")

    kolom_default = {
        "show_id": None,
        "type": "Movie",
        "director": "Tidak Diketahui",
        "cast": "Pemeran Tidak Tercatat",
        "country": "Global",
        "date_added": "January 1, 2024",
        "release_year": 2024,
        "rating": "TV-MA",
        "duration": "90 min",
        "listed_in": "Dramas",
        "description": "Tayangan katalog Netflix.",
    }

    for kolom, nilai_def in kolom_default.items():
        if kolom not in df.columns:
            if kolom == "show_id":
                df[kolom] = [f"s{i + 1}" for i in range(len(df))]
            else:
                df[kolom] = nilai_def

    df["show_id"] = df["show_id"].fillna(
        pd.Series([f"s{i + 1}" for i in range(len(df))], index=df.index)
    )
    df["type"] = df["type"].fillna("Movie")
    df["director"] = df["director"].fillna("Tidak Diketahui")
    df["cast"] = df["cast"].fillna("Pemeran Tidak Tercatat")
    df["country"] = df["country"].fillna("Global")
    df["date_added"] = df["date_added"].fillna("January 1, 2024")
    df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce").fillna(2024).astype(int)
    df["rating"] = df["rating"].fillna("TV-MA")
    df["duration"] = df["duration"].fillna("1 Season")
    df["listed_in"] = df["listed_in"].fillna("Dramas")
    df["description"] = df["description"].fillna("")

    df = df.drop_duplicates(subset=["title", "type"]).copy()
    tanggal_terparse = pd.to_datetime(df["date_added"].astype(str).str.strip(), errors="coerce")
    df["tahun_tambah"] = tanggal_terparse.dt.year.fillna(2024).astype(int)
    df["negara_utama"] = df["country"].apply(
        lambda teks: next((n.strip() for n in str(teks).split(",") if n.strip()), "Global")
    )
    df["genre_utama"] = df["listed_in"].apply(lambda teks: str(teks).split(",")[0].strip())
    return df


def muat_dan_bersihkan_katalog(gunakan_tersimpan=True):
    data_mentah = pd.read_csv(FILE_MENTAH)
    total_awal = len(data_mentah)
    kosong_awal = int(data_mentah.isnull().sum().sum())
    duplikat_awal = int(data_mentah.duplicated(subset=["title", "type"]).sum())
    missing_per_kolom = data_mentah.isnull().sum().to_dict()

    if gunakan_tersimpan and FILE_BERSIH.exists():
        data_bersih = pd.read_csv(FILE_BERSIH)
        data_bersih = bersihkan_dataframe_katalog(data_bersih)
    else:
        data_bersih = bersihkan_dataframe_katalog(data_mentah)
        data_bersih.to_csv(FILE_BERSIH, index=False)

    total_sel = len(data_bersih) * len(data_bersih.columns)
    kosong_akhir = int(data_bersih.isnull().sum().sum())
    skor_kualitas = round(((total_sel - kosong_akhir) / total_sel) * 100, 2)

    ringkasan_audit = {
        "total_awal": total_awal,
        "total_bersih": len(data_bersih),
        "kosong_awal": kosong_awal,
        "duplikat_dihapus": duplikat_awal,
        "skor_kualitas": skor_kualitas,
        "missing_per_kolom": missing_per_kolom,
    }
    return data_bersih, ringkasan_audit


def perbarui_katalog_dari_csv(df_upload, data_lama, mode_update="Gabungkan"):
    df_baru_bersih = bersihkan_dataframe_katalog(df_upload)
    if mode_update == "Gabungkan":
        gabungan = pd.concat([data_lama, df_baru_bersih], ignore_index=True)
        hasil = gabungan.drop_duplicates(subset=["title", "type"], keep="last").reset_index(drop=True)
    else:
        hasil = df_baru_bersih.reset_index(drop=True)

    hasil["show_id"] = [f"s{i + 1}" for i in range(len(hasil))]
    hasil.to_csv(FILE_BERSIH, index=False)
    return hasil


def hitung_skor_retensi_realistis(kategori, genre, negara, rating):
    skor_dasar = 57.0
    if kategori == "TV Show":
        skor_dasar += 9.5

    genre_tinggi = [
        "Crime TV Shows",
        "TV Thrillers",
        "TV Sci-Fi & Fantasy",
        "TV Mysteries",
        "Anime Series",
        "Docuseries",
        "Thrillers",
        "Action & Adventure",
        "Korean TV Shows",
    ]
    genre_sedang = [
        "Dramas",
        "International TV Shows",
        "Comedies",
        "Stand-Up Comedy",
        "Children & Family Movies",
        "Romantic TV Shows",
    ]

    if any(kunci.lower() in genre.lower() for kunci in genre_tinggi):
        skor_dasar += 9.0
    elif any(kunci.lower() in genre.lower() for kunci in genre_sedang):
        skor_dasar += 4.5

    if negara in ["South Korea", "Japan", "United States", "United Kingdom", "Spain"]:
        skor_dasar += 5.5
    elif negara in ["India", "Canada", "France", "Germany", "Indonesia"]:
        skor_dasar += 3.0

    if rating in ["TV-MA", "TV-14", "R"]:
        skor_dasar += 3.5

    hasil = int(round(skor_dasar + random.gauss(0, 9.5)))
    return max(22, min(100, hasil))


def bangkitkan_log_awal(data_bersih, jumlah_log=10000):
    if FILE_LOG_JSON.exists():
        with open(FILE_LOG_JSON, "r", encoding="utf-8") as berkas:
            data_tersimpan = json.load(berkas)
            if len(data_tersimpan) > 0:
                return data_tersimpan

    random.seed(42)
    daftar_tayangan = data_bersih[
        ["show_id", "title", "type", "genre_utama", "negara_utama", "rating"]
    ].to_dict(orient="records")
    perangkat_opsi = ["Smart TV", "Mobile Android", "Web Browser", "iOS App"]
    waktu_akhir = datetime.now()
    kumpulan_log = []

    for indeks in range(jumlah_log):
        tayangan = random.choice(daftar_tayangan)
        persen_selesai = hitung_skor_retensi_realistis(
            tayangan["type"],
            tayangan["genre_utama"],
            tayangan["negara_utama"],
            tayangan["rating"],
        )
        waktu_acak = waktu_akhir - timedelta(
            days=random.randint(0, 29),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59),
        )
        catatan = {
            "log_id": f"LOG-{indeks + 1:05d}",
            "user_id": f"USR-{random.randint(1001, 1350)}",
            "show_id": tayangan["show_id"],
            "judul": tayangan["title"],
            "kategori": tayangan["type"],
            "genre_utama": tayangan["genre_utama"],
            "negara_utama": tayangan["negara_utama"],
            "durasi_menit": random.randint(24, 135),
            "persen_selesai": persen_selesai,
            "perangkat": random.choice(perangkat_opsi),
            "waktu_akses": waktu_acak.strftime("%Y-%m-%dT%H:%M:%S"),
            "versi_skema": "V1",
        }
        kumpulan_log.append(catatan)

    with open(FILE_LOG_JSON, "w", encoding="utf-8") as berkas:
        json.dump(kumpulan_log, berkas, indent=2)

    return kumpulan_log


def muat_karantina_awal():
    if FILE_KARANTINA_JSON.exists():
        with open(FILE_KARANTINA_JSON, "r", encoding="utf-8") as berkas:
            return json.load(berkas)
    return []


def suntik_log_satuan(
    kumpulan_log,
    data_bersih,
    user_id,
    judul_pilihan,
    perangkat,
    durasi_menit,
    persen_selesai,
    skema_v2=False,
):
    baris_film = data_bersih[data_bersih["title"] == judul_pilihan].iloc[0]
    nomor_baru = nomor_id_berikutnya(kumpulan_log, "LOG-")
    catatan_baru = {
        "log_id": f"LOG-{nomor_baru:05d}",
        "user_id": user_id.strip().upper() if user_id.strip() else "USR-1001",
        "show_id": baris_film["show_id"],
        "judul": baris_film["title"],
        "kategori": baris_film["type"],
        "genre_utama": baris_film["genre_utama"],
        "negara_utama": baris_film["negara_utama"],
        "durasi_menit": int(durasi_menit),
        "persen_selesai": int(persen_selesai),
        "perangkat": perangkat,
        "waktu_akses": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "versi_skema": "V2" if skema_v2 else "V1",
    }

    if skema_v2:
        catatan_baru["resolusi_video"] = "4K Ultra HD"
        catatan_baru["skip_intro"] = True
        catatan_baru["kualitas_jaringan_mbps"] = round(random.uniform(18.5, 65.0), 1)

    kumpulan_log.insert(0, catatan_baru)
    with open(FILE_LOG_JSON, "w", encoding="utf-8") as berkas:
        json.dump(kumpulan_log, berkas, indent=2)

    hasil_uji_skema = {
        "skema_v2": skema_v2,
        "nosql_status": "BERHASIL: Dokumen JSON menerima struktur baru secara otomatis.",
        "sql_status": "BERHASIL: Seluruh kolom cocok dengan skema tabel V1.",
    }

    if skema_v2:
        koneksi = sqlite3.connect(DB_SQLITE)
        kursor = koneksi.cursor()
        kursor.execute("DROP TABLE IF EXISTS uji_skema_v1")
        kursor.execute(
            "CREATE TABLE uji_skema_v1 (log_id TEXT PRIMARY KEY, user_id TEXT, judul TEXT, durasi_menit INTEGER)"
        )
        try:
            kursor.execute(
                "INSERT INTO uji_skema_v1 (log_id, user_id, judul, durasi_menit, resolusi_video) VALUES (?, ?, ?, ?, ?)",
                (
                    catatan_baru["log_id"],
                    catatan_baru["user_id"],
                    catatan_baru["judul"],
                    catatan_baru["durasi_menit"],
                    catatan_baru["resolusi_video"],
                ),
            )
        except sqlite3.OperationalError as galat:
            hasil_uji_skema["sql_status"] = (
                f"DITOLAK SQL (Schema Mismatch): {galat}. Tabel SQL butuh ALTER TABLE dulu."
            )
        finally:
            koneksi.close()

    return kumpulan_log, catatan_baru, hasil_uji_skema


def suntik_log_batch(
    kumpulan_log,
    kumpulan_karantina,
    data_bersih,
    mode_batch,
    jumlah_batch,
    fokus_genre="Semua",
    fokus_negara="Semua",
    sertakan_corrupt=True,
):
    kandidat = data_bersih.copy()
    if fokus_genre != "Semua":
        saring_genre = kandidat[kandidat["genre_utama"] == fokus_genre]
        if not saring_genre.empty:
            kandidat = saring_genre
    if fokus_negara != "Semua":
        saring_negara = kandidat[kandidat["negara_utama"] == fokus_negara]
        if not saring_negara.empty:
            kandidat = saring_negara

    daftar_tayangan = kandidat[
        ["show_id", "title", "type", "genre_utama", "negara_utama", "rating"]
    ].to_dict(orient="records")
    perangkat_opsi = ["Smart TV", "Mobile Android", "Web Browser", "iOS App"]
    maks_hari = 6 if mode_batch == "Batch 1 Minggu" else 29
    waktu_sekarang = datetime.now()

    log_valid_baru = []
    log_rusak_baru = []
    indeks_awal = nomor_id_berikutnya(kumpulan_log, "LOG-")
    nomor_err_awal = nomor_id_berikutnya(kumpulan_karantina, "ERR-")

    for _ in range(jumlah_batch):
        tayangan = random.choice(daftar_tayangan)
        waktu_acak = waktu_sekarang - timedelta(
            days=random.randint(0, maks_hari),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59),
        )
        waktu_str = waktu_acak.strftime("%Y-%m-%dT%H:%M:%S")

        if sertakan_corrupt and random.random() < 0.03:
            jenis_rusak = random.choice(["durasi_negatif", "persen_lebih", "user_kosong"])
            durasi_err = -random.randint(5, 45) if jenis_rusak == "durasi_negatif" else random.randint(20, 120)
            persen_err = random.randint(115, 195) if jenis_rusak == "persen_lebih" else random.randint(30, 95)
            catatan_rusak = {
                "log_id": f"ERR-{nomor_err_awal + len(log_rusak_baru):04d}",
                "user_id": "" if jenis_rusak == "user_kosong" else f"USR-{random.randint(1001, 1500)}",
                "judul": tayangan["title"],
                "durasi_menit": durasi_err,
                "persen_selesai": persen_err,
                "waktu_deteksi": waktu_str,
                "alasan_karantina": (
                    "User ID kosong (Null Key)"
                    if jenis_rusak == "user_kosong"
                    else (
                        f"Durasi tontonan negatif ({durasi_err} menit)"
                        if jenis_rusak == "durasi_negatif"
                        else f"Persentase selesai melebihi 100% ({persen_err}%)"
                    )
                ),
            }
            log_rusak_baru.append(catatan_rusak)
            continue

        persen_selesai = hitung_skor_retensi_realistis(
            tayangan["type"],
            tayangan["genre_utama"],
            tayangan["negara_utama"],
            tayangan["rating"],
        )
        catatan = {
            "log_id": f"LOG-{indeks_awal + len(log_valid_baru):05d}",
            "user_id": f"USR-{random.randint(1001, 1500)}",
            "show_id": tayangan["show_id"],
            "judul": tayangan["title"],
            "kategori": tayangan["type"],
            "genre_utama": tayangan["genre_utama"],
            "negara_utama": tayangan["negara_utama"],
            "durasi_menit": random.randint(15, 155),
            "persen_selesai": persen_selesai,
            "perangkat": random.choice(perangkat_opsi),
            "waktu_akses": waktu_str,
            "versi_skema": "V1",
        }
        log_valid_baru.append(catatan)

    random.shuffle(log_valid_baru)
    kumpulan_log = log_valid_baru + kumpulan_log
    kumpulan_karantina = log_rusak_baru + kumpulan_karantina

    with open(FILE_LOG_JSON, "w", encoding="utf-8") as berkas:
        json.dump(kumpulan_log, berkas, indent=2)
    with open(FILE_KARANTINA_JSON, "w", encoding="utf-8") as berkas:
        json.dump(kumpulan_karantina, berkas, indent=2)

    ringkasan_batch = {
        "valid_masuk": len(log_valid_baru),
        "dikarantina": len(log_rusak_baru),
        "mode": mode_batch,
    }
    return kumpulan_log, kumpulan_karantina, ringkasan_batch