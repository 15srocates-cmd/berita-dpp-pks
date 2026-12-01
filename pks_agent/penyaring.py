from __future__ import annotations

import re
from urllib.parse import urlparse

from .config import Config
from .fetcher import Article, normalisasi


def mengandung(teks: str, daftar: tuple[str, ...] | list[str]) -> bool:
    """Cocokkan kata kunci pada teks yang sudah dinormalisasi."""
    t = normalisasi(teks)
    for kata in daftar:
        k = normalisasi(kata)
        if not k:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", t):
            return True
    return False


def dari_sumber_resmi(artikel: Article) -> bool:
    return "pks.id" in urlparse(artikel.link).netloc


def _level_pusat(teks: str, cfg: Config) -> bool:
    if not mengandung(teks, cfg.pks_pusat):
        return False
    # Buang berita fraksi DPRD daerah, kecuali jelas menyebut level pusat.
    if mengandung(teks, cfg.pks_daerah) and not mengandung(
        teks,
        ("DPR", "MPR", "Presiden PKS", "Sekjen PKS", "Ketua DPP", "MPP", "Majelis Syura", "Majelis Syuro"),
    ):
        return False
    return True


def saring(artikel: list[Article], cfg: Config) -> list[Article]:
    hasil: list[Article] = []
    for a in artikel:
        teks = f"{a.title} {a.summary}"

        # Seluruh terbitan pks.id dianggap dikeluarkan oleh DPP.
        if dari_sumber_resmi(a):
            hasil.append(a)
            continue

        if not mengandung(teks, cfg.pks_kata_kunci):
            continue

        if cfg.pks_scope == "pusat" and not _level_pusat(teks, cfg):
            continue

        hasil.append(a)
    return hasil
