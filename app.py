import base64

import streamlit as st
from config.pengaturan import FILE_FAVICON, FILE_LOGO
from controllers.pengendali_utama import inisialisasi_state, jalankan_aplikasi
from views.halaman_web import terapkan_tema_css

st.set_page_config(
    page_title="Netflix Big Data Engine",
    page_icon=str(FILE_FAVICON) if FILE_FAVICON.exists() else None,
    layout="wide",
    initial_sidebar_state="expanded",
)

terapkan_tema_css()
inisialisasi_state()

daftar_menu = [
    ("Stream & Storage", ":material/database:"),
    ("Rekomendasi", ":material/auto_awesome:"),
    ("Analitik", ":material/insights:"),
]

if "menu_aktif" not in st.session_state:
    st.session_state.menu_aktif = daftar_menu[0][0]


def logo_base64():
    if FILE_LOGO.exists():
        return base64.b64encode(FILE_LOGO.read_bytes()).decode("ascii")
    return ""


with st.sidebar:
    logo = logo_base64()
    logo_html = (
        f'<img src="data:image/svg+xml;base64,{logo}" alt="Netflix">'
        if logo
        else "<h2 style='color:#DB0000;margin:0'>NETFLIX</h2>"
    )
    st.markdown(
        f'<div class="sb-brand">{logo_html}'
        '<div class="sb-brand-sub">Big Data Engine</div></div>'
        '<div class="sb-section">Menu Utama</div>',
        unsafe_allow_html=True,
    )

    for nama_menu, ikon in daftar_menu:
        aktif = st.session_state.menu_aktif == nama_menu
        if st.button(
            nama_menu,
            icon=ikon,
            key=f"nav_{nama_menu}",
            type="primary" if aktif else "secondary",
            use_container_width=True,
        ):
            st.session_state.menu_aktif = nama_menu
            st.rerun()

    st.markdown(
        '<div class="sidebar-footer-bottom"><span class="sb-avatar">K4</span>'
        "<span><b>Kelompok 4</b>Topik 5 · Big Data</span></div>",
        unsafe_allow_html=True,
    )

jalankan_aplikasi(st.session_state.menu_aktif)
