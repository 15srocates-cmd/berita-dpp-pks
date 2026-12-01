from __future__ import annotations

import os
from dataclasses import dataclass, field

GOOGLE_NEWS = "https://news.google.com/rss/search?q={q}&hl=id&gl=ID&ceid=ID:id"

# Sumber resmi DPP PKS + agregator Google News (mencakup detik, Kompas.tv,
# ANTARA, dll.) + beberapa media nasional langsung sebagai cadangan.
DEFAULT_FEEDS: tuple[str, ...] = (
    "https://pks.id/rss",
    GOOGLE_NEWS.format(q="%22DPP+PKS%22+when%3A3d"),
    GOOGLE_NEWS.format(q="%22Fraksi+PKS%22+when%3A3d"),
    GOOGLE_NEWS.format(q="PKS+when%3A3d"),
    "https://www.antaranews.com/rss/terkini.xml",
    "https://www.cnnindonesia.com/rss",
    "https://www.cnbcindonesia.com/rss",
)

# Kata kunci yang wajib muncul pada berita media nasional (bukan pks.id).
DEFAULT_KATA_KUNCI: tuple[str, ...] = ("PKS", "Partai Keadilan Sejahtera")

# Penanda level pusat (DPP, fraksi DPR RI, pimpinan pusat, tokoh nasional).
DEFAULT_PUSAT: tuple[str, ...] = (
    "DPP PKS",
    "DPP",
    "Presiden PKS",
    "Ketua DPP",
    "Sekjen PKS",
    "Sekretaris Jenderal PKS",
    "MPP PKS",
    "Majelis Pertimbangan Pusat",
    "Majelis Syura",
    "Majelis Syuro",
    "DPR",
    "DPR RI",
    "MPR",
    "Senayan",
    "Prolegnas",
    "RUU",
    "APBN",
    "RAPBN",
    "Komisi I",
    "Komisi II",
    "Komisi III",
    "Komisi IV",
    "Komisi V",
    "Komisi VI",
    "Komisi VII",
    "Komisi VIII",
    "Komisi IX",
    "Komisi X",
    "Komisi XI",
    "Komisi XII",
    "Komisi XIII",
    "Ahmad Syaikhu",
    "Sohibul Iman",
    "Mardani Ali Sera",
    "Aboe Bakar",
    "Kurniasih Mufidayati",
    "Netty Prasetiyani",
    "Eko Yuliarti",
    "Reni Astuti",
    "Nasir Djamil",
    "Syahrul Aidi",
    "Hidayat Nur Wahid",
    "Al Muzzammil",
    "Sukamta",
    "Ledia Hanifa",
    "Tifatul Sembiring",
)

# Penanda kegiatan daerah; dipakai untuk menyingkirkan berita fraksi DPRD
# daerah saat scope = pusat.
DEFAULT_DAERAH: tuple[str, ...] = (
    "DPRD",
    "DPW",
    "DPD",
    "DPTW",
    "DPTD",
    "RAPBD",
    "Pemkab",
    "Pemkot",
    "Kabupaten",
    "Bupati",
    "Wali Kota",
)

# Trek khusus DPD PKS Kota Sukabumi. Kueri Google News sengaja memakai frasa
# berkutip agar hasilnya benar-benar tentang PKS Kota Sukabumi.
DEFAULT_KOTA_FEEDS: tuple[str, ...] = (
    GOOGLE_NEWS.format(q="%22DPD+PKS+Kota+Sukabumi%22+OR+%22PKS+Kota+Sukabumi%22+when%3A7d"),
    GOOGLE_NEWS.format(q="%22PKS+Kota+Sukabumi%22+when%3A7d"),
)

# Penanda partai untuk artikel trek kota yang datang dari feed umum.
DEFAULT_KOTA_KATA: tuple[str, ...] = (
    "PKS",
    "Partai Keadilan Sejahtera",
    "DPD PKS",
    "Fraksi PKS",
    "Kader PKS",
)

# Penanda Kota Sukabumi (bukan kabupaten).
DEFAULT_KOTA_KOTA: tuple[str, ...] = (
    "Kota Sukabumi",
    "Sukabumi Kota",
    "DPD PKS Kota Sukabumi",
    "DPRD Kota Sukabumi",
    "Pemkot Sukabumi",
    "Wali Kota Sukabumi",
)

# Artikel dengan penanda ini tidak masuk trek DPD PKS Kota Sukabumi.
DEFAULT_KOTA_KABUPATEN: tuple[str, ...] = (
    "Kabupaten Sukabumi",
    "Kab. Sukabumi",
    "DPRD Kabupaten Sukabumi",
    "DPRD Kab. Sukabumi",
    "Pemkab Sukabumi",
    "Pemda Kabupaten Sukabumi",
    "Bupati Sukabumi",
)

