import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def bangun_mesin_rekomendasi(data_bersih):
    data_kerja = data_bersih.reset_index(drop=True).copy()
    data_kerja["teks_cerita"] = data_kerja["title"] + " " + data_kerja["description"]
    data_kerja["teks_meta"] = (
        data_kerja["listed_in"]
        + " "
        + data_kerja["director"]
        + " "
        + data_kerja["cast"]
    )

    vectorizer_cerita = TfidfVectorizer(stop_words="english", max_features=3500)
    matriks_cerita = vectorizer_cerita.fit_transform(data_kerja["teks_cerita"])

    vectorizer_meta = TfidfVectorizer(stop_words="english", max_features=2500)
    matriks_meta = vectorizer_meta.fit_transform(data_kerja["teks_meta"])

    return (
        data_kerja,
        vectorizer_cerita,
        matriks_cerita,
        vectorizer_meta,
        matriks_meta,
    )


def ekstrak_hook_kontekstual(vektor_profil, vektor_item, fitur_cerita):
    irisan = np.asarray(vektor_profil).flatten() * np.asarray(vektor_item).flatten()
    indeks_top = irisan.argsort()[::-1][:3]
    kata_cocok = [fitur_cerita[i] for i in indeks_top if irisan[i] > 0]
    if kata_cocok:
        return f"Tema selaras: {', '.join(kata_cocok)}"
    return "Selaras pada struktur genre & atmosfer cerita"


def format_daftar_rekomendasi(
    indeks_terpilih,
    skor_total,
    data_kerja,
    vektor_profil_cerita,
    matriks_cerita,
    fitur_cerita,
):
    skor_tertinggi = skor_total[indeks_terpilih[0]] if len(indeks_terpilih) > 0 else 1.0
    pembagi = skor_tertinggi if skor_tertinggi > 0 else 1.0

    hasil = []
    for idx in indeks_terpilih:
        baris = data_kerja.iloc[idx]
        nilai_asli = float(skor_total[idx])
        persen_match = round(min(98.9, 73.5 + (nilai_asli / pembagi) * 23.5), 1)
        hook_teks = ekstrak_hook_kontekstual(
            vektor_profil_cerita,
            matriks_cerita[idx].toarray(),
            fitur_cerita,
        )
        hasil.append(
            {
                "title": baris["title"],
                "type": baris["type"],
                "release_year": baris["release_year"],
                "rating": baris["rating"],
                "duration": baris["duration"],
                "listed_in": baris["listed_in"],
                "description": baris["description"],
                "skor_vektor": round(nilai_asli, 4),
                "persen_match": persen_match,
                "hook_alasan": hook_teks,
            }
        )
    return pd.DataFrame(hasil)


def cari_rekomendasi_berbobot(
    judul_pilihan,
    data_kerja,
    vectorizer_cerita,
    matriks_cerita,
    matriks_meta,
    bobot_cerita=0.65,
    jumlah=6,
):
    daftar_indeks = data_kerja.index[data_kerja["title"] == judul_pilihan].tolist()
    if not daftar_indeks:
        return pd.DataFrame(), pd.DataFrame()

    indeks_target = daftar_indeks[0]
    bobot_meta = 1.0 - bobot_cerita

    skor_cerita = cosine_similarity(
        matriks_cerita[indeks_target], matriks_cerita
    ).flatten()
    skor_meta = cosine_similarity(
        matriks_meta[indeks_target], matriks_meta
    ).flatten()
    skor_total = (bobot_cerita * skor_cerita) + (bobot_meta * skor_meta)

    urutan = skor_total.argsort()[::-1]
    indeks_terpilih = [idx for idx in urutan if idx != indeks_target][:jumlah]

    vektor_target = matriks_cerita[indeks_target].toarray().flatten()
    fitur_cerita = vectorizer_cerita.get_feature_names_out()

    df_rekomendasi = format_daftar_rekomendasi(
        indeks_terpilih,
        skor_total,
        data_kerja,
        vektor_target,
        matriks_cerita,
        fitur_cerita,
    )

    indeks_kata = vektor_target.argsort()[::-1][:8]
    daftar_kata = [
        {"kata_kunci": fitur_cerita[i], "bobot_tfidf": round(float(vektor_target[i]), 4)}
        for i in indeks_kata
        if vektor_target[i] > 0
    ]

    return df_rekomendasi, pd.DataFrame(daftar_kata)


