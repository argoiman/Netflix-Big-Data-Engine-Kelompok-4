import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib import patheffects
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch
from config.pengaturan import (
    FOLDER_FONT,
    WARNA_ABU,
    WARNA_GARIS,
    WARNA_KARTU,
    WARNA_MERAH,
    WARNA_MERAH_TUA,
    WARNA_PUTIH,
    WARNA_SEKUNDER,
)

LATAR_FIGUR = WARNA_KARTU
LATAR_PLOT = WARNA_KARTU
TEKS_UTAMA = WARNA_PUTIH
TEKS_SEKUNDER = WARNA_SEKUNDER
GARIS_GRID = WARNA_GARIS
MERAH_NETFLIX = WARNA_MERAH
MERAH_TUA = WARNA_MERAH_TUA
ABU_NETFLIX = WARNA_ABU
PUTIH = WARNA_PUTIH
ABU_TERANG = "#8A8080"

PETA_MERAH = LinearSegmentedColormap.from_list(
    "netflix_merah", [ABU_NETFLIX, MERAH_TUA, MERAH_NETFLIX]
)


def _daftarkan_font_netflix():
    if not FOLDER_FONT.exists():
        return False
    ada = False
    for berkas in FOLDER_FONT.glob("*.ttf"):
        font_manager.fontManager.addfont(str(berkas))
        ada = True
    return ada


if _daftarkan_font_netflix():
    plt.rcParams["font.family"] = ["Netflix Sans", "DejaVu Sans"]


# ---------------------------------------------------------------------------
# Utilitas warna & gaya
# ---------------------------------------------------------------------------
def _campur(warna, target, porsi):
    a, b = np.array(to_rgb(warna)), np.array(to_rgb(target))
    return tuple(a + (b - a) * porsi)


def _gelapkan(warna, porsi=0.55):
    return _campur(warna, LATAR_PLOT, porsi)


def _terangkan(warna, porsi=0.22):
    return _campur(warna, "#FFFFFF", porsi)


def warna_gradasi(nilai):
    nilai = np.asarray(nilai, dtype=float)
    if nilai.size == 0:
        return []
    rendah, tinggi = nilai.min(), nilai.max()
    skala = (nilai - rendah) / (tinggi - rendah) if tinggi > rendah else np.ones_like(nilai)
    return [PETA_MERAH(0.35 + 0.65 * s) for s in skala]


def gaya_legenda(ax, **kwargs):
    kwargs.setdefault("fontsize", 9.5)
    legenda = ax.legend(frameon=False, **kwargs)
    for teks in legenda.get_texts():
        teks.set_color(TEKS_UTAMA)
    return legenda


def terapkan_gaya_gelap(fig, ax, judul, label_x="", label_y=""):
    fig.patch.set_facecolor(LATAR_FIGUR)
    ax.set_facecolor(LATAR_PLOT)
    if judul:
        ax.set_title(
            judul, color=TEKS_UTAMA, fontsize=12.5, fontweight="bold", pad=14, loc="left"
        )
    ax.set_xlabel(label_x, color=TEKS_SEKUNDER, fontsize=10, labelpad=8)
    ax.set_ylabel(label_y, color=TEKS_SEKUNDER, fontsize=10, labelpad=8)
    ax.tick_params(colors=TEKS_SEKUNDER, labelsize=9.5, length=0, pad=6)
    ax.grid(True, linestyle=(0, (4, 4)), linewidth=0.7, alpha=0.9, color=GARIS_GRID)
    ax.set_axisbelow(True)
    for sisi in ["top", "right", "left", "bottom"]:
        ax.spines[sisi].set_visible(False)


def _label_nilai(ax, x, y, teks, ha="center", va="bottom", warna=TEKS_UTAMA, ukuran=9):
    ax.text(
        x,
        y,
        teks,
        ha=ha,
        va=va,
        color=warna,
        fontsize=ukuran,
        fontweight="bold",
        zorder=6,
        path_effects=[patheffects.withStroke(linewidth=3, foreground=LATAR_PLOT)],
    )


