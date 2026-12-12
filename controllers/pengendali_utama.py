import pandas as pd
import streamlit as st
from models.model_ingestion import (
    bangkitkan_log_awal,
    muat_dan_bersihkan_katalog,
    muat_karantina_awal,
    pastikan_dataset_tersedia,
    perbarui_katalog_dari_csv,
    suntik_log_batch,
    suntik_log_satuan,
)
from models.model_prediksi import latih_model_greenlight
from models.model_rekomendasi import bangun_mesin_rekomendasi
from views.halaman_web import (
    tampilkan_halaman_dua,
    tampilkan_halaman_satu,
    tampilkan_halaman_tiga,
)


@st.cache_data
def muat_katalog_awal():
    return muat_dan_bersihkan_katalog(gunakan_tersimpan=True)


@st.cache_resource
def muat_mesin_nlp(jumlah_katalog, judul_pertama, judul_terakhir):
    return bangun_mesin_rekomendasi(st.session_state["data_bersih"])


@st.cache_resource
def muat_mesin_greenlight(jumlah_katalog, jumlah_log_aktif, judul_terakhir):
    return latih_model_greenlight(
        st.session_state["data_bersih"], st.session_state["kumpulan_log"]
    )


def inisialisasi_state():
    if not pastikan_dataset_tersedia():
        return None, None

    data_awal, ringkasan_audit = muat_katalog_awal()
    if "data_bersih" not in st.session_state:
        st.session_state["data_bersih"] = data_awal
    if "ringkasan_audit" not in st.session_state:
        st.session_state["ringkasan_audit"] = ringkasan_audit
    if "kumpulan_log" not in st.session_state:
        st.session_state["kumpulan_log"] = bangkitkan_log_awal(
            st.session_state["data_bersih"], jumlah_log=10000
        )
    if "kumpulan_karantina" not in st.session_state:
        st.session_state["kumpulan_karantina"] = muat_karantina_awal()

    return st.session_state["data_bersih"], st.session_state["ringkasan_audit"]


def jalankan_aplikasi(menu_aktif):
    data_bersih, ringkasan_audit = inisialisasi_state()
    if data_bersih is None:
        st.error("File 'netflix_titles.csv' belum ditemukan di folder 'data/'.")
        return

    kumpulan_log = st.session_state["kumpulan_log"]
    kumpulan_karantina = st.session_state["kumpulan_karantina"]

    def proses_satuan(user_id, judul, perangkat, durasi, persen, skema_v2):
        log_baru, catatan, uji_skema = suntik_log_satuan(
            st.session_state["kumpulan_log"],
            st.session_state["data_bersih"],
            user_id,
            judul,
            perangkat,
            durasi,
            persen,
            skema_v2,
        )
        st.session_state["kumpulan_log"] = log_baru
        return catatan, uji_skema

    def proses_batch(mode, jumlah, genre, negara, corrupt):
        log_baru, karantina_baru, ringkasan = suntik_log_batch(
            st.session_state["kumpulan_log"],
            st.session_state["kumpulan_karantina"],
            st.session_state["data_bersih"],
            mode,
            jumlah,
            genre,
            negara,
            corrupt,
        )
        st.session_state["kumpulan_log"] = log_baru
        st.session_state["kumpulan_karantina"] = karantina_baru
        return ringkasan

    def proses_upload_katalog(file_csv, mode_update):
        df_baru = pd.read_csv(file_csv)
        missing_baru = df_baru.isnull().sum().to_dict()
        kosong_baru = int(df_baru.isnull().sum().sum())
        duplikat_baru = (
            int(df_baru.duplicated(subset=["title", "type"]).sum())
            if {"title", "type"}.issubset(df_baru.columns)
            else 0
        )

        katalog_terbaru = perbarui_katalog_dari_csv(
            df_baru, st.session_state["data_bersih"], mode_update
        )
        st.session_state["data_bersih"] = katalog_terbaru
        st.session_state["ringkasan_audit"] = {
            "total_awal": len(df_baru),
            "total_bersih": len(katalog_terbaru),
            "kosong_awal": kosong_baru,
            "duplikat_dihapus": duplikat_baru,
            "skor_kualitas": 100.0,
            "missing_per_kolom": missing_baru,
        }
        muat_mesin_nlp.clear()
        muat_mesin_greenlight.clear()
        return len(katalog_terbaru)

    def proses_reset_katalog():
        muat_katalog_awal.clear()
        muat_mesin_nlp.clear()
        muat_mesin_greenlight.clear()
        data_reset, audit_reset = muat_dan_bersihkan_katalog(gunakan_tersimpan=False)
        st.session_state["data_bersih"] = data_reset
        st.session_state["ringkasan_audit"] = audit_reset
        return len(data_reset)

    judul_pertama = str(data_bersih["title"].iloc[0])
    judul_terakhir = str(data_bersih["title"].iloc[-1])

    if menu_aktif == "Stream & Storage":
        tampilkan_halaman_satu(
            data_bersih,
            ringkasan_audit,
            kumpulan_log,
            kumpulan_karantina,
            proses_satuan,
            proses_batch,
        )
    elif menu_aktif == "Rekomendasi":
        (
            data_kerja,
            vectorizer_cerita,
            matriks_cerita,
            vectorizer_meta,
            matriks_meta,
        ) = muat_mesin_nlp(len(data_bersih), judul_pertama, judul_terakhir)
        tampilkan_halaman_dua(
            kumpulan_log,
            data_kerja,
            vectorizer_cerita,
            matriks_cerita,
            vectorizer_meta,
            matriks_meta,
        )
    elif menu_aktif == "Analitik":
        model_rf, encoder, pilihan_dropdown, df_kuadran = muat_mesin_greenlight(
            len(data_bersih), len(kumpulan_log), judul_terakhir
        )
        tampilkan_halaman_tiga(
            data_bersih,
            kumpulan_log,
            model_rf,
            encoder,
            pilihan_dropdown,
            df_kuadran,
            proses_upload_katalog,
            proses_reset_katalog,
        )