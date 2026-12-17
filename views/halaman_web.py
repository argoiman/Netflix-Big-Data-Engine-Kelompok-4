import json
from collections import Counter
from datetime import datetime
from html import escape

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from config.pengaturan import FILE_CSS
from models.model_penyimpanan import (
    NAMA_TABEL_LOG,
    SKEMA_LOG_TONTONAN,
    jalankan_uji_penyimpanan,
)
from models.model_prediksi import evaluasi_satu_konsep, simulasi_lintas_negara
from models.model_rekomendasi import (
    cari_rekomendasi_berbobot,
    rekomendasi_berbasis_user,
    rekomendasi_cold_start,
    uji_konsep_sinopsis_baru,
)
from views.grafik_visual import (
    buat_grafik_audit_missing,
    buat_grafik_benchmark_storage,
    buat_grafik_kuadran_peluang,
    buat_grafik_penyelesaian_genre,
    buat_grafik_semantik_tfidf,
    buat_grafik_simulasi_negara,
    buat_grafik_tren_konten,
)


def terapkan_tema_css():
    if FILE_CSS.exists():
        with open(FILE_CSS, "r", encoding="utf-8") as berkas:
            st.markdown(f"<style>{berkas.read()}</style>", unsafe_allow_html=True)


def html_ringkas(teks_html):
    """Gabungkan HTML multiline jadi satu baris tanpa indentasi.

    Markdown menganggap baris berindentasi >= 4 spasi setelah baris kosong
    sebagai blok kode, sehingga HTML tampil sebagai teks mentah.
    """
    return "".join(baris.strip() for baris in teks_html.splitlines())


def render_html(teks_html):
    st.markdown(html_ringkas(teks_html), unsafe_allow_html=True)


def tampilkan_header(judul, subjudul, eyebrow="Dashboard"):
    render_html(
        f"""
        <div class="nf-page-header">
            <div>
                <div class="nf-page-eyebrow">{eyebrow}</div>
                <h1 class="nf-page-title">{judul}</h1>
                <div class="nf-page-sub">{subjudul}</div>
            </div>
            <div class="nf-crumb"><span class="dot"></span>Netflix &rsaquo; {judul}</div>
        </div>
        """
    )


_DEKORASI_STAT = {
    "batang": (
        '<svg width="64" height="40" viewBox="0 0 64 40">'
        + "".join(
            f'<rect x="{i * 9}" y="{40 - t}" width="5" height="{t}" rx="1.5" '
            f'fill="rgba(255,255,255,{0.45 + i * 0.07:.2f})"/>'
            for i, t in enumerate([14, 24, 18, 32, 22, 38, 28])
        )
        + "</svg>"
    ),
    "gelombang": (
        '<svg width="84" height="40" viewBox="0 0 84 40">'
        '<path d="M0 30 C10 18 18 18 26 26 S42 36 52 20 S70 4 84 12 L84 40 L0 40 Z" '
        'fill="rgba(255,255,255,0.18)"/>'
        '<path d="M0 30 C10 18 18 18 26 26 S42 36 52 20 S70 4 84 12" '
        'fill="none" stroke="rgba(255,255,255,0.85)" stroke-width="2"/></svg>'
    ),
    "garis": (
        '<svg width="84" height="40" viewBox="0 0 84 40">'
        '<path d="M0 26 C8 10 16 10 22 22 S34 36 42 22 S56 4 64 18 S78 30 84 14" '
        'fill="none" stroke="rgba(255,255,255,0.9)" stroke-width="2.2" stroke-linecap="round"/></svg>'
    ),
    "cincin": (
        '<svg width="44" height="44" viewBox="0 0 44 44">'
        '<circle cx="22" cy="22" r="17" fill="none" stroke="rgba(255,255,255,0.2)" stroke-width="5"/>'
        '<circle cx="22" cy="22" r="17" fill="none" stroke="rgba(255,255,255,0.9)" stroke-width="5" '
        'stroke-dasharray="80 107" stroke-linecap="round" transform="rotate(-90 22 22)"/></svg>'
    ),
}


def tampilkan_kartu_stat(daftar_kartu):
    """daftar_kartu: list of dict(label, nilai, sub, varian, dekorasi)."""
    isi = ""
    for kartu in daftar_kartu:
        dekorasi = _DEKORASI_STAT.get(kartu.get("dekorasi", "batang"), "")
        isi += f"""
        <div class="nf-stat nf-stat--{kartu.get('varian', 'merah')}">
            <div class="nf-stat-label">{kartu['label']}</div>
            <div class="nf-stat-body">
                <div>
                    <div class="nf-stat-value">{kartu['nilai']}</div>
                    <div class="nf-stat-sub">{kartu.get('sub', '')}</div>
                </div>
                <div class="nf-stat-deco">{dekorasi}</div>
            </div>
        </div>
        """
    jumlah = len(daftar_kartu)
    render_html(
        f'<div class="nf-stat-grid nf-stat-grid--{jumlah}">'
        f"{isi}</div>"
    )