def gambar_batang_modern(ax, batang, warna_list, horizontal=False, radius=0.32, alpha=1.0,
                         gradasi=True, zorder=3):
    """Ganti batang kotak matplotlib dengan batang membulat bergradasi.

    Panggil setelah batas sumbu & tata letak figur final (setelah tight_layout).
    Sisi pangkal batang diperpanjang lalu terpotong sumbu, sehingga hanya ujung
    batang yang membulat.
    """
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    kotak = ax.get_window_extent()
    per_px_x = (xlim[1] - xlim[0]) / max(kotak.width, 1)
    per_px_y = (ylim[1] - ylim[0]) / max(kotak.height, 1)
    aspek = per_px_y / per_px_x

    for rect, warna in zip(batang, warna_list):
        x, y, w, h = rect.get_x(), rect.get_y(), rect.get_width(), rect.get_height()
        rect.set_visible(False)
        if w <= 0 or h <= 0:
            continue

        if horizontal:
            r_x = min(h * radius / aspek, w / 2)
            r_y = r_x * aspek
            x0, y0, lebar, tinggi = x - r_x, y, w + r_x, h
        else:
            r_x = min(w * radius, h / (2 * aspek))
            r_y = r_x * aspek
            x0, y0, lebar, tinggi = x, y - r_y, w, h + r_y

        bentuk = FancyBboxPatch(
            (x0, y0),
            lebar,
            tinggi,
            boxstyle=f"round,pad=0,rounding_size={r_x}",
            mutation_aspect=aspek,
            facecolor="none" if gradasi else warna,
            edgecolor="none",
            alpha=alpha,
            zorder=zorder,
            transform=ax.transData,
        )
        ax.add_patch(bentuk)

        if gradasi:
            peta = LinearSegmentedColormap.from_list(
                "g", [_gelapkan(warna, 0.45), warna, _terangkan(warna, 0.12)]
            )
            if horizontal:
                larik = np.linspace(0, 1, 256).reshape(1, -1)
            else:
                larik = np.linspace(0, 1, 256).reshape(-1, 1)
            gambar = ax.imshow(
                larik,
                extent=[x0, x0 + lebar, y0, y0 + tinggi],
                origin="lower",
                cmap=peta,
                aspect="auto",
                interpolation="bicubic",
                alpha=alpha,
                zorder=zorder,
            )
            gambar.set_clip_path(bentuk)

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)


def _batang_horizontal(ax, label, nilai, warna, tinggi=0.56, jalur=None):
    """Bar horizontal modern + jalur latar opsional (mis. 100%)."""
    if jalur is not None:
        jalur_batang = ax.barh(label, [jalur] * len(label), height=tinggi)
        return jalur_batang, ax.barh(label, nilai, height=tinggi)
    return None, ax.barh(label, nilai, height=tinggi)


# ---------------------------------------------------------------------------
# Grafik
# ---------------------------------------------------------------------------
def buat_grafik_audit_missing(missing_per_kolom):
    data_kosong = {k: v for k, v in missing_per_kolom.items() if v > 0}
    if not data_kosong:
        data_kosong = {"Tidak Ada Data Kosong": 0}
    urutan = sorted(data_kosong.items(), key=lambda x: x[1], reverse=True)
    kolom = [item[0] for item in urutan][::-1]
    jumlah = [item[1] for item in urutan][::-1]
    maks = max(jumlah) if max(jumlah) > 0 else 1
    total = sum(jumlah) or 1

    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    jalur, batang = _batang_horizontal(ax, kolom, jumlah, None, jalur=maks * 1.0)
    terapkan_gaya_gelap(fig, ax, "Data Kosong Sebelum Cleaning", label_x="Jumlah Baris Kosong")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, maks * 1.22)
    fig.tight_layout()

    gambar_batang_modern(ax, jalur, [ABU_NETFLIX] * len(jalur), horizontal=True,
                         alpha=0.18, gradasi=False, zorder=2)
    gambar_batang_modern(ax, batang, warna_gradasi(jumlah), horizontal=True)
    for b, n in zip(batang, jumlah):
        _label_nilai(
            ax,
            maks * 1.02,
            b.get_y() + b.get_height() / 2,
            f"{int(n):,}  ·  {n / total * 100:.0f}%",
            ha="left",
            va="center",
        )
    return fig


