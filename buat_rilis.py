from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

import requests

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b-instruct")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "180"))

RILIS_DIR = os.getenv("RILIS_DIR", "docs/rilis").strip() or "docs/rilis"
IS_DRAFT = os.getenv("RILIS_DRAFT", "true").strip().lower() in {"1", "true", "ya", "yes"}

NADA_DESC = {
    "mendukung": "mendukung dan positif terhadap isu yang dibahas",
    "netral": "informatif dan tidak memihak, menyajikan fakta",
    "kontra": "menolak atau mengkritik isu yang dibahas",
    "kritis": "analitis dan kritis, menyoroti kelemahan atau risiko",
    "apresiatif": "mengapresiasi dan berterima kasih atas hal positif",
}

RAW_URLS = {
    "dpp-pks": "https://raw.githubusercontent.com/15srocates-cmd/berita-dpp-pks/main/docs/data.json",
    "sukabumi": "https://raw.githubusercontent.com/15srocates-cmd/news-agent/main/docs/data.json",
}


def muat_artikel(sumber: str, hari: int, links: list[str] | None = None) -> list[dict]:
    if sumber == "semua":
        keys = ["dpp-pks", "sukabumi"]
    else:
        keys = [sumber]
    batas = datetime.now(timezone.utc) - timedelta(days=hari)
    hasil = []
    seen = set()
    for k in keys:
        try:
            r = requests.get(RAW_URLS[k], timeout=30)
            r.raise_for_status()
            data = r.json()
        except Exception as exc:  # noqa: BLE001
            print(f"Gagal ambil {k}: {exc}", file=sys.stderr)
            continue
        for a in data:
            if not isinstance(a, dict):
                continue
            sent = a.get("sent")
            if sent:
                try:
                    dt = datetime.fromisoformat(sent.replace("Z", "+00:00"))
                except ValueError:
                    dt = None
                if dt is not None and dt < batas:
                    continue
            key = a.get("link") or a.get("title")
            if key in seen:
                continue
            seen.add(key)
            hasil.append(a)

    if links:
        linkset = set(links)
        hasil = [a for a in hasil if a.get("link") in linkset]
    return hasil


def filter_topik(artikel: list[dict], topik: str) -> list[dict]:
    if not topik.strip():
        return artikel
    kata = [w for w in topik.lower().split() if len(w) > 2]
    if not kata:
        return artikel
    cocok = []
    for a in artikel:
        teks = f"{a.get('title','')} {a.get('summary','')}".lower()
        if any(k in teks for k in kata):
            cocok.append(a)
    return cocok if cocok else artikel


def panggil_ollama(prompt_sistem: str, prompt_user: str) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "messages": [
            {"role": "system", "content": prompt_sistem},
            {"role": "user", "content": prompt_user},
        ],
        "options": {"temperature": 0.4, "num_predict": 900},
    }
    r = requests.post(f"{OLLAMA_HOST}/api/chat", json=payload, timeout=OLLAMA_TIMEOUT)
    r.raise_for_status()
    data = r.json()
    return (data.get("message", {}).get("content") or "").strip()


def buat_prompt(topik: str, nada: str, artikel: list[dict]) -> tuple[str, str]:
    nada_desc = NADA_DESC.get(nada, nada)
    tanggal = datetime.now(timezone.utc).astimezone().strftime("%d %B %Y")
    daftar = []
    for i, a in enumerate(artikel[:12], 1):
        judul = a.get("title", "")
        ringk = (a.get("summary") or "")[:180]
        sumber = a.get("source", "")
        daftar.append(f"{i}. {judul} ({sumber})\n   {ringk}")
    berita = "\n".join(daftar) if daftar else "(tidak ada berita acuan)"

    status = "DRAFT" if IS_DRAFT else "FINAL"
    sistem = (
        "Kamu adalah juru bicara resmi DPD PKS Kota Sukabumi (Partai Keadilan Sejahtera). "
        "Tugasmu menulis rilis pers resmi dalam Bahasa Indonesia yang formal, sopan, dan terstruktur. "
        f"Nada rilis: {nada_desc}. "
        "Jangan mengarang fakta di luar berita acuan yang diberikan. "
        "Format keluaran HARUS Markdown dengan struktur:\n"
        "# [Judul rilis pers]\n\n"
        f"**DPD PKS Kota Sukabumi** — {tanggal}\n\n"
        "## Pernyataan\n[2-3 paragraf]\n\n"
        "## Poin-poin\n- ...\n\n"
        "## Penutup\n[1 paragraf]\n\n"
        "**Kontak:** DPD PKS Kota Sukabumi"
    )
    pengguna = (
        f"Topik rilis: {topik or 'Perkembangan terkini PKS'}\n"
        f"Nada: {nada}\n"
        f"Status: {status}\n\n"
        f"Berita acuan:\n{berita}\n\n"
        "Tulis rilis pers sesuai format. Pastikan nada konsisten."
    )
    return sistem, pengguna