def ringkas_sinopsis(teks, batas=175):
    teks_bersih = str(teks).strip()
    if len(teks_bersih) <= batas:
        return teks_bersih
    potong = teks_bersih[:batas].rsplit(" ", 1)[0]
    return f"{potong}..."


def tampilkan_grid_rekomendasi(df_rek):
    if df_rek.empty:
        st.info("Belum ada rekomendasi yang cocok untuk parameter ini.")
        return

    semua_kartu = "".join(
        html_kartu_rekomendasi(baris, idx + 1)
        for idx, (_, baris) in enumerate(df_rek.iterrows())
    )
    render_html(f'<div class="rek-grid">{semua_kartu}</div>')


def _bagian_alasan(alasan):
    alasan = str(alasan).strip()
    awalan = "Tema selaras:"
    if alasan.startswith(awalan):
        kata = [k.strip() for k in alasan[len(awalan):].split(",") if k.strip()]
        if kata:
            tag = "".join(f'<span class="rek-tag">{escape(k)}</span>' for k in kata)
            return f'<span class="rek-why-label">Tema selaras</span>{tag}'
    return (
        '<span class="rek-why-label">Alasan</span>'
        f'<span class="rek-why-text">{escape(alasan)}</span>'
    )


def html_kartu_rekomendasi(baris, peringkat):
    judul = escape(str(baris["title"]))
    try:
        persen = float(baris["persen_match"])
    except (TypeError, ValueError):
        persen = 0.0
    return f"""
    <div class="rek-card">
        <div class="rek-top">
            <span class="rek-rank">{peringkat:02d}</span>
            <div class="rek-head">
                <div class="rek-kicker">{escape(str(baris['type']))} &middot; {escape(str(baris['release_year']))}</div>
                <h4 class="rek-title" title="{judul}">{judul}</h4>
            </div>
            <div class="rek-score" style="--p:{persen:.0f}" title="{persen:.1f}% Match">
                <div class="rek-score-inner"><b>{persen:.0f}%</b><span>Match</span></div>
            </div>
        </div>
        <div class="rek-meta">
            <span class="rek-rating">{escape(str(baris['rating']))}</span>
            <span class="rek-dur">{escape(str(baris['duration']))}</span>
            <span class="rek-sep"></span>
            <span class="rek-genre" title="{escape(str(baris['listed_in']))}">{escape(str(baris['listed_in']))}</span>
        </div>
        <p class="rek-desc">{escape(ringkas_sinopsis(baris['description'], batas=260))}</p>
        <div class="rek-why">{_bagian_alasan(baris['hook_alasan'])}</div>
    </div>
    """


def tampilkan_judul_bagian(judul, sub=""):
    sub_html = f'<div class="nf-section-sub">{sub}</div>' if sub else ""
    render_html(
        f'<div class="nf-section-head"><div class="nf-section-title">{judul}</div>{sub_html}</div>'
    )


_IKON_TABEL = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M9 4v16"/></svg>'
)
_IKON_JAM = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
)
_GLIF_TIPE = {"TEXT": "Aa", "INTEGER": "#", "REAL": "0.0"}
_LABEL_BATASAN = {"PRIMARY KEY": ("PK", "pk"), "NOT NULL": ("NOT NULL", "nn")}


def tampilkan_skema_sql(skema_kolom, nama_tabel, jumlah_record):
    """Tampilkan skema tabel SQL sebagai kartu per kolom, bukan blok kode DDL."""
    jumlah_teks = sum(k["tipe"] == "TEXT" for k in skema_kolom)
    jumlah_angka = sum(k["tipe"] == "INTEGER" for k in skema_kolom)

    kartu_kolom = ""
    for kolom in skema_kolom:
        tipe = kolom["tipe"].upper()
        lencana = "".join(
            f'<span class="sk-flag sk-flag--{_LABEL_BATASAN.get(b, (b, "nn"))[1]}">'
            f'{_LABEL_BATASAN.get(b, (b, "nn"))[0]}</span>'
            for b in kolom["batasan"]
        )
        kelas_pk = " sk-col--pk" if "PRIMARY KEY" in kolom["batasan"] else ""
        kartu_kolom += f"""
        <div class="sk-col{kelas_pk}">
            <div class="sk-col-top">
                <span class="sk-type-ico sk-type-ico--{tipe.lower()}">{_GLIF_TIPE.get(tipe, '?')}</span>
                <span class="sk-col-name" title="{escape(kolom['kolom'])}">{escape(kolom['kolom'])}</span>
            </div>
            <div class="sk-col-tags"><span class="sk-type">{tipe}</span>{lencana}</div>
            <div class="sk-col-desc">{escape(kolom['deskripsi'])}</div>
        </div>
        """

    render_html(
        f"""
        <div class="sk-card">
            <div class="sk-head">
                <div class="sk-head-ico">{_IKON_TABEL}</div>
                <div class="sk-head-text">
                    <div class="sk-kicker">Skema Tabel SQL &middot; SQLite</div>
                    <div class="sk-title">{escape(nama_tabel)}</div>
                </div>
                <div class="sk-chips">
                    <span class="sk-chip"><b>{len(skema_kolom)}</b>&nbsp;kolom</span>
                    <span class="sk-chip"><b>{jumlah_teks}</b>&nbsp;TEXT &middot; <b>{jumlah_angka}</b>&nbsp;INTEGER</span>
                    <span class="sk-chip"><b>{jumlah_record:,}</b>&nbsp;record diuji</span>
                </div>
            </div>
            <div class="sk-grid">{kartu_kolom}</div>
            <div class="sk-foot">
                <span><span class="sk-flag sk-flag--pk">PK</span>&nbsp;Primary Key, nilai unik</span>
                <span><span class="sk-flag sk-flag--nn">NOT NULL</span>&nbsp;Wajib diisi</span>
                <span>Skema tetap (<b>schema-on-write</b>): atribut di luar kolom ini ditolak sampai tabel diubah dengan ALTER TABLE.</span>
            </div>
        </div>
        """
    )


