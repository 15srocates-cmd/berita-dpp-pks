from __future__ import annotations

import logging
import sys
from dataclasses import replace
from datetime import datetime, timezone

from pks_agent import classifier, digest, fetcher, kota, penyaring, storage, store
from pks_agent.config import Config
from pks_agent.telegram import Telegram

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("main")


def jalankan(cfg: Config) -> int:
    cfg.validate()
    started_at = datetime.now(timezone.utc)
    log.info(
        "Model: %s | feed: %d (+%d kota) | jendela: %d jam | scope: %s",
        cfg.ollama_model,
        len(cfg.feeds),
        len(cfg.kota_feeds),
        cfg.lookback_hours,
        cfg.pks_scope,
    )

    artikel = fetcher.gabungkan(
        [
            fetcher.ambil_semua(cfg, feeds=cfg.kota_feeds, jam=cfg.kota_lookback_hours, tag="kota"),
            fetcher.ambil_semua(cfg),
        ]
    )
    log.info("Total artikel terambil: %d", len(artikel))
    total_artikel = len(artikel)

    artikel_kota = [a for a in artikel if kota.deteksi(a, cfg)]
    relevan = penyaring.saring(artikel, cfg)[: cfg.max_articles]
    dipilih = {a.uid for a in relevan}
    tambahan_kota = [a for a in artikel_kota if a.uid not in dipilih]
    artikel = fetcher.urutkan(relevan + tambahan_kota)
    relevan_count = len(artikel)
    log.info(
        "Artikel PKS relevan diproses: %d (termasuk %d DPD PKS Kota Sukabumi)",
        len(artikel),
        sum(1 for a in artikel if kota.deteksi(a, cfg)),
    )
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
        hasil = klasi.klasifikasikan(a)
        tambahan = kota.bonus(a, cfg)
        if tambahan:
            hasil = replace(hasil, penting=min(10, hasil.penting + tambahan))
        label.append(hasil)

    pesan = digest.susun(baru, label, cfg)
    log.info("Pesan Telegram: %d bagian", len(pesan))

    if cfg.dry_run:
        for i, teks in enumerate(pesan, 1):
            print(f"\n--- bagian {i}/{len(pesan)} ---\n{teks}")
        log.info("DRY_RUN aktif; pesan tidak dikirim dan state tidak disimpan.")
        return 0

    if not Telegram(cfg).kirim_semua(pesan):
        log.error("Pengiriman gagal; state tidak disimpan agar bisa dicoba lagi.")
        storage.append_run(
            "dpp-pks", None, started_at, datetime.now(timezone.utc), "failure",
            total_artikel, relevan_count, len(baru), 0, "Telegram gagal",
        )
        return 1

    store.simpan(cfg.state_file, seen, [a.uid for a in baru])
    storage.append_artikel("dpp-pks", baru, label)
    storage.simpan_json("dpp-pks", baru, label)
    storage.append_run(
        "dpp-pks", None, started_at, datetime.now(timezone.utc), "success",
        total_artikel, relevan_count, len(baru), len(pesan), "",
    )
    log.info("Selesai. %d artikel disimpan ke state.", len(baru))
    return 0


if __name__ == "__main__":
    sys.exit(jalankan(Config()))
