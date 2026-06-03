"""Entry point. Runs the radar.

    python -m carradar.runner --once     # single pass of every source, then exit
    python -m carradar.runner            # watch forever, per-source intervals
    python -m carradar.runner --dry-run  # print alerts to console only
"""
from __future__ import annotations

import argparse
import logging
import time

from .config import Config
from .pipeline import ConsoleNotifier, Pipeline
from .sources.registry import build_sources
from .storage import Store


def _build_notifiers(cfg, dry_run: bool):
    if dry_run:
        return [ConsoleNotifier()]
    notifiers = []
    env = cfg.env
    alerts = getattr(cfg, "alerts", None)
    if alerts and getattr(alerts, "telegram", False):
        from .notify.telegram import TelegramNotifier
        notifiers.append(TelegramNotifier(
            env["telegram_token"], env["telegram_chat_id"],
            send_photo=getattr(alerts, "send_photo", True)))
    if alerts and getattr(alerts, "email", False):
        from .notify.email_notify import EmailNotifier
        notifiers.append(EmailNotifier(
            env["smtp_host"], env["smtp_port"], env["smtp_user"],
            env["smtp_password"], env["email_to"]))
    # console is always present so you never get silence
    notifiers.append(ConsoleNotifier())
    return notifiers


def main(argv=None):
    ap = argparse.ArgumentParser(description="CarRadar — cheap Toyota/Subaru deal radar")
    ap.add_argument("--once", action="store_true", help="one pass then exit")
    ap.add_argument("--dry-run", action="store_true", help="print to console only")
    ap.add_argument("--digest", action="store_true",
                    help="send a summary of recent matches, then exit")
    ap.add_argument("--digest-hours", type=int, default=24)
    ap.add_argument("--config", default="config.yaml")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    log = logging.getLogger("carradar")

    cfg = Config(args.config)
    store = Store(cfg.storage.db_path)
    notifiers = _build_notifiers(cfg, args.dry_run)

    if args.digest:
        from .notify.digest import build_digest
        text = build_digest(store.recent_notified(args.digest_hours), args.digest_hours)
        for n in notifiers:
            if getattr(n, "configured", False) and hasattr(n, "send_text"):
                n.send_text(text)
        store.close()
        return

    pipe = Pipeline(cfg, store, notifiers)

    sources = list(build_sources(cfg))
    if not sources:
        log.warning("No sources enabled — edit config.yaml [sources].")
        return

    active = [n.name for n in notifiers if getattr(n, "configured", False)]
    log.info("Watching %s | alerting via %s",
             ", ".join(s.name for s, _ in sources), ", ".join(active))

    if args.once:
        for source, _ in sources:
            log.info("[%s] %s", source.name, pipe.run_source(source))
        return

    next_run = {source.name: 0.0 for source, _ in sources}
    try:
        while True:
            now = time.time()
            for source, interval in sources:
                if now >= next_run[source.name]:
                    log.info("[%s] %s", source.name, pipe.run_source(source))
                    next_run[source.name] = now + interval
            time.sleep(5)
    except KeyboardInterrupt:
        log.info("Stopped.")
    finally:
        store.close()


if __name__ == "__main__":
    main()
