from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

from . import kota
from .classifier import Label
from .config import Config, EMOJI_KATEGORI
from .fetcher import Article

WIB = ZoneInfo("Asia/Jakarta")
BATAS_PESAN = 3500


@dataclass(frozen=True)
class Item:
    artikel: Article
    label: Label


def potong(teks: str, batas: int = BATAS_PESAN) -> list[str]:
    if len(teks) <= batas:
        return [teks]

    hasil: list[str] = []
    saat_ini: str = ""
    for baris in teks.split("\n"):
        if len(saat_ini) + len(baris) + 1 > batas and saat_ini:
            hasil.append(saat_ini.rstrip())
            saat_ini = ""
        saat_ini += baris + "\n"
    if saat_ini.strip():
        hasil.append(saat_ini.rstrip())
    return hasil


def _urut(items: list[Item]) -> list[Item]:
    return sorted(
        items,
        key=lambda it: (
            -it.label.penting,
            it.artikel.published or datetime.min.replace(tzinfo=WIB),
        ),
    )


def _baris(no: int, it: Item) -> str:
    jam = it.artikel.published.astimezone(WIB).strftime("%H:%M") if it.artikel.published else "-"
    return (
        f"\n{no}. <b>{escape(it.artikel.title)}</b>\n"
        f"   ⭐ {it.label.penting}/10 · {escape(it.artikel.source)} · {jam}\n"
        f"   {escape(it.label.ringkasan)}\n"
        f'   <a href="{escape(it.artikel.link, quote=True)}">Baca artikel ↗</a>'
    )


def _blok_kota(items: list[Item], cfg: Config) -> str:
    items = _urut(items)[: cfg.kota_top]
    blok = ["\n🏙️ <b>DPD PKS KOTA SUKABUMI</b> ({})".format(len(items))]
    if not items:
        blok.append("   Belum ada berita baru.")
        return "\n".join(blok)
    for no, it in enumerate(items, 1):
        blok.append(_baris(no, it))
    return "\n".join(blok)


def susun(artikel: list[Article], label: list[Label], cfg: Config) -> list[str]:
    grup: dict[str, list[Item]] = defaultdict(list)
    item_kota: list[Item] = []
    for a, l in zip(artikel, label):
        if kota.deteksi(a, cfg):
            item_kota.append(Item(a, l))
        else:
            grup[l.kategori].append(Item(a, l))

    tanggal = datetime.now(WIB).strftime("%d %b %Y")
    total = sum(len(items) for items in grup.values()) + len(item_kota)
    bagian: list[str] = [
        "📰 <b>Berita &amp; Kebijakan DPP PKS</b>\n"
        f"🗓️ {tanggal} · ⏱️ ±07.00 WIB · 🏛️ resmi + media nasional · 🏙️ trek DPD PKS Kota Sukabumi\n"
        f"📥 {total} artikel dari {len(cfg.feeds)} kanal"
    ]

    for kategori in cfg.kategori:
        items = _urut(grup.get(kategori, []))[: cfg.top_per_category]
        if not items:
            continue

        emoji = EMOJI_KATEGORI.get(kategori, "📌")
        blok = [f"\n{emoji} <b>{escape(kategori.upper())}</b> ({len(items)})"]
        for no, it in enumerate(items, 1):
            blok.append(_baris(no, it))
        bagian.append("\n".join(blok))

    # Blok DPD PKS Kota Sukabumi selalu muncul, di akhir pesan.
    bagian.append(_blok_kota(item_kota, cfg))

    # Gabungkan blok yang masih muat agar tidak mengirim banyak pesan kecil.
    digabung: list[str] = []
    for blok in bagian:
        if digabung and len(digabung[-1]) + len(blok) + 1 <= BATAS_PESAN:
            digabung[-1] += "\n" + blok
        else:
            digabung.append(blok)

    pesan: list[str] = []
    for teks in digabung:
        pesan.extend(potong(teks))
    return pesan
