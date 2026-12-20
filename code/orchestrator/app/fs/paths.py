"""Library root and project directory layout."""

from __future__ import annotations

import os
from pathlib import Path

# Default: repo-adjacent data/ under portable-style layout during dev
_REPO_ROOT = Path(__file__).resolve().parents[3]  # code/
_DEFAULT_DATA = _REPO_ROOT.parent / "data"


def get_data_root() -> Path:
    env = os.environ.get("XFAI_DATA_ROOT")
    if env:
        return Path(env)
    return _DEFAULT_DATA


def get_db_path() -> Path:
    return get_data_root() / "app.db"


def get_logs_dir() -> Path:
    return get_data_root() / "logs"


def ensure_data_layout() -> Path:
    root = get_data_root()
    root.mkdir(parents=True, exist_ok=True)
    (root / "logs").mkdir(exist_ok=True)
    (root / "projects").mkdir(exist_ok=True)
    return root


def project_dir(project_id: str) -> Path:
    return get_data_root() / "projects" / project_id


def ensure_project_layout(project_id: str) -> Path:
    root = project_dir(project_id)
    (root / "assets" / "raw").mkdir(parents=True, exist_ok=True)
    (root / "assets" / "exports").mkdir(parents=True, exist_ok=True)
    (root / "masks").mkdir(parents=True, exist_ok=True)
    (root / "refs").mkdir(parents=True, exist_ok=True)
    (root / "meta").mkdir(parents=True, exist_ok=True)
    return root


def probe_writable(path: Path) -> tuple[bool, str]:
    """Return (ok, chinese_detail). CAP-PRIV-05."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".xfai_write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True, "可写"
    except PermissionError:
        return False, f"无写入权限：{path}。请更换库根或调整文件夹权限后重试。"
    except OSError as exc:
        return False, f"无法使用该路径：{path}（{exc}）。请检查盘符是否存在、是否只读。"