def buat_grafik_benchmark_storage(df_benchmark):
    urutan_volume = list(dict.fromkeys(df_benchmark["volume_label"]))
    arsitektur = [
        ("SQL (SQLite)", ABU_TERANG),
        ("NoSQL (JSON Doc)", MERAH_NETFLIX),
    ]
    metrik = [("tulis_ms", "Write"), ("baca_ms", "Read")]
    if "baca_ms" not in df_benchmark.columns:
        metrik = metrik[:1]

    fig, daftar_ax = plt.subplots(
        1, len(metrik), figsize=(9.4, 4.0), sharey=False, squeeze=False
    )
    daftar_ax = daftar_ax[0]
    posisi = np.arange(len(urutan_volume))
    lebar = 0.36
    semua_batang = []

    for ax, (kolom, nama) in zip(daftar_ax, metrik):
        nilai_maks = 0
        for i, (nama_ars, warna) in enumerate(arsitektur):
            data = (
                df_benchmark[df_benchmark["arsitektur"] == nama_ars]
                .set_index("volume_label")
                .reindex(urutan_volume)[kolom]
                .fillna(0)
            )
            geser = (i - 0.5) * (lebar + 0.04)
            batang = ax.bar(posisi + geser, data.values, width=lebar)
            semua_batang.append((ax, batang, warna, data.values))
            nilai_maks = max(nilai_maks, float(data.max()))

        terapkan_gaya_gelap(fig, ax, "", label_x="", label_y="Waktu (ms)" if ax is daftar_ax[0] else "")
        ax.set_title(f"{nama} Speed", color=TEKS_UTAMA, fontsize=11.5, fontweight="bold",
                     loc="left", pad=10)
        ax.set_xticks(posisi)
        ax.set_xticklabels([v.replace(" Log", "") for v in urutan_volume])
        ax.set_xlabel("Volume Log", color=TEKS_SEKUNDER, fontsize=9.5, labelpad=8)
        ax.grid(axis="x", visible=False)
        ax.set_ylim(0, nilai_maks * 1.25 if nilai_maks > 0 else 1)
        ax.set_xlim(-0.6, len(urutan_volume) - 0.4)

    fig.suptitle(
        "SQL vs NoSQL — Lebih Rendah = Lebih Cepat",
        color=TEKS_UTAMA, fontsize=12.5, fontweight="bold", x=0.02, ha="left", y=0.98,
    )
    penanda = [Patch(facecolor=w, label=n) for n, w in arsitektur]
    legenda = fig.legend(handles=penanda, loc="upper right", ncol=2, frameon=False,
                         fontsize=9, bbox_to_anchor=(0.99, 1.0))
    for teks in legenda.get_texts():
        teks.set_color(TEKS_UTAMA)
    fig.tight_layout(rect=(0, 0, 1, 0.93))

    for ax, batang, warna, nilai in semua_batang:
        gambar_batang_modern(ax, batang, [warna] * len(batang), radius=0.28)
        rentang = ax.get_ylim()[1]
        for b, n in zip(batang, nilai):
            _label_nilai(
                ax,
                b.get_x() + b.get_width() / 2,
                b.get_height() + rentang * 0.015,
                f"{n:.0f}",
                ukuran=8.5,
                warna=PUTIH if warna == MERAH_NETFLIX else "#D9D2D2",
            )
    return fig