def rekomendasi_berbasis_user(
    user_id,
    kumpulan_log,
    data_kerja,
    vectorizer_cerita,
    matriks_cerita,
    matriks_meta,
    jumlah=6,
):
    log_user = [item for item in kumpulan_log if item.get("user_id") == user_id]
    if not log_user:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    df_riwayat = pd.DataFrame(log_user).head(10)
    indeks_ditonton = []
    bobot_tonton = []

    for _, baris in df_riwayat.iterrows():
        cocok = data_kerja.index[data_kerja["title"] == baris["judul"]].tolist()
        if cocok:
            indeks_ditonton.append(cocok[0])
            bobot_tonton.append(max(0.2, baris["persen_selesai"] / 100.0))

    if not indeks_ditonton:
        return pd.DataFrame(), df_riwayat, pd.DataFrame()

    bobot_array = np.array(bobot_tonton).reshape(-1, 1)
    profil_cerita = np.asarray(
        (matriks_cerita[indeks_ditonton].toarray() * bobot_array).mean(axis=0)
    ).reshape(1, -1)
    profil_meta = np.asarray(
        (matriks_meta[indeks_ditonton].toarray() * bobot_array).mean(axis=0)
    ).reshape(1, -1)

    skor_cerita = cosine_similarity(profil_cerita, matriks_cerita).flatten()
    skor_meta = cosine_similarity(profil_meta, matriks_meta).flatten()
    skor_total = (0.60 * skor_cerita) + (0.40 * skor_meta)

    set_sudah_ditonton = set(indeks_ditonton)
    urutan = skor_total.argsort()[::-1]
    indeks_terpilih = [idx for idx in urutan if idx not in set_sudah_ditonton][:jumlah]

    fitur_cerita = vectorizer_cerita.get_feature_names_out()
    df_rekomendasi = format_daftar_rekomendasi(
        indeks_terpilih,
        skor_total,
        data_kerja,
        profil_cerita.flatten(),
        matriks_cerita,
        fitur_cerita,
    )

    vektor_flat = profil_cerita.flatten()
    indeks_kata = vektor_flat.argsort()[::-1][:8]
    daftar_kata = [
        {"kata_kunci": fitur_cerita[i], "bobot_tfidf": round(float(vektor_flat[i]), 4)}
        for i in indeks_kata
        if vektor_flat[i] > 0
    ]

    return df_rekomendasi, df_riwayat, pd.DataFrame(daftar_kata)


def rekomendasi_cold_start(
    daftar_minat,
    format_pilihan,
    data_kerja,
    vectorizer_cerita,
    matriks_cerita,
    vectorizer_meta,
    matriks_meta,
    jumlah=6,
):
    kamus_minat = {
        "Action": "action fight battle hero combat mission martial",
        "Adventure": "adventure journey quest expedition survival world",
        "Anime": "anime japanese spirit ninja samurai academy",
        "Comedy": "comedy funny hilarious friends stand-up humor",
        "Crime": "crime detective murder cartel heist police investigation",
        "Documentary": "documentary real true history biography investigation",
        "Drama": "drama emotional life struggle relationship family",
        "Family": "family kids children heartwarming friendship",
        "Fantasy": "fantasy magic kingdom wizard myth dragon",
        "Horror": "horror terrifying ghost haunted zombie survival",
        "Mystery": "mystery secret clue disappearance conspiracy",
        "Romance": "romance love couple relationship wedding heart",
        "Sci-Fi": "sci-fi space alien future parallel experiment cyber",
        "Thriller": "thriller suspense psychological escape danger hostage",
    }
    teks_gabungan = " ".join([kamus_minat.get(m, m.lower()) for m in daftar_minat])
    if not teks_gabungan.strip():
        teks_gabungan = "popular drama adventure story"

    vek_cerita = vectorizer_cerita.transform([teks_gabungan])
    vek_meta = vectorizer_meta.transform([teks_gabungan])

    skor_total = (
        0.65 * cosine_similarity(vek_cerita, matriks_cerita).flatten()
        + 0.35 * cosine_similarity(vek_meta, matriks_meta).flatten()
    )

    urutan = skor_total.argsort()[::-1]
    indeks_terpilih = []
    for idx in urutan:
        if format_pilihan == "Semua" or data_kerja.iloc[idx]["type"] == format_pilihan:
            indeks_terpilih.append(idx)
        if len(indeks_terpilih) >= jumlah:
            break

    fitur_cerita = vectorizer_cerita.get_feature_names_out()
    return format_daftar_rekomendasi(
        indeks_terpilih,
        skor_total,
        data_kerja,
        vek_cerita.toarray().flatten(),
        matriks_cerita,
        fitur_cerita,
    )


def uji_konsep_sinopsis_baru(
    teks_sinopsis,
    genre_target,
    data_kerja,
    vectorizer_cerita,
    matriks_cerita,
    vectorizer_meta,
    matriks_meta,
    jumlah=4,
):
    vek_cerita = vectorizer_cerita.transform([teks_sinopsis])
    vek_meta = vectorizer_meta.transform([genre_target])

    skor_cerita = cosine_similarity(vek_cerita, matriks_cerita).flatten()
    skor_meta = cosine_similarity(vek_meta, matriks_meta).flatten()
    skor_total = (0.70 * skor_cerita) + (0.30 * skor_meta)

    indeks_terpilih = skor_total.argsort()[::-1][:jumlah]
    fitur_cerita = vectorizer_cerita.get_feature_names_out()

    return format_daftar_rekomendasi(
        indeks_terpilih,
        skor_total,
        data_kerja,
        vek_cerita.toarray().flatten(),
        matriks_cerita,
        fitur_cerita,
    )