KATEGORI: tuple[str, ...] = (
    "Kebijakan",
    "Politik",
    "Hukum",
    "Ekonomi",
    "Sosial",
    "Internal Partai",
    "Lainnya",
)

EMOJI_KATEGORI: dict[str, str] = {
    "Kebijakan": "📜",
    "Politik": "🏛️",
    "Hukum": "⚖️",
    "Ekonomi": "💰",
    "Sosial": "❤️",
    "Internal Partai": "🔄",
    "Lainnya": "📌",
}


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _daftar_env(nama: str, bawaan: tuple[str, ...]) -> tuple[str, ...]:
    raw = os.getenv(nama, "").strip()
    if not raw:
        return bawaan
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def _feeds_env() -> tuple[str, ...]:
    raw = os.getenv("RSS_FEEDS", "").strip()
    if not raw:
        return DEFAULT_FEEDS
    return tuple(url.strip() for url in raw.split(",") if url.strip())


@dataclass(frozen=True)
class Config:
    feeds: tuple[str, ...] = field(default_factory=_feeds_env)
    kategori: tuple[str, ...] = KATEGORI

    # pusat = hanya DPP/Fraksi DPR RI/MPP; semua = seluruh berita PKS
    pks_scope: str = field(default_factory=lambda: os.getenv("PKS_SCOPE", "pusat").lower())
    pks_kata_kunci: tuple[str, ...] = field(
        default_factory=lambda: _daftar_env("PKS_KATA_KUNCI", DEFAULT_KATA_KUNCI)
    )
    pks_pusat: tuple[str, ...] = field(
        default_factory=lambda: _daftar_env("PKS_PUSAT", DEFAULT_PUSAT)
    )
    pks_daerah: tuple[str, ...] = field(
        default_factory=lambda: _daftar_env("PKS_DAERAH", DEFAULT_DAERAH)
    )

    # Trek khusus DPD PKS Kota Sukabumi (tampil sebagai bagian sendiri).
    kota_feeds: tuple[str, ...] = field(
        default_factory=lambda: _daftar_env("KOTA_FEEDS", DEFAULT_KOTA_FEEDS)
    )
    kota_lookback_hours: int = field(default_factory=lambda: _int_env("KOTA_LOOKBACK_HOURS", 168))
    kota_top: int = field(default_factory=lambda: _int_env("KOTA_TOP", 5))
    kota_kata: tuple[str, ...] = field(
        default_factory=lambda: _daftar_env("KOTA_KATA", DEFAULT_KOTA_KATA)
    )
    kota_kota: tuple[str, ...] = field(
        default_factory=lambda: _daftar_env("KOTA_KOTA", DEFAULT_KOTA_KOTA)
    )
    kota_kabupaten: tuple[str, ...] = field(
        default_factory=lambda: _daftar_env("KOTA_KABUPATEN", DEFAULT_KOTA_KABUPATEN)
    )

    telegram_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    telegram_chat_id: str = field(default_factory=lambda: os.getenv("TELEGRAM_CHAT_ID", ""))

    ollama_host: str = field(
        default_factory=lambda: os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    )
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen2.5:3b-instruct"))
    ollama_timeout: int = field(default_factory=lambda: _int_env("OLLAMA_TIMEOUT", 120))

    lookback_hours: int = field(default_factory=lambda: _int_env("LOOKBACK_HOURS", 48))
    max_articles: int = field(default_factory=lambda: _int_env("MAX_ARTICLES", 40))
    top_per_category: int = field(default_factory=lambda: _int_env("TOP_PER_CATEGORY", 4))

    dry_run: bool = field(
        default_factory=lambda: os.getenv("DRY_RUN", "").lower() in {"1", "true", "ya", "yes"}
    )
    state_file: str = field(default_factory=lambda: os.getenv("STATE_FILE", "state/seen.json"))
    request_timeout: int = field(default_factory=lambda: _int_env("REQUEST_TIMEOUT", 20))

    def validate(self) -> None:
        kosong = []
        if not self.dry_run:
            if not self.telegram_token:
                kosong.append("TELEGRAM_BOT_TOKEN")
            if not self.telegram_chat_id:
                kosong.append("TELEGRAM_CHAT_ID")
        if not self.feeds:
            kosong.append("RSS_FEEDS")
        if kosong:
            raise RuntimeError("Environment variable belum diisi: " + ", ".join(kosong))
        if self.pks_scope not in {"pusat", "semua"}:
            raise RuntimeError("PKS_SCOPE harus salah satu dari: pusat, semua")