_BULAN_SINGKAT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
_ATRIBUT_DOKUMEN_DASAR = {kolom["kolom"] for kolom in SKEMA_LOG_TONTONAN} | {"versi_skema"}
_LABEL_ATRIBUT_TAMBAHAN = {
    "resolusi_video": "Resolusi",
    "skip_intro": "Skip Intro",
    "kualitas_jaringan_mbps": "Jaringan (Mbps)",
}


def _format_waktu(teks):
    try:
        waktu = datetime.fromisoformat(str(teks))
    except ValueError:
        return escape(str(teks))
    return f"{waktu.day} {_BULAN_SINGKAT[waktu.month - 1]} {waktu.year} &middot; {waktu:%H:%M:%S}"


def _format_nilai(nilai):
    if isinstance(nilai, bool):
        return "Ya" if nilai else "Tidak"
    return escape(str(nilai))


def html_kartu_dokumen(dokumen):
    def nilai(kunci):
        return escape(str(dokumen.get(kunci, "-")))

    versi = str(dokumen.get("versi_skema", "V1")).upper()
    try:
        persen = float(dokumen.get("persen_selesai", 0))
    except (TypeError, ValueError):
        persen = 0.0
    lebar_bar = max(0.0, min(100.0, persen))

    tambahan = {k: v for k, v in dokumen.items() if k not in _ATRIBUT_DOKUMEN_DASAR}
    blok_tambahan = ""
    if tambahan:
        isi_tambahan = "".join(
            f'<span class="doc-kv"><i>{escape(_LABEL_ATRIBUT_TAMBAHAN.get(k, k))}</i>'
            f"<b>{_format_nilai(v)}</b></span>"
            for k, v in tambahan.items()
        )
        blok_tambahan = (
            '<div class="doc-extra"><div class="doc-extra-label">Atribut baru, tanpa ALTER TABLE</div>'
            f'<div class="doc-extra-list">{isi_tambahan}</div></div>'
        )

    return f"""
    <div class="doc-card doc-card--{versi.lower()}">
        <div class="doc-top">
            <span class="doc-id">{nilai('log_id')}</span>
            <span class="doc-ver doc-ver--{versi.lower()}">Skema {escape(versi)}</span>
        </div>
        <div class="doc-title" title="{nilai('judul')}">{nilai('judul')}</div>
        <div class="doc-chips">
            <span class="doc-chip doc-chip--solid">{nilai('kategori')}</span>
            <span class="doc-chip" title="{nilai('genre_utama')}">{nilai('genre_utama')}</span>
            <span class="doc-chip" title="{nilai('negara_utama')}">{nilai('negara_utama')}</span>
        </div>
        <div class="doc-progress">
            <div class="doc-progress-head"><span>Selesai ditonton</span><b>{persen:.0f}%</b></div>
            <div class="doc-bar"><span style="width:{lebar_bar:.0f}%"></span></div>
        </div>
        <div class="doc-fields">
            <div class="doc-field"><span>User</span><b title="{nilai('user_id')}">{nilai('user_id')}</b></div>
            <div class="doc-field"><span>Durasi</span><b>{nilai('durasi_menit')} menit</b></div>
            <div class="doc-field"><span>Perangkat</span><b title="{nilai('perangkat')}">{nilai('perangkat')}</b></div>
        </div>
        {blok_tambahan}
        <div class="doc-foot">
            <span class="doc-time">{_IKON_JAM}{_format_waktu(dokumen.get('waktu_akses', '-'))}</span>
            <span class="doc-show">show_id: {nilai('show_id')}</span>
        </div>
    </div>
    """


def tampilkan_dokumen_nosql(daftar_dokumen):
    if not daftar_dokumen:
        st.info("Belum ada dokumen log tontonan.")
        return
    semua_kartu = "".join(html_kartu_dokumen(dok) for dok in daftar_dokumen)
    render_html(f'<div class="doc-grid">{semua_kartu}</div>')