def buat_grafik_tren_konten(data_filter):
    tren = (
        data_filter.groupby(["release_year", "type"])
        .size()
        .reset_index(name="Jumlah")
    )
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    warna_tipe = {"Movie": MERAH_NETFLIX, "TV Show": PUTIH}
    if not tren.empty:
        for tipe, grup in tren.groupby("type"):
            grup = grup.sort_values("release_year")
            warna = warna_tipe.get(tipe, ABU_NETFLIX)
            ax.fill_between(
                grup["release_year"],
                grup["Jumlah"],
                color=warna,
                alpha=0.16 if warna == MERAH_NETFLIX else 0.06,
                linewidth=0,
            )
            ax.plot(
                grup["release_year"],
                grup["Jumlah"],
                color=warna,
                linewidth=2.2,
                marker="o",
                markersize=3.5,
                label=tipe,
            )
        gaya_legenda(ax, loc="upper left")
        ax.set_ylim(bottom=0)
    terapkan_gaya_gelap(
        fig,
        ax,
        "Tren Rilis Konten Katalog",
        label_x="Tahun Rilis",
        label_y="Jumlah Judul",
    )
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    return fig


def buat_grafik_penyelesaian_genre(df_log):
    rata_genre = (
        df_log.groupby("genre_utama")["persen_selesai"]
        .mean()
        .sort_values(ascending=False)
        .head(8)
        .reset_index()
    )
    label = list(rata_genre["genre_utama"][::-1])
    nilai = list(rata_genre["persen_selesai"][::-1])

    fig, ax = plt.subplots(figsize=(8.2, 3.8))
    jalur, batang = _batang_horizontal(ax, label, nilai, None, tinggi=0.5, jalur=100)
    terapkan_gaya_gelap(fig, ax, "Completion Rate per Genre (%)", label_x="Rata-rata Selesai (%)")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    fig.tight_layout()

    gambar_batang_modern(ax, jalur, [ABU_NETFLIX] * len(jalur), horizontal=True,
                         radius=0.5, alpha=0.2, gradasi=False, zorder=2)
    warna = [MERAH_NETFLIX if i == len(nilai) - 1 else c for i, c in enumerate(warna_gradasi(nilai))]
    gambar_batang_modern(ax, batang, warna, horizontal=True, radius=0.5)
    for b, n in zip(batang, nilai):
        _label_nilai(ax, 101.5, b.get_y() + b.get_height() / 2, f"{n:.1f}%",
                     ha="left", va="center")
    return fig


def buat_grafik_semantik_tfidf(df_kata):
    fig, ax = plt.subplots(figsize=(8.0, 3.5))
    batang, nilai = [], []
    if not df_kata.empty:
        data_plot = df_kata.iloc[::-1]
        nilai = list(data_plot["bobot_tfidf"])
        batang = ax.barh(list(data_plot["kata_kunci"]), nilai, height=0.55)
        ax.set_xlim(0, max(nilai) * 1.18)
    terapkan_gaya_gelap(fig, ax, "Kata Kunci Dominan (Bobot TF-IDF)", label_x="Skor Bobot")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()

    if len(batang):
        gambar_batang_modern(ax, batang, warna_gradasi(nilai), horizontal=True, radius=0.45)
        rentang = ax.get_xlim()[1]
        for b, n in zip(batang, nilai):
            _label_nilai(ax, b.get_width() + rentang * 0.012, b.get_y() + b.get_height() / 2,
                         f"{n:.3f}", ha="left", va="center", ukuran=8.5)
    return fig


