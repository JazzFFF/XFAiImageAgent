"""Offline pack import into comfy_models_root."""

from __future__ import annotations

import json
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from app import settings_store

PACK_MANIFEST_NAME = "xfai-models-manifest.json"


def _models_root() -> tuple[Path | None, dict[str, Any] | None]:
    raw = str(settings_store.get_value("comfy_models_root") or "").strip()
    if not raw:
        return None, {
            "ok": False,
            "error": {
                "code": "MODELS_ROOT_REQUIRED",
                "message": "请先在设置中填写 Comfy 的 models 目录（comfy_models_root）",
            },
        }
    root = Path(raw)
    if not root.is_dir():
        return None, {
            "ok": False,
            "error": {
                "code": "MODELS_ROOT_MISSING",
                "message": f"models 目录不存在：{raw}",
            },
        }
    return root.resolve(), None


def _safe_under(root: Path, target: Path) -> Path:
    resolved = target.resolve()
    if not str(resolved).startswith(str(root)):
        raise ValueError(f"路径越界：{resolved}")
    return resolved


def _copy_mapped(root: Path, src_file: Path, folder: str, filename: str | None = None) -> str:
    name = filename or src_file.name
    dest_dir = _safe_under(root, root / folder)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = _safe_under(root, dest_dir / name)
    shutil.copy2(src_file, dest)
    return str(dest)


def import_from_dir(source_dir: str) -> dict[str, Any]:
    root, err = _models_root()
    if err or root is None:
        return err or {"ok": False, "error": {"code": "MODELS_ROOT_REQUIRED", "message": "未配置"}}

    src = Path(source_dir)
    if not src.is_dir():
        return {"ok": False, "error": {"code": "SOURCE_MISSING", "message": f"源目录不存在：{source_dir}"}}

    copied: list[str] = []
    manifest_path = src / PACK_MANIFEST_NAME
    try:
        if manifest_path.is_file():
            meta = json.loads(manifest_path.read_text(encoding="utf-8"))
            files = meta.get("files") or []
            for row in files:
                folder = str(row.get("folder") or "")
                rel = str(row.get("path") or row.get("file") or "")
                if not folder or not rel:
                    continue
                fp = (src / rel).resolve()
                if not fp.is_file():
                    return {
                        "ok": False,
                        "error": {"code": "PACK_FILE_MISSING", "message": f"包内缺少文件：{rel}"},
                    }
                # ensure source file is under src
                if not str(fp).startswith(str(src.resolve())):
                    return {"ok": False, "error": {"code": "BAD_PATH", "message": "包内路径非法"}}
                copied.append(_copy_mapped(root, fp, folder, filename=Path(rel).name))
        else:
            # flat: each subdir name = comfy folder
            for child in src.iterdir():
                if child.is_dir() and not child.name.startswith("."):
                    for f in child.rglob("*"):
                        if f.is_file():
                            copied.append(_copy_mapped(root, f, child.name, filename=f.name))
                elif child.is_file() and child.suffix.lower() in {".safetensors", ".ckpt", ".pt", ".bin", ".pth"}:
                    copied.append(_copy_mapped(root, child, "checkpoints"))
    except ValueError as exc:
        return {"ok": False, "error": {"code": "BAD_PATH", "message": str(exc)}}
    except OSError as exc:
        return {"ok": False, "error": {"code": "IO_ERROR", "message": str(exc)}}

    if not copied:
        return {
            "ok": False,
            "error": {
                "code": "EMPTY_PACK",
                "message": f"未找到可导入文件。请提供 {PACK_MANIFEST_NAME} 或按 models 子目录组织。",
            },
        }
    return {
        "ok": True,
        "copied": copied,
        "count": len(copied),
        "detail": "导入完成 · 请在 Comfy 中刷新模型列表后点「重新检测」",
    }


def import_from_zip_bytes(data: bytes, filename: str = "pack.zip") -> dict[str, Any]:
    root, err = _models_root()
    if err or root is None:
        return err or {"ok": False, "error": {"code": "MODELS_ROOT_REQUIRED", "message": "未配置"}}
    if not data:
        return {"ok": False, "error": {"code": "EMPTY_PACK", "message": "上传文件为空"}}

    with tempfile.TemporaryDirectory(prefix="xfai_models_") as tmp:
        zpath = Path(tmp) / filename
        zpath.write_bytes(data)
        extract_root = Path(tmp) / "extracted"
        extract_root.mkdir()
        try:
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(extract_root)
        except zipfile.BadZipFile:
            return {"ok": False, "error": {"code": "BAD_ZIP", "message": "不是有效的 zip 包"}}
        for cand in [extract_root, *extract_root.iterdir()]:
            if cand.is_dir() and (cand / PACK_MANIFEST_NAME).is_file():
                return import_from_dir(str(cand))
        return import_from_dir(str(extract_root))
