"""Recommended model manifest + inventory against Comfy folders."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

MANIFEST_PATH = Path(__file__).with_name("manifest.json")

INVENTORY_FOLDERS = (
    "checkpoints",
    "loras",
    "controlnet",
    "diffusion_models",
    "text_encoders",
    "vae",
    "clip_vision",
    "ipadapter",
)


def load_manifest() -> dict[str, Any]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if not isinstance(data.get("items"), list):
        raise ValueError("manifest.items must be a list")
    return data


def match_installed(filename_hint: str, files: list[str], *, folder_any: bool = False) -> str | None:
    """Return matched filename if installed."""
    if folder_any:
        return files[0] if files else None
    hint = (filename_hint or "").strip().lower()
    if not hint:
        return files[0] if files else None
    for name in files:
        if hint in name.lower() or name.lower() == hint:
            return name
    return None


def build_recommended(
    folders: dict[str, list[str]],
    *,
    models_root: str | None = None,
) -> list[dict[str, Any]]:
    manifest = load_manifest()
    out: list[dict[str, Any]] = []
    root = (models_root or "").strip()
    for item in manifest["items"]:
        folder = str(item.get("folder") or "")
        files = folders.get(folder) or []
        # lora_slot_example: any file in loras counts as directory ready
        folder_any = item.get("id") == "lora_slot_example"
        match = match_installed(str(item.get("filename_hint") or ""), files, folder_any=folder_any)
        hint_path = f"models/{folder}/"
        if root:
            hint_path = str(Path(root) / folder) + ("\\" if "\\" in root or (len(root) > 1 and root[1] == ":") else "/")
        out.append(
            {
                **item,
                "installed": match is not None,
                "match": match,
                "hint_path": hint_path,
                "count_in_folder": len(files),
            }
        )
    return out


def summarize_gaps(recommended: list[dict[str, Any]]) -> dict[str, Any]:
    missing = [r for r in recommended if not r.get("installed")]
    missing_pose = [r for r in missing if "tune4a_pose" in (r.get("required_for") or [])]
    return {
        "missing_count": len(missing),
        "missing_ids": [r["id"] for r in missing],
        "pose_ready": len(missing_pose) == 0,
        "has_any_checkpoint": any(
            r.get("installed") and r.get("folder") == "checkpoints" for r in recommended
        )
        or False,
    }