def buat_grafik_simulasi_negara(df_negara, label_pemenang):
    fig, ax = plt.subplots(figsize=(8.2, 3.8))
    nilai = list(df_negara["estimasi_retensi"])
    warna = [
        MERAH_NETFLIX if val >= 70 else (MERAH_TUA if val >= 60 else ABU_TERANG)
        for val in nilai
    ]
    jalur = ax.bar(df_negara["negara"], [100] * len(nilai), width=0.52)
    batang = ax.bar(df_negara["negara"], nilai, width=0.52)

    ax.axhspan(70, 100, color=MERAH_NETFLIX, alpha=0.05, zorder=0)
    ax.axhline(70, color=PUTIH, linestyle=(0, (4, 4)), linewidth=1.0, alpha=0.55, zorder=4)
    ax.text(len(nilai) - 0.5, 71.5, "Greenlight 70%", color=PUTIH, alpha=0.7,
            fontsize=8.5, ha="right", va="bottom", zorder=5)
    terapkan_gaya_gelap(
        fig,
        ax,
        f"Simulasi Negara ({label_pemenang})",
        label_y="Prediksi Retensi (%)",
    )
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    penanda = [
        Line2D([0], [0], marker="s", linestyle="", markersize=8, color=MERAH_NETFLIX, label="≥ 70% Greenlight"),
        Line2D([0], [0], marker="s", linestyle="", markersize=8, color=MERAH_TUA, label="60–70% Pertimbangkan"),
        Line2D([0], [0], marker="s", linestyle="", markersize=8, color=ABU_TERANG, label="< 60% Tahan"),
    ]
    gaya_legenda(ax, handles=penanda, loc="upper left", bbox_to_anchor=(0, 1.13),
                 ncol=3, fontsize=8.5, borderaxespad=0)
    ax.set_title(f"Simulasi Negara ({label_pemenang})", color=TEKS_UTAMA, fontsize=12.5,
                 fontweight="bold", loc="left", pad=30)
    fig.tight_layout()

    gambar_batang_modern(ax, jalur, [ABU_NETFLIX] * len(jalur), radius=0.3,
                         alpha=0.14, gradasi=False, zorder=2)
    gambar_batang_modern(ax, batang, warna, radius=0.3)
    for b, n in zip(batang, nilai):
        _label_nilai(ax, b.get_x() + b.get_width() / 2, n + 2.0, f"{n:.1f}%")
    return fig


def buat_grafik_kuadran_peluang(df_kuadran):
    fig, ax = plt.subplots(figsize=(8.2, 4.1))
    rata_stok = df_kuadran["jumlah_judul"].median()
    rata_minat = df_kuadran["rata_completion"].median()

    ax.axvline(rata_stok, color=ABU_NETFLIX, linestyle="--", linewidth=1.1)
    ax.axhline(rata_minat, color=ABU_NETFLIX, linestyle="--", linewidth=1.1)

    for _, baris in df_kuadran.iterrows():
        if baris["jumlah_judul"] <= rata_stok and baris["rata_completion"] >= rata_minat:
            warna, ukuran = MERAH_NETFLIX, 110
        elif baris["jumlah_judul"] > rata_stok and baris["rata_completion"] >= rata_minat:
            warna, ukuran = MERAH_TUA, 85
        else:
            warna, ukuran = ABU_NETFLIX, 85

        ax.scatter(
            baris["jumlah_judul"],
            baris["rata_completion"],
            color=warna,
            s=ukuran,
            alpha=0.95,
            edgecolors=PUTIH if warna == MERAH_NETFLIX else "none",
            linewidths=0.8,
        )
        ax.text(
            baris["jumlah_judul"] + 8,
            baris["rata_completion"] + 0.3,
            baris["genre_utama"][:18],
            color=TEKS_UTAMA,
            fontsize=8.2,
        )

    terapkan_gaya_gelap(
        fig,
        ax,
        "Peluang Pasar: Stok Judul vs Minat Tonton (Merah = Zona Emas Greenlight)",
        label_x="Jumlah Judul di Katalog",
        label_y="Rata-rata Completion Rate (%)",
    )
    penanda = [
        Line2D([0], [0], marker="o", linestyle="", markersize=8, color=MERAH_NETFLIX, label="Zona Emas"),
        Line2D([0], [0], marker="o", linestyle="", markersize=8, color=MERAH_TUA, label="Kompetitif"),
        Line2D([0], [0], marker="o", linestyle="", markersize=8, color=ABU_NETFLIX, label="Minat Rendah"),
    ]
    gaya_legenda(ax, handles=penanda, loc="lower right", fontsize=8.5)
    fig.tight_layout()
    return fig
