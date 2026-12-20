"""Structured file logging (CAP-PRIV-03)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from app.fs.paths import ensure_data_layout, get_logs_dir

_configured = False


class JobIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "job_id"):
            record.job_id = "-"
        if not hasattr(record, "code"):
            record.code = "-"
        return True


def setup_logging() -> Path:
    global _configured
    ensure_data_layout()
    log_dir = get_logs_dir()
    day = datetime.now(timezone.utc).astimezone().strftime("%Y%m%d")
    path = log_dir / f"orch-{day}.log"

    if _configured:
        return path

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    fmt = logging.Formatter(
        "%(asctime)s level=%(levelname)s job_id=%(job_id)s code=%(code)s msg=%(message)s"
    )
    fh = logging.FileHandler(path, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.addFilter(JobIdFilter())
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setLevel(logging.INFO)
    sh.addFilter(JobIdFilter())
    sh.setFormatter(fmt)
    root.handlers.clear()
    root.addHandler(fh)
    root.addHandler(sh)
    _configured = True
    logging.getLogger("app").info("logging ready path=%s", path, extra={"job_id": "-", "code": "LOG_READY"})
    return path


def log_event(level: int, msg: str, *, code: str = "-", job_id: str = "-") -> None:
    logging.getLogger("app").log(level, msg, extra={"job_id": job_id, "code": code})
