# 🎬 Netflix Big Data Engine

Aplikasi analitik data raya berbasis web yang mensimulasikan alur pemrosesan data streaming secara ujung ke ujung (*end-to-end*), membandingkan arsitektur penyimpanan relasional (**SQLite**) dan non-relasional (**JSON NoSQL**), membangun sistem rekomendasi konten berbasis **NLP (TF-IDF & Cosine Similarity)**, serta memprediksi kelayakan produksi tayangan baru (*greenlight*) menggunakan **Random Forest Regressor**.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit%20Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://netflix-big-data-engine-kelompok-4.streamlit.app/)
[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/argoiman/Netflix-Big-Data-Engine-Kelompok-4)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)

---

## Tautan Aplikasi & Repositori

* **Aplikasi Web (Live Demo) :** [https://netflix-big-data-engine-kelompok-4.streamlit.app/](https://netflix-big-data-engine-kelompok-4.streamlit.app/)
* **Repositori Kode Sumber   :** [https://github.com/argoiman/Netflix-Big-Data-Engine-Kelompok-4](https://github.com/argoiman/Netflix-Big-Data-Engine-Kelompok-4)

---

## Fitur Utama Sistem

### 1. Data Ingestion, Pembersihan Otomatis & Karantina Anomali
* **Audit & Pembersihan Katalog:** Memproses dataset mentah `netflix_titles.csv` untuk menangani nilai kosong (*missing values*), menghapus duplikasi judul dan format tayangan, serta melakukan rekayasa fitur kolom turunan (`tahun_tambah`, `negara_utama`, dan `genre_utama`).
* **Simulasi Stream Real-Time & Batch:** Mendukung injeksi log tontonan secara satuan (*1 Event*), mingguan (*Batch 1 Minggu*: 1.000–3.000 log), maupun bulanan (*Batch 1 Bulan*: 5.000–10.000 log).
* **Lapisan Karantina Data (Data Quality Gate):** Menyaring ~3% data rusak (*Null Key*, durasi negatif, atau persentase penyelesaian $> 100\%$) ke berkas `log_karantina.json` agar integritas analitik tetap terjaga.

### 2. Komparasi Penyimpanan SQL vs NoSQL & Evolusi Skema
* **Benchmark Performa Read/Write:** Mengukur dan membandingkan latensi penulisan dan pembacaan agregasi dalam satuan milidetik (`ms`) antara basis data relasional **SQLite** (`netflix_sql.db`) dan penyimpanan dokumen **JSON NoSQL** (`netflix_nosql.json`) pada skala volume 25%, 50%, 75%, hingga 100%.
* **Pengujian Evolusi Skema (V1 ke V2):** Mendemonstrasikan fleksibilitas *schema-on-read* pada dokumen JSON dalam menerima atribut baru (`resolusi_video`, `skip_intro`, `kualitas_jaringan_mbps`) secara langsung dibandingkan penolakan *Schema Mismatch* pada tabel relasional SQLite berskema ketat.

### 3. Mesin Rekomendasi Konten Berbasis NLP
* **Dual TF-IDF Matrix & Cosine Similarity:** Memisahkan pembobotan vektor alur cerita (judul & sinopsis) dengan metadata produksi (genre, sutradara, dan pemeran) untuk menghitung skor kemiripan secara presisi.
* **Empat Mode Rekomendasi:**
  1. **Akun User:** Profil preferensi dinamis yang dibobotkan berdasarkan rasio penyelesaian riwayat tontonan pengguna.
  2. **Judul Mirip:** Pencarian tayangan serupa dengan rasio bobot cerita vs metadata yang dapat disesuaikan.
  3. **User Baru (Cold-Start):** Pemetaan minat genre awal pengguna baru ke dalam kamus kata kunci semantik.
  4. **Sinopsis Baru:** Evaluasi kecocokan draf sinopsis baru terhadap katalog yang sudah ada.
* **Explainable Recommendation:** Menampilkan kata kunci pemicu kecocokan (*contextual hook*) serta visualisasi bobot kata dominan TF-IDF.

### 4. Analitik Tren & Prediksi Greenlight Produksi
* **Pembaruan Katalog Dinamis:** Mendukung unggah berkas `.csv` eksternal (mode *Gabungkan* maupun *Ganti Semua*) serta ekspor data hasil filter.
* **Prediksi Retensi Random Forest:** Melatih `RandomForestRegressor` (dengan `OneHotEncoder` pada format, genre, rating, dan negara) untuk memproyeksikan tingkat penyelesaian tontonan (`completion rate`).
* **Simulasi Keputusan Produksi:** Komparasi konsep produksi *head-to-head*, simulasi pasar lintas enam negara, dan pemetaan kuadran peluang pasar (*Global Greenlight*, *Targeted Release*, atau *Niche / Licensing*).

---

## Arsitektur & Struktur Direktori

Proyek ini dibangun menggunakan pola arsitektur **Model-View-Controller (MVC)** untuk memisahkan logika pemrosesan data, pengaturan state, dan komponen antarmuka:

```text
Netflix-Big-Data-Engine-Kelompok-4/
├── app.py                          # Titik masuk utama aplikasi Streamlit & navigasi
├── requirements.txt                # Daftar dependensi pustaka Python
├── README.md                       # Dokumentasi proyek
├── .streamlit/
│   └── config.toml                 # Konfigurasi tema dan tampilan server Streamlit
├── assets/
│   └── gaya_tampilan.css           # Kustomisasi gaya antarmuka HTML/CSS
├── config/
│   ├── __init__.py
│   └── pengaturan.py               # Manajemen path direktori data, database, dan aset
├── controllers/
│   ├── __init__.py
│   └── pengendali_utama.py         # Manajemen session state, caching model, dan alur halaman
├── models/
│   ├── __init__.py
│   ├── model_ingestion.py          # Pembersihan katalog, generator log stream, & karantina
│   ├── model_penyimpanan.py        # Benchmark performa SQLite vs JSON NoSQL
│   ├── model_rekomendasi.py        # Ekstraksi vektor TF-IDF & perhitungan Cosine Similarity
│   └── model_prediksi.py           # Pelatihan Random Forest Regressor & simulasi greenlight
├── static/                         # File statis pendukung tampilan web
├── views/
│   ├── __init__.py
│   ├── halaman_web.py              # Komponen antarmuka pengguna tiga halaman utama
│   └── grafik_visual.py            # Visualisasi statistik berbasis Matplotlib & Seaborn
├── data/
│   ├── netflix_titles.csv          # Dataset mentah katalog tayangan Netflix
│   ├── katalog_bersih.csv          # Hasil pembersihan dan rekayasa fitur katalog
│   ├── log_tontonan.json           # Rekaman log interaksi tontonan pengguna
│   └── log_karantina.json          # Rekaman log anomali hasil penyaringan validasi
└── database/
    ├── netflix_sql.db              # Basis data relasional lokal SQLite
    └── netflix_nosql.json          # Penyimpanan dokumen lokal NoSQL JSON
```

---

## Teknologi yang Digunakan

| Kategori | Teknologi / Pustaka | Fungsi Utama |
| :--- | :--- | :--- |
| **Bahasa Pemrograman** | Python 3.10+ | Bahasa pemrograman inti seluruh modul sistem |
| **Web Framework** | Streamlit (`>=1.38.0`) | Antarmuka web interaktif, tata letak kolom, formulir, dan state management |
| **Manipulasi Data** | Pandas (`>=2.2.0`), NumPy (`>=1.26.0`) | Pembersihan DataFrame, agregasi, dan komputasi matriks numerik |
| **Machine Learning & NLP** | Scikit-Learn (`>=1.5.0`) | `TfidfVectorizer`, `cosine_similarity`, `OneHotEncoder`, `RandomForestRegressor` |
| **Visualisasi Data** | Matplotlib (`>=3.9.0`), Seaborn (`>=0.13.0`) | Grafik komparasi performa, tren rilis, retensi genre, dan kuadran peluang |
| **Penyimpanan Data** | SQLite3 & JSON (Built-in) | Komparasi penyimpanan relasional (SQL) dan dokumen (NoSQL) |

---

## Panduan Instalasi & Menjalankan Secara Lokal

### 1. Clone Repositori
```bash
git clone https://github.com/argoiman/Netflix-Big-Data-Engine-Kelompok-4.git
cd Netflix-Big-Data-Engine-Kelompok-4
```

### 2. Buat Virtual Environment & Instal Dependensi
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Jalankan Aplikasi Web
**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS / Linux:**
```bash
streamlit run app.py
```
Setelah server berjalan, akses aplikasi melalui browser pada alamat `http://localhost:8501`.

---

## Tim Penyusun

**Mata Kuliah           :** Data Raya dan Pemrograman  
**Topik                 :** Topik 5 Netflix Big Data Technology  
**Kelompok              :** Kelompok 4  
**Program Studi / Kelas :** Ilmu Komputer / 2025B

| No. | Nama Lengkap | NIM |
| :-: | :--- | :--- |
| 1 | BEKHYUN ADITYA | 1313625039 |
| 2 | IBRAHIM | 1313625046 |
| 3 | MUHAMAD ARGO IMAN | 1313625055 |