def tampilkan_ringkasan_karantina(kumpulan_karantina):
    """Kartu jumlah record karantina per jenis anomali."""
    total = len(kumpulan_karantina)
    if total == 0:
        return
    per_alasan = Counter(
        str(item.get("alasan_karantina", "")).split("(")[0].strip() or "Lainnya"
        for item in kumpulan_karantina
    )
    kartu = ""
    for alasan, jumlah in per_alasan.most_common():
        porsi = jumlah / total * 100
        kartu += f"""
        <div class="kar-item">
            <div class="kar-num">{jumlah:,}</div>
            <div class="kar-label">{escape(alasan)}</div>
            <div class="kar-bar"><span style="width:{porsi:.1f}%"></span></div>
            <div class="kar-pct">{porsi:.1f}% dari karantina</div>
        </div>
        """
    render_html(f'<div class="kar-grid">{kartu}</div>')


def tampilkan_halaman_satu(
    data_bersih,
    ringkasan_audit,
    kumpulan_log,
    kumpulan_karantina,
    fungsi_injeksi_satuan,
    fungsi_injeksi_batch,
):
    tampilkan_header(
        "Stream & Storage",
        "Ringkasan ingestion log tontonan, karantina data, dan performa penyimpanan",
    )

    slot_kartu = st.empty()

    area_utama, panel_kanan = st.columns([2.2, 1], gap="large")

    with panel_kanan:
        with st.container(border=True):
            st.subheader("Simulasi Stream")
            mode_injeksi = st.radio(
                "Mode Input",
                ["1 Event", "Batch 1 Minggu", "Batch 1 Bulan"],
                horizontal=True,
            )

            daftar_judul = sorted(data_bersih["title"].unique().tolist())
            indeks_def = (
                daftar_judul.index("Stranger Things")
                if "Stranger Things" in daftar_judul
                else 0
            )
            daftar_genre = ["Semua"] + sorted(
                data_bersih["genre_utama"].value_counts().head(15).index.tolist()
            )
            daftar_negara = ["Semua"] + sorted(
                data_bersih[data_bersih["negara_utama"] != "Global"]["negara_utama"]
                .value_counts()
                .head(12)
                .index.tolist()
            )

            if mode_injeksi == "1 Event":
                with st.form("form_satuan"):
                    user_id = st.text_input("User ID", value="USR-1001")
                    judul = st.selectbox("Judul", daftar_judul, index=indeks_def)
                    perangkat = st.selectbox(
                        "Perangkat", ["Smart TV", "Mobile Android", "Web", "iOS"]
                    )
                    c1, c2 = st.columns(2)
                    durasi = c1.number_input("Menit", 5, 180, 50)
                    persen = c2.number_input("Selesai (%)", 10, 100, 95)
                    skema_v2 = st.checkbox("Uji Skema V2 (Atribut Baru)")
                    kirim = st.form_submit_button("Kirim Event", use_container_width=True)

                if kirim:
                    catatan, uji_skema = fungsi_injeksi_satuan(
                        user_id, judul, perangkat, durasi, persen, skema_v2
                    )
                    st.success(f"{catatan['log_id']} tersimpan ({catatan['waktu_akses']}).")
                    if skema_v2:
                        st.info(uji_skema["nosql_status"])
                        st.error(uji_skema["sql_status"])

            elif mode_injeksi == "Batch 1 Minggu":
                with st.form("form_minggu"):
                    jml = st.slider("Jumlah Log", 1000, 3000, 1500, step=500)
                    genre = st.selectbox("Filter Genre", daftar_genre)
                    negara = st.selectbox("Filter Negara", daftar_negara)
                    corrupt = st.checkbox("Sertakan data rusak (~3%)", value=True)
                    kirim = st.form_submit_button(
                        "Jalankan Batch", use_container_width=True
                    )

                if kirim:
                    res = fungsi_injeksi_batch(
                        "Batch 1 Minggu", jml, genre, negara, corrupt
                    )
                    st.success(
                        f"{res['valid_masuk']:,} valid • {res['dikarantina']:,} karantina"
                    )

            else:
                with st.form("form_bulan"):
                    jml = st.slider("Jumlah Log", 5000, 10000, 6000, step=1000)
                    genre = st.selectbox("Filter Genre", daftar_genre, key="gb")
                    negara = st.selectbox("Filter Negara", daftar_negara, key="nb")
                    corrupt = st.checkbox(
                        "Sertakan data rusak (~3%)", value=True, key="cb"
                    )
                    kirim = st.form_submit_button(
                        "Jalankan Batch", use_container_width=True
                    )

                if kirim:
                    res = fungsi_injeksi_batch(
                        "Batch 1 Bulan", jml, genre, negara, corrupt
                    )
                    st.success(
                        f"{res['valid_masuk']:,} valid • {res['dikarantina']:,} karantina"
                    )

        with st.container(border=True):
            st.subheader("Uji Storage")
            total_log_terbaru = len(st.session_state["kumpulan_log"])
            min_slider = min(1000, total_log_terbaru)
            step_slider = max(500, (total_log_terbaru - min_slider) // 10)
            batas_uji = st.slider(
                "Volume Record",
                min_value=min_slider,
                max_value=total_log_terbaru,
                value=total_log_terbaru,
                step=step_slider,
            )
            jalankan_ulang = st.button("Uji SQL vs NoSQL", use_container_width=True)

    kunci_bench_saat_ini = (batas_uji, len(st.session_state["kumpulan_log"]))
    if (
        jalankan_ulang
        or "df_bench_cache" not in st.session_state
        or st.session_state.get("kunci_bench") != kunci_bench_saat_ini
    ):
        df_bench, skema_sql, _, metrik_bench = jalankan_uji_penyimpanan(
            data_bersih, st.session_state["kumpulan_log"], batas_uji
        )
        st.session_state["df_bench_cache"] = df_bench
        st.session_state["skema_sql_cache"] = skema_sql
        st.session_state["metrik_bench_cache"] = metrik_bench
        st.session_state["kunci_bench"] = kunci_bench_saat_ini

    df_bench = st.session_state["df_bench_cache"]
    skema_sql = st.session_state["skema_sql_cache"]
    metrik_bench = st.session_state["metrik_bench_cache"]

    with area_utama:
        tab_bench, tab_data, tab_audit = st.tabs(
            ["SQL vs NoSQL", "Stream & Karantina", "Audit Katalog"]
        )

        with tab_bench:
            b1, b2, b3, b4 = st.columns(4)
            b1.metric("Write SQL", f"{metrik_bench['rata_tulis_sql']} ms")
            b2.metric("Write NoSQL", f"{metrik_bench['rata_tulis_nosql']} ms")
            b3.metric("Read SQL", f"{metrik_bench['rata_baca_sql']} ms")
            b4.metric("Read NoSQL", f"{metrik_bench['rata_baca_nosql']} ms")

            fig_bench = buat_grafik_benchmark_storage(df_bench)
            st.pyplot(fig_bench)
            plt.close(fig_bench)

            tampilkan_skema_sql(
                SKEMA_LOG_TONTONAN,
                NAMA_TABEL_LOG,
                min(batas_uji, len(st.session_state["kumpulan_log"])),
            )
            with st.expander("Lihat Kode DDL SQL"):
                st.code(skema_sql, language="sql")

        with tab_data:
            dokumen_terbaru = st.session_state["kumpulan_log"][:4]
            tampilkan_judul_bagian(
                "Dokumen NoSQL Terbaru",
                f"{len(dokumen_terbaru)} dokumen terakhir di koleksi JSON "
                f"{NAMA_TABEL_LOG}",
            )
            tampilkan_dokumen_nosql(dokumen_terbaru)
            with st.expander("Lihat Format JSON Mentah"):
                st.code(json.dumps(dokumen_terbaru, indent=2), language="json")

            karantina_aktif = st.session_state["kumpulan_karantina"]
            tampilkan_judul_bagian(
                f"Log Anomali di Karantina ({len(karantina_aktif):,} Data)",
                "Record yang gagal validasi dan dipisahkan dari stream utama",
            )
            if karantina_aktif:
                tampilkan_ringkasan_karantina(karantina_aktif)
                st.dataframe(
                    pd.DataFrame(karantina_aktif),
                    use_container_width=True,
                    height=420,
                    hide_index=True,
                )
            else:
                st.info("Belum ada data di karantina.")

        with tab_audit:
            fig_audit = buat_grafik_audit_missing(ringkasan_audit["missing_per_kolom"])
            st.pyplot(fig_audit)
            plt.close(fig_audit)

            with st.container(border=True):
                st.subheader(f"Katalog Data Bersih ({len(data_bersih):,} Judul)")
                with st.form("form_search_katalog_bersih"):
                    col_in, col_btn = st.columns([4, 1])
                    kata_cari = col_in.text_input(
                        "Cari Judul",
                        placeholder="Ketik judul film/serial (misal: Avengers, Hunger Games, Stranger Things)...",
                        label_visibility="collapsed",
                    )
                    tombol_cari = col_btn.form_submit_button(
                        "Search", use_container_width=True
                    )

                if tombol_cari or "kata_kunci_audit" not in st.session_state:
                    st.session_state["kata_kunci_audit"] = kata_cari.strip()

                kueri_aktif = st.session_state["kata_kunci_audit"]
                df_tampil = data_bersih[
                    [
                        "show_id",
                        "title",
                        "type",
                        "release_year",
                        "rating",
                        "duration",
                        "negara_utama",
                        "genre_utama",
                    ]
                ].copy()

                if kueri_aktif:
                    df_tampil = df_tampil[
                        df_tampil["title"].str.contains(
                            kueri_aktif, case=False, na=False
                        )
                    ]
                    st.caption(
                        f"Menampilkan {len(df_tampil):,} hasil untuk pencarian: '{kueri_aktif}'"
                    )

                df_tampil = df_tampil.rename(
                    columns={
                        "show_id": "ID",
                        "title": "Judul",
                        "type": "Tipe",
                        "release_year": "Tahun",
                        "rating": "Rating",
                        "duration": "Durasi",
                        "negara_utama": "Negara",
                        "genre_utama": "Genre Utama",
                    }
                )
                st.dataframe(
                    df_tampil,
                    use_container_width=True,
                    height=320,
                    hide_index=True,
                )

    with slot_kartu.container():
        tampilkan_kartu_stat(
            [
                {
                    "label": "Katalog Bersih",
                    "nilai": f"{ringkasan_audit['total_bersih']:,}",
                    "sub": "Judul siap analisis",
                    "varian": "merah",
                    "dekorasi": "batang",
                },
                {
                    "label": "Stream Log",
                    "nilai": f"{len(st.session_state['kumpulan_log']):,}",
                    "sub": "Event tontonan aktif",
                    "varian": "tua",
                    "dekorasi": "gelombang",
                },
                {
                    "label": "Karantina",
                    "nilai": f"{len(st.session_state['kumpulan_karantina']):,}",
                    "sub": "Record anomali",
                    "varian": "abu",
                    "dekorasi": "garis",
                },
                {
                    "label": "Kualitas Data",
                    "nilai": f"{ringkasan_audit['skor_kualitas']}%",
                    "sub": "Skor kelengkapan",
                    "varian": "campur",
                    "dekorasi": "cincin",
                },
            ]
        )


def tampilkan_halaman_dua(
    kumpulan_log,
    data_kerja,
    vectorizer_cerita,
    matriks_cerita,
    vectorizer_meta,
    matriks_meta,
):
    tampilkan_header(
        "Rekomendasi & NLP",
        "Mesin rekomendasi berbasis TF-IDF untuk akun, judul serupa, user baru, dan sinopsis baru",
        eyebrow="Personalisasi",
    )

    area_utama, panel_kanan = st.columns([2.2, 1], gap="large")

    with panel_kanan:
        with st.container(border=True):
            st.subheader("Sumber Rekomendasi")
            mode_rek = st.radio(
                "Pilih Mode",
                ["Akun User", "Judul Mirip", "User Baru", "Sinopsis Baru"],
            )
            jumlah_kartu = st.selectbox("Jumlah Hasil", [4, 6], index=0)

            st.divider()

            if mode_rek == "Akun User":
                daftar_user = sorted(
                    list({item["user_id"] for item in kumpulan_log if item.get("user_id")})
                )
                idx_u = daftar_user.index("USR-1001") if "USR-1001" in daftar_user else 0
                user_aktif = st.selectbox("User ID", daftar_user, index=idx_u)

            elif mode_rek == "Judul Mirip":
                daftar_judul = sorted(data_kerja["title"].unique().tolist())
                idx_j = (
                    daftar_judul.index("Stranger Things")
                    if "Stranger Things" in daftar_judul
                    else 0
                )
                judul_aktif = st.selectbox("Tayangan Referensi", daftar_judul, index=idx_j)
                bobot_cerita = st.slider("Bobot Sinopsis", 0.0, 1.0, 0.65, 0.05)

            elif mode_rek == "User Baru":
                opsi_minat = [
                    "Action",
                    "Adventure",
                    "Anime",
                    "Comedy",
                    "Crime",
                    "Documentary",
                    "Drama",
                    "Family",
                    "Fantasy",
                    "Horror",
                    "Mystery",
                    "Romance",
                    "Sci-Fi",
                    "Thriller",
                ]
                minat_aktif = st.multiselect(
                    "Pilih Minat Genre",
                    opsi_minat,
                    default=["Action", "Sci-Fi", "Thriller"],
                )
                format_cs = st.selectbox("Format", ["Semua", "TV Show", "Movie"])

            else:
                with st.form("form_sinopsis_baru"):
                    teks_sinopsis = st.text_area(
                        "Sinopsis (Inggris)",
                        value="A detective teams up with a hacker in Seoul to stop an underground cyber syndicate.",
                        height=115,
                    )
                    genre_target = st.text_input(
                        "Genre",
                        value="Crime TV Shows, Korean TV Shows, TV Thrillers",
                    )
                    cari_sinopsis = st.form_submit_button(
                        "Cari Rekomendasi", use_container_width=True
                    )
                if cari_sinopsis or "sinopsis_aktif" not in st.session_state:
                    st.session_state["sinopsis_aktif"] = (teks_sinopsis, genre_target)

    with area_utama:
        if mode_rek == "Akun User":
            df_rek, df_riwayat, df_kata = rekomendasi_berbasis_user(
                user_aktif,
                kumpulan_log,
                data_kerja,
                vectorizer_cerita,
                matriks_cerita,
                matriks_meta,
                jumlah_kartu,
            )
            tab_hasil, tab_riwayat, tab_tfidf = st.tabs(
                ["Top Picks", "Riwayat Tonton", "Bobot Kata TF-IDF"]
            )
            with tab_hasil:
                tampilkan_grid_rekomendasi(df_rek)
            with tab_riwayat:
                st.dataframe(
                    df_riwayat[["judul", "kategori", "genre_utama", "persen_selesai", "perangkat"]],
                    use_container_width=True,
                    hide_index=True,
                )
            with tab_tfidf:
                if not df_kata.empty:
                    fig_k = buat_grafik_semantik_tfidf(df_kata)
                    st.pyplot(fig_k)
                    plt.close(fig_k)

        elif mode_rek == "Judul Mirip":
            df_rek, df_kata = cari_rekomendasi_berbobot(
                judul_aktif,
                data_kerja,
                vectorizer_cerita,
                matriks_cerita,
                matriks_meta,
                bobot_cerita,
                jumlah_kartu,
            )
            tab_hasil, tab_tfidf = st.tabs(["Hasil Mirip", "Bobot Kata TF-IDF"])
            with tab_hasil:
                tampilkan_grid_rekomendasi(df_rek)
            with tab_tfidf:
                if not df_kata.empty:
                    fig_k = buat_grafik_semantik_tfidf(df_kata)
                    st.pyplot(fig_k)
                    plt.close(fig_k)

        elif mode_rek == "User Baru":
            df_rek = rekomendasi_cold_start(
                minat_aktif,
                format_cs,
                data_kerja,
                vectorizer_cerita,
                matriks_cerita,
                vectorizer_meta,
                matriks_meta,
                jumlah_kartu,
            )
            tampilkan_grid_rekomendasi(df_rek)

        else:
            sinopsis_dipakai, genre_dipakai = st.session_state["sinopsis_aktif"]
            df_rek = uji_konsep_sinopsis_baru(
                sinopsis_dipakai,
                genre_dipakai,
                data_kerja,
                vectorizer_cerita,
                matriks_cerita,
                vectorizer_meta,
                matriks_meta,
                jumlah_kartu,
            )
            tampilkan_grid_rekomendasi(df_rek)


def tampilkan_halaman_tiga(
    data_bersih,
    kumpulan_log,
    model_rf,
    encoder,
    pilihan_dropdown,
    df_kuadran,
    fungsi_upload_katalog,
    fungsi_reset_katalog,
):
    tampilkan_header(
        "Analitik & Greenlight",
        "Tren katalog, retensi penonton, dan simulasi keputusan produksi konten",
        eyebrow="Insight",
    )

    tab_analitik = st.radio(
        "Pilih Tampilan",
        ["Tren & Retensi", "Hasil Greenlight"],
        horizontal=True,
        label_visibility="collapsed",
    )
    st.divider()

    area_utama, panel_kanan = st.columns([2.2, 1], gap="large")

    if tab_analitik == "Tren & Retensi":
        with panel_kanan:
            with st.container(border=True):
                st.subheader("Filter Katalog")
                kategori_filter = st.selectbox("Format", ["Semua", "Movie", "TV Show"])
                negara_filter = st.selectbox(
                    "Negara", ["Semua Negara"] + pilihan_dropdown["negara"]
                )
                tahun_min = min(1900, int(data_bersih["release_year"].min()))
                tahun_maks = max(2026, int(data_bersih["release_year"].max()))
                rentang_tahun = st.slider(
                    "Tahun Rilis",
                    min_value=tahun_min,
                    max_value=tahun_maks,
                    value=(tahun_min, tahun_maks),
                )

            with st.container(border=True):
                st.subheader("Update Katalog (CSV)")
                file_csv = st.file_uploader(
                    "Upload file CSV katalog film",
                    type=["csv"],
                    help="Wajib memiliki kolom 'title'. Kolom lain otomatis disesuaikan.",
                )
                mode_csv = st.radio(
                    "Metode Update",
                    ["Gabungkan", "Ganti Semua"],
                    horizontal=True,
                )
                c_up1, c_up2 = st.columns(2)
                with c_up1:
                    klik_upload = st.button("Simpan CSV", use_container_width=True)
                with c_up2:
                    klik_reset = st.button("Reset Asli", use_container_width=True)

                if klik_upload:
                    if file_csv is not None:
                        try:
                            total_baru = fungsi_upload_katalog(file_csv, mode_csv)
                            st.success(f"Katalog diperbarui: {total_baru:,} judul.")
                            st.rerun()
                        except Exception as galat:
                            st.error(f"Gagal membaca CSV: {galat}")
                    else:
                        st.warning("Pilih file CSV terlebih dahulu.")

                if klik_reset:
                    total_asli = fungsi_reset_katalog()
                    st.success(f"Kembali ke katalog awal ({total_asli:,} judul).")
                    st.rerun()

        data_filter = data_bersih[
            (data_bersih["release_year"] >= rentang_tahun[0])
            & (data_bersih["release_year"] <= rentang_tahun[1])
        ]
        df_log = pd.DataFrame(kumpulan_log)

        if kategori_filter != "Semua":
            data_filter = data_filter[data_filter["type"] == kategori_filter]
            df_log = df_log[df_log["kategori"] == kategori_filter]
        if negara_filter != "Semua Negara":
            data_filter = data_filter[data_filter["negara_utama"] == negara_filter]
            df_log = df_log[df_log["negara_utama"] == negara_filter]

        with area_utama:
            rata_selesai = (
                round(df_log["persen_selesai"].mean(), 1) if not df_log.empty else 0.0
            )
            genre_top = (
                data_filter["genre_utama"].mode()[0] if not data_filter.empty else "-"
            )
            tampilkan_kartu_stat(
                [
                    {
                        "label": "Judul Terfilter",
                        "nilai": f"{len(data_filter):,}",
                        "sub": f"Rilis {rentang_tahun[0]}–{rentang_tahun[1]}",
                        "varian": "merah",
                        "dekorasi": "batang",
                    },
                    {
                        "label": "Completion Rate",
                        "nilai": f"{rata_selesai}%",
                        "sub": "Rata-rata selesai ditonton",
                        "varian": "tua",
                        "dekorasi": "cincin",
                    },
                    {
                        "label": "Genre Dominan",
                        "nilai": f'<span style="font-size:22px">{genre_top[:20]}</span>',
                        "sub": "Genre terbanyak",
                        "varian": "abu",
                        "dekorasi": "gelombang",
                    },
                ]
            )

            fig_tren = buat_grafik_tren_konten(data_filter)
            st.pyplot(fig_tren)
            plt.close(fig_tren)

            fig_genre = buat_grafik_penyelesaian_genre(df_log)
            st.pyplot(fig_genre)
            plt.close(fig_genre)

            csv_ekspor = data_filter[
                ["show_id", "type", "title", "negara_utama", "release_year", "rating", "genre_utama"]
            ].to_csv(index=False).encode("utf-8")
            st.download_button(
                "Unduh Data Terfilter (CSV)",
                data=csv_ekspor,
                file_name="analitik_netflix.csv",
                mime="text/csv",
            )

    else:
        with panel_kanan:
            with st.container(border=True):
                st.subheader("Simulasi Produksi")
                with st.form("form_greenlight"):
                    st.caption("Konsep A")
                    kat_a = st.selectbox("Format A", pilihan_dropdown["kategori"], index=0)
                    gen_a = st.selectbox(
                        "Genre A",
                        pilihan_dropdown["genre"],
                        index=pilihan_dropdown["genre"].index("Crime TV Shows")
                        if "Crime TV Shows" in pilihan_dropdown["genre"]
                        else 0,
                    )
                    neg_a = st.selectbox(
                        "Negara A",
                        pilihan_dropdown["negara"],
                        index=pilihan_dropdown["negara"].index("South Korea")
                        if "South Korea" in pilihan_dropdown["negara"]
                        else 0,
                    )
                    rat_a = st.selectbox("Rating A", pilihan_dropdown["rating"], index=0)

                    st.divider()
                    st.caption("Konsep B")
                    kat_b = st.selectbox("Format B", pilihan_dropdown["kategori"], index=1)
                    gen_b = st.selectbox(
                        "Genre B",
                        pilihan_dropdown["genre"],
                        index=pilihan_dropdown["genre"].index("Comedies")
                        if "Comedies" in pilihan_dropdown["genre"]
                        else 1,
                    )
                    neg_b = st.selectbox(
                        "Negara B",
                        pilihan_dropdown["negara"],
                        index=pilihan_dropdown["negara"].index("United States")
                        if "United States" in pilihan_dropdown["negara"]
                        else 1,
                    )
                    rat_b = st.selectbox("Rating B", pilihan_dropdown["rating"], index=1)

                    st.form_submit_button("Bandingkan Konsep", use_container_width=True)

        with area_utama:
            hasil_a = evaluasi_satu_konsep(
                model_rf, encoder, data_bersih, kat_a, gen_a, rat_a, neg_a, 2026
            )
            hasil_b = evaluasi_satu_konsep(
                model_rf, encoder, data_bersih, kat_b, gen_b, rat_b, neg_b, 2026
            )
            a_menang = hasil_a["skor_peluang"] >= hasil_b["skor_peluang"]

            k1, k2 = st.columns(2)
            with k1:
                with st.container(border=True):
                    st.subheader(f"Konsep A {'(Unggul)' if a_menang else ''}")
                    st.write(f"**{kat_a} • {gen_a} ({neg_a})**")
                    st.metric("Estimasi Retensi", f"{hasil_a['estimasi_retensi']}%")
                    st.write(f"Status: **{hasil_a['status_keputusan']}**")
                    st.caption(hasil_a["tingkat_persaingan"])

            with k2:
                with st.container(border=True):
                    st.subheader(f"Konsep B {'(Unggul)' if not a_menang else ''}")
                    st.write(f"**{kat_b} • {gen_b} ({neg_b})**")
                    st.metric("Estimasi Retensi", f"{hasil_b['estimasi_retensi']}%")
                    st.write(f"Status: **{hasil_b['status_keputusan']}**")
                    st.caption(hasil_b["tingkat_persaingan"])

            pemenang_kat = kat_a if a_menang else kat_b
            pemenang_gen = gen_a if a_menang else gen_b
            pemenang_rat = rat_a if a_menang else rat_b
            label_pemenang = f"Konsep {'A' if a_menang else 'B'}"

            df_negara = simulasi_lintas_negara(
                model_rf, encoder, pemenang_kat, pemenang_gen, pemenang_rat, 2026
            )
            fig_neg = buat_grafik_simulasi_negara(df_negara, label_pemenang)
            st.pyplot(fig_neg)
            plt.close(fig_neg)

            fig_kuadran = buat_grafik_kuadran_peluang(df_kuadran)
            st.pyplot(fig_kuadran)
            plt.close(fig_kuadran)