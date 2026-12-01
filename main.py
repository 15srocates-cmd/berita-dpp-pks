from __future__ import annotations

import logging
import sys

from pks_agent import classifier, digest, fetcher, penyaring, store
from pks_agent.config import Config
from pks_agent.telegram import Telegram

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("main")


def jalankan(cfg: Config) -> int:
    cfg.validate()
    log.info(
        "Model: %s | feed: %d | jendela: %d jam | scope: %s",
        cfg.ollama_model,
        len(cfg.feeds),
        cfg.lookback_hours,
        cfg.pks_scope,
    )

    artikel = fetcher.ambil_semua(cfg)
    log.info("Total artikel terambil: %d", len(artikel))
    artikel = penyaring.saring(artikel, cfg)[: cfg.max_articles]
    log.info("Artikel PKS relevan diproses: %d", len(artikel))
    if not artikel:
        log.info("Tidak ada artikel PKS yang relevan. Selesai.")
        return 0

    seen = store.muat(cfg.state_file)
    baru = [a for a in artikel if a.uid not in seen]
    log.info("Artikel baru: %d", len(baru))
    if not baru:
        log.info("Semua artikel sudah pernah dikirim. Selesai.")
        return 0

    klasi = classifier.Klasifikator(cfg)
    if not klasi.sehat():
        raise RuntimeError(f"Ollama tidak dapat diakses di {cfg.ollama_host}")

    label = []
    for i, a in enumerate(baru, 1):
        log.info("[%d/%d] %s", i, len(baru), a.title[:70])
        label.append(klasi.klasifikasikan(a))

    pesan = digest.susun(baru, label, cfg)
    log.info("Pesan Telegram: %d bagian", len(pesan))

    if cfg.dry_run:
        for i, teks in enumerate(pesan, 1):
            print(f"\n--- bagian {i}/{len(pesan)} ---\n{teks}")
        log.info("DRY_RUN aktif; pesan tidak dikirim dan state tidak disimpan.")
        return 0

    if not Telegram(cfg).kirim_semua(pesan):
        log.error("Pengiriman gagal; state tidak disimpan agar bisa dicoba lagi.")
        return 1

    store.simpan(cfg.state_file, seen, [a.uid for a in baru])
    log.info("Selesai. %d artikel disimpan ke state.", len(baru))
    return 0


if __name__ == "__main__":
    sys.exit(jalankan(Config()))
