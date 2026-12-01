# PKS News Digest

Bot harian yang memantau **berita dan kebijakan DPP PKS**, lalu mengirim ringkasan ke Telegram.

- Bahasa: Indonesia
- Sumber resmi: `https://pks.id/rss`
- Media nasional: Google News (mencakup detik, Kompas.tv, ANTARA, dll.) + feed Antara, CNN Indonesia, CNBC Indonesia
- Klasifikasi: model lokal gratis lewat Ollama (`qwen2.5:3b-instruct`)
- Penjadwalan: GitHub Actions, tiap hari sekitar 07.00 WIB
- Biaya: Rp 0 (GitHub Actions gratis + Ollama lokal)

## Cara kerja

1. Ambil artikel dari semua RSS (default: 8 kanal).
2. Saring khusus PKS:
   - Semua artikel dari `pks.id` dianggap terbitan DPP.
   - Artikel media nasional wajib menyebut `PKS` / `Partai Keadilan Sejahtera`.
   - Mode `pusat` (default) hanya meloloskan berita level DPP, Fraksi DPR RI, MPP, atau tokoh pusat. Berita fraksi DPRD daerah dibuang.
3. Buang artikel yang sudah pernah dikirim (`state/seen.json`).
4. Klasifikasikan dengan Ollama: kategori, ringkasan, skor penting.
5. Kirim satu atau beberapa pesan ke Telegram.

## Konfigurasi

| Variable | Default | Fungsi |
|---|---|---|
| `RSS_FEEDS` | pks.id + Google News + 4 media nasional | Daftar RSS, dipisah koma |
| `PKS_SCOPE` | `pusat` | `pusat` = hanya DPP/Fraksi DPR RI/MPP; `semua` = seluruh berita PKS |
| `PKS_KATA_KUNCI` | `PKS,Partai Keadilan Sejahtera` | Wajib muncul di berita media nasional |
| `PKS_PUSAT` | daftar penanda pusat | Kata kunci level pusat (DPP, Komisi X, nama tokoh, dll.) |
| `PKS_DAERAH` | `DPRD,DPW,DPD,...` | Penanda daerah yang dibuang saat mode `pusat` |
| `LOOKBACK_HOURS` | `48` | Jendela artikel (jam) |
| `MAX_ARTICLES` | `40` | Maksimal artikel yang diklasifikasikan |
| `TOP_PER_CATEGORY` | `4` | Maksimal artikel per kategori di pesan |
| `OLLAMA_MODEL` | `qwen2.5:3b-instruct` | Model Ollama |
| `TELEGRAM_BOT_TOKEN` | — | Token bot Telegram (Secret) |
| `TELEGRAM_CHAT_ID` | — | Chat tujuan (Secret) |
| `DRY_RUN` | `0` | `1` = cetak pesan tanpa kirim |

## Menjalankan lokal

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Uji tanpa Ollama/Telegram: hanya ambil & saring artikel
python -c "from pks_agent.config import Config; from pks_agent import fetcher, penyaring; c=Config(); a=fetcher.ambil_semua(c); print(len(a), '->', len(penyaring.saring(a,c)))"
```

Untuk menjalankan penuh secara lokal, siapkan Ollama lalu:

```bash
set DRY_RUN=1
ollama serve
python main.py
```

## Setup GitHub Actions

1. Buat repo baru, lalu push folder ini.
2. Buat bot Telegram baru lewat `@BotFather` (`/newbot`).
3. Kirim satu pesan ke bot tersebut dari akun Anda.
4. Tambahkan Secrets di repo:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID` (bisa dilihat lewat `https://api.telegram.org/bot<TOKEN>/getUpdates`)
5. Jalankan **Actions → Daily PKS News Digest → Run workflow** untuk uji.

## Catatan

- `rss.detik.com` tidak bisa diakses langsung (koneksi ditolak), jadi liputan detik diambil lewat Google News RSS.
- Google News mengembalikan tautan redirect `news.google.com`; saat diklik tetap membuka artikel aslinya.
- State disimpan sebagai cache `pks-state-*`. Hapus cache itu di **Actions → Caches** bila ingin mengirim ulang artikel lama.
