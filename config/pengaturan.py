from pathlib import Path

DIREKTORI_UTAMA = Path(__file__).resolve().parent.parent
FOLDER_DATA = DIREKTORI_UTAMA / "data"
FOLDER_DATABASE = DIREKTORI_UTAMA / "database"
FOLDER_ASSETS = DIREKTORI_UTAMA / "assets"
FOLDER_FONT = DIREKTORI_UTAMA / "static" / "fonts"

FOLDER_DATA.mkdir(parents=True, exist_ok=True)
FOLDER_DATABASE.mkdir(parents=True, exist_ok=True)
FOLDER_ASSETS.mkdir(parents=True, exist_ok=True)

FILE_MENTAH = FOLDER_DATA / "netflix_titles.csv"
FILE_BERSIH = FOLDER_DATA / "katalog_bersih.csv.gz"
FILE_LOG_JSON = FOLDER_DATA / "log_tontonan.json"
FILE_KARANTINA_JSON = FOLDER_DATA / "log_karantina.json"

DB_SQLITE = FOLDER_DATABASE / "netflix_sql.db"
DB_NOSQL = FOLDER_DATABASE / "netflix_nosql.json"
FILE_CSS = FOLDER_ASSETS / "gaya_tampilan.css"
FILE_LOGO = FOLDER_ASSETS / "netflix_logo.svg"
FILE_LOGO_N = FOLDER_ASSETS / "netflix_n.svg"
FILE_FAVICON = FOLDER_ASSETS / "favicon.png"

# Palet warna utama (Netflix)
WARNA_MERAH = "#DB0000"
WARNA_HITAM = "#000000"
WARNA_PUTIH = "#FFFFFF"
WARNA_ABU = "#564D4D"
WARNA_MERAH_TUA = "#831010"

# Turunan palet untuk permukaan & teks
WARNA_LATAR = WARNA_HITAM
WARNA_KARTU = "#121010"
WARNA_GARIS = "#2A2424"
WARNA_TEKS = WARNA_PUTIH
WARNA_SEKUNDER = "#A39B9B"
WARNA_AKSEN = WARNA_MERAH
