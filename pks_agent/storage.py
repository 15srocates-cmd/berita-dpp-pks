from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

HEADER_ARTIKEL = [
    "Bot", "Judul", "Link", "Ringkasan", "Kategori", "Skor",
    "Sumber", "Terbit", "Dikirim", "Run ID",
]
HEADER_RUNS = [
    "Bot", "Run", "Mulai", "Selesai", "Status", "Total", "Relevan",
    "Baru", "Pesan", "Catatan",
]


def _client():
    raw = (os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON") or "").strip()
    if not raw:
        return None
    try:
        from google.oauth2.service_account import Credentials
        import gspread

        info = json.loads(raw)
        creds = Credentials.from_service_account_info(info, scopes=SCOPES)
        return gspread.authorize(creds)
    except Exception as exc:  # noqa: BLE001
        log.warning("Google Sheets: gagal inisialisasi klien: %s", exc)
        return None


def _spreadsheet():
    client = _client()
    if client is None:
        return None
    sid = (os.getenv("GOOGLE_SHEET_ID") or "").strip()
    if not sid:
        log.info("Google Sheets: GOOGLE_SHEET_ID kosong; lewati.")
        return None
    try:
        return client.open_by_key(sid)
    except Exception as exc:  # noqa: BLE001
        log.warning("Google Sheets: gagal membuka spreadsheet: %s", exc)
        return None


def _worksheet(sh, nama, header):
    try:
        return sh.worksheet(nama)
    except Exception:
        try:
            ws = sh.add_worksheet(title=nama, rows=2000, cols=len(header) + 2)
            ws.append_row(header, value_input_option="USER_ENTERED")
            return ws
        except Exception as exc:  # noqa: BLE001
            log.warning("Google Sheets: gagal membuat sheet %s: %s", nama, exc)
            return None


def append_artikel(bot, artikel, label, run_id=None):
    """Tambahkan artikel baru ke sheet 'Artikel'. Dedupe berdasarkan Link."""
    sh = _spreadsheet()
    if sh is None:
        return
    ws = _worksheet(sh, "Artikel", HEADER_ARTIKEL)
    if ws is None:
        return

    try:
        existing = set(ws.col_values(3))  # kolom Link (C)
    except Exception:  # noqa: BLE001
        existing = set()

    baris = []
    for a, l in zip(artikel, label):
        if a.link in existing:
            continue
        existing.add(a.link)
        baris.append(
            [
                bot,
                a.title,
                a.link,
                getattr(l, "ringkasan", "") or "",
                getattr(l, "kategori", "") or "",
                getattr(l, "penting", "") if getattr(l, "penting", None) is not None else "",
                a.source,
                a.published.isoformat() if a.published else "",
                datetime.now(timezone.utc).isoformat(),
                run_id if run_id is not None else "",
            ]
        )

    if baris:
        try:
            ws.append_rows(baris, value_input_option="USER_ENTERED")
            log.info("Google Sheets: %d baris artikel ditambahkan.", len(baris))
        except Exception as exc:  # noqa: BLE001
            log.warning("Google Sheets: gagal menulis artikel: %s", exc)


DATA_FILE_DEFAULT = "docs/data.json"
DATA_MAX = 2000


def simpan_json(bot, artikel, label, path=None):
    """Simpan snapshot artikel ke file JSON lokal (untuk dashboard HTML)."""
    import os

    target = path or os.getenv("DATA_FILE", DATA_FILE_DEFAULT)
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)

    existing = []
    if os.path.exists(target):
        try:
            with open(target, encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, list):
                existing = loaded
        except (OSError, ValueError):
            existing = []

    seen = {a.get("link") for a in existing if isinstance(a, dict)}
    for a, l in zip(artikel, label):
        if a.link in seen:
            continue
        seen.add(a.link)
        existing.append(
            {
                "bot": bot,
                "title": a.title,
                "link": a.link,
                "summary": getattr(l, "ringkasan", "") or a.summary or "",
                "category": getattr(l, "kategori", "") or "",
                "score": getattr(l, "penting", None),
                "source": a.source,
                "published": a.published.isoformat() if a.published else None,
                "sent": datetime.now(timezone.utc).isoformat(),
            }
        )

    existing = existing[-DATA_MAX:]
    try:
        with open(target, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
        log.info("Data JSON: %d artikel tersimpan di %s.", len(existing), target)
    except OSError as exc:
        log.warning("Data JSON: gagal menulis %s: %s", target, exc)


def append_run(bot, run_number, started_at, finished_at, status, total, relevan,
              baru, pesan, catatan=""):
    sh = _spreadsheet()
    if sh is None:
        return
    ws = _worksheet(sh, "Runs", HEADER_RUNS)
    if ws is None:
        return
    try:
        ws.append_row(
            [
                bot,
                run_number if run_number is not None else "",
                started_at.isoformat() if hasattr(started_at, "isoformat") else str(started_at),
                finished_at.isoformat() if hasattr(finished_at, "isoformat") else str(finished_at),
                status,
                total,
                relevan,
                baru,
                pesan,
                catatan,
            ],
            value_input_option="USER_ENTERED",
        )
        log.info("Google Sheets: 1 baris run ditambahkan.")
    except Exception as exc:  # noqa: BLE001
        log.warning("Google Sheets: gagal menulis run: %s", exc)
