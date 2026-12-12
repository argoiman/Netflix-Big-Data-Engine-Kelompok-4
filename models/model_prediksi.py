import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder


def latih_model_greenlight(data_bersih, kumpulan_log):
    df_log = pd.DataFrame(kumpulan_log)
    fitur_kolom = ["kategori", "genre_utama", "rating", "negara_utama"]

    katalog_lookup = data_bersih[
        ["show_id", "rating", "release_year"]
    ].drop_duplicates("show_id")

    for kol in ["rating", "release_year"]:
        if kol in df_log.columns:
            df_log = df_log.drop(columns=[kol])

    df_latih = df_log.merge(katalog_lookup, on="show_id", how="left")
    df_latih["rating"] = df_latih["rating"].fillna("TV-MA")
    df_latih["release_year"] = df_latih["release_year"].fillna(2024)

    encoder = OneHotEncoder(handle_unknown="ignore")
    X_kat = encoder.fit_transform(df_latih[fitur_kolom]).toarray()
    X_tahun = df_latih[["release_year"]].values

    df_fitur = pd.DataFrame(X_kat)
    df_fitur["release_year"] = X_tahun
    df_fitur.columns = df_fitur.columns.astype(str)

    target = df_latih["persen_selesai"].values

    model_rf = RandomForestRegressor(n_estimators=70, max_depth=9, random_state=42)
    model_rf.fit(df_fitur, target)

    pilihan_dropdown = {
        "kategori": sorted(data_bersih["type"].unique().tolist()),
        "genre": sorted(data_bersih["genre_utama"].value_counts().head(20).index.tolist()),
        "rating": sorted(data_bersih["rating"].value_counts().head(10).index.tolist()),
        "negara": sorted(
            data_bersih[data_bersih["negara_utama"] != "Global"]["negara_utama"]
            .value_counts()
            .head(15)
            .index.tolist()
        ),
    }

    stok_genre = (
        data_bersih.groupby("genre_utama")
        .size()
        .reset_index(name="jumlah_judul")
    )
    minat_genre = (
        df_log.groupby("genre_utama")["persen_selesai"]
        .mean()
        .reset_index(name="rata_completion")
    )
    df_kuadran = stok_genre.merge(minat_genre, on="genre_utama", how="left")
    rata_global = (
        round(float(df_log["persen_selesai"].mean()), 1) if not df_log.empty else 64.0
    )
    df_kuadran["rata_completion"] = df_kuadran["rata_completion"].fillna(rata_global).round(1)
    df_kuadran = df_kuadran.sort_values("jumlah_judul", ascending=False).head(18)

    return model_rf, encoder, pilihan_dropdown, df_kuadran


def evaluasi_satu_konsep(
    model_rf, encoder, data_bersih, kategori, genre, rating, negara, tahun_rilis=2026
):
    data_uji = pd.DataFrame(
        [
            {
                "kategori": kategori,
                "genre_utama": genre,
                "rating": rating,
                "negara_utama": negara,
            }
        ]
    )
    X_kat = encoder.transform(data_uji).toarray()
    df_uji = pd.DataFrame(X_kat)
    df_uji["release_year"] = [int(tahun_rilis)]
    df_uji.columns = df_uji.columns.astype(str)

    estimasi_retensi = round(float(model_rf.predict(df_uji)[0]), 1)

    stok_sama = len(
        data_bersih[
            (data_bersih["type"] == kategori)
            & (data_bersih["genre_utama"] == genre)
        ]
    )
    if stok_sama < 80:
        status_persaingan = "Celah Pasar Tinggi (Stok Masih Jarang)"
        bonus_peluang = 6.0
    elif stok_sama < 250:
        status_persaingan = "Persaingan Moderat (Seimbang)"
        bonus_peluang = 2.0
    else:
        status_persaingan = "Pasar Padat (Kompetisi Tinggi)"
        bonus_peluang = -3.0

    skor_peluang = round(min(99.0, max(25.0, estimasi_retensi + bonus_peluang)), 1)

    if skor_peluang >= 70.0:
        keputusan = "GLOBAL GREENLIGHT"
    elif skor_peluang >= 60.0:
        keputusan = "TARGETED RELEASE"
    else:
        keputusan = "NICHE / LICENSING"

    return {
        "estimasi_retensi": estimasi_retensi,
        "skor_peluang": skor_peluang,
        "status_keputusan": keputusan,
        "stok_katalog": stok_sama,
        "tingkat_persaingan": status_persaingan,
    }


def simulasi_lintas_negara(
    model_rf, encoder, kategori, genre, rating, tahun_rilis=2026
):
    negara_kandidat = [
        "South Korea",
        "United States",
        "Japan",
        "United Kingdom",
        "Spain",
        "India",
    ]
    hasil_simulasi = []
    for neg in negara_kandidat:
        data_uji = pd.DataFrame(
            [
                {
                    "kategori": kategori,
                    "genre_utama": genre,
                    "rating": rating,
                    "negara_utama": neg,
                }
            ]
        )
        X_kat = encoder.transform(data_uji).toarray()
        df_uji = pd.DataFrame(X_kat)
        df_uji["release_year"] = [int(tahun_rilis)]
        df_uji.columns = df_uji.columns.astype(str)

        pred = round(float(model_rf.predict(df_uji)[0]), 1)
        hasil_simulasi.append(
            {
                "negara": neg,
                "estimasi_retensi": pred,
                "status": "Greenlight"
                if pred >= 70.0
                else ("Menengah" if pred >= 60.0 else "Rendah"),
            }
        )

    return pd.DataFrame(hasil_simulasi).sort_values(
        "estimasi_retensi", ascending=False
    )