def slug(teks: str) -> str:
    teks = re.sub(r"[^a-zA-Z0-9]+", "-", teks).strip("-").lower()
    return teks[:40] or "rilis"


def main() -> int:
    topik = os.getenv("RILIS_TOPIK", "").strip()
    nada = os.getenv("RILIS_NADA", "netral").strip().lower()
    sumber = os.getenv("RILIS_SUMBER", "semua").strip().lower()
    hari = int(os.getenv("RILIS_HARI", "7"))
    artikel_links_raw = os.getenv("RILIS_ARTIKEL", "").strip()
    links = [x.strip() for x in artikel_links_raw.split(",") if x.strip()] or None

    if nada not in NADA_DESC:
        print(f"Nada tidak dikenal: {nada}. Pakai 'netral'.", file=sys.stderr)
        nada = "netral"

    artikel = muat_artikel(sumber, hari, links)
    if links:
        print(f"Filter artikel manual: {len(artikel)} dari {len(links)} link")
    artikel = filter_topik(artikel, topik) if not links else artikel
    print(f"Artikel acuan: {len(artikel)} (sumber={sumber}, hari={hari})")

    sistem, pengguna = buat_prompt(topik, nada, artikel)
    try:
        isi = panggil_ollama(sistem, pengguna)
    except Exception as exc:  # noqa: BLE001
        print(f"Gagal memanggil Ollama: {exc}", file=sys.stderr)
        return 1

    if not isi:
        print("Ollama mengembalikan kosong.", file=sys.stderr)
        return 1

    isi = isi.replace("[tanggal hari ini]", datetime.now(timezone.utc).astimezone().strftime("%d %B %Y"))

    judul = topik or "Rilis Pers DPD PKS Kota Sukabumi"
    for baris in isi.splitlines():
        if baris.startswith("# "):
            judul = baris[2:].strip()
            break

    now = datetime.now(timezone.utc)
    prefix = "draft_" if IS_DRAFT else ""
    nama_file = f"{prefix}{now.strftime('%Y%m%d_%H%M')}_{slug(topik or 'rilis')}.md"

    target_dir = os.path.join(RILIS_DIR, "drafts") if IS_DRAFT else RILIS_DIR
    os.makedirs(target_dir, exist_ok=True)
    path = os.path.join(target_dir, nama_file)
    with open(path, "w", encoding="utf-8") as f:
        f.write(isi + "\n")

    index_dir = target_dir
    index_path = os.path.join(index_dir, "index.json")
    index = []
    if os.path.exists(index_path):
        try:
            with open(index_path, encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, list):
                index = loaded
        except (OSError, ValueError):
            index = []

    status = "draft" if IS_DRAFT else "final"
    index.append(
        {
            "file": nama_file,
            "title": judul,
            "topic": topik or "",
            "tone": nada,
            "source": sumber,
            "status": status,
            "created": now.isoformat(),
            "preview": (isi.replace("#", "").strip()[:220]),
        }
    )
    index = index[-200:]
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    print(f"Rilis tersimpan ({status}): {path}")
    print(f"Index: {index_path} ({len(index)} entri)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
