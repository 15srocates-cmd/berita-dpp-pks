from __future__ import annotations

import logging

from .config import Config
from .fetcher import Article, normalisasi
from .penyaring import mengandung

log = logging.getLogger(__name__)


def _teks(artikel: Article) -> str:
    return f"{artikel.title} {artikel.summary}"


def deteksi(artikel: Article, cfg: Config) -> bool:
    """True bila artikel membahas DPD PKS Kota Sukabumi (bukan kabupaten).

    Artikel dari feed khusus (`tag="kota"`) sudah dipastikan lewat kueri
    Google News, jadi cukup disaring dari penanda Kabupaten Sukabumi.
    Artikel dari feed umum harus menyebut PKS sekaligus penanda Kota Sukabumi.
    """
    teks = _teks(artikel)
    if mengandung(teks, cfg.kota_kabupaten):
        return False

    if artikel.tag == "kota":
        return True

    if not mengandung(teks, cfg.kota_kata):
        return False
    return mengandung(teks, cfg.kota_kota)


def bonus(artikel: Article, cfg: Config) -> int:
    """Tambah skor penting untuk berita DPD PKS Kota Sukabumi."""
    return 3 if deteksi(artikel, cfg) else 0
