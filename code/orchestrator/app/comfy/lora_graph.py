"""Inject Comfy LoraLoader chain after CheckpointLoaderSimple (CAP-TUNE-05)."""

from __future__ import annotations

import copy
from typing import Any


def normalize_loras(raw: list[Any] | None, *, max_count: int = 5) -> list[dict[str, Any]]:
    """Dedupe by name, clamp strengths, cap length."""
    if not raw or not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("lora_name") or "").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        sm = item.get("strength_model")
        sc = item.get("strength_clip")
        strength_model = 0.8 if sm is None else float(sm)
        strength_clip = 0.8 if sc is None else float(sc)
        out.append(
            {
                "name": name,
                "strength_model": max(0.0, min(2.0, strength_model)),
                "strength_clip": max(0.0, min(2.0, strength_clip)),
            }
        )
        if len(out) >= max_count:
            break
    return out


def apply_loras(graph: dict[str, Any], loras: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Chain LoraLoader nodes after the first CheckpointLoaderSimple.
    Rewire KSampler.model and CLIPTextEncode.clip that pointed at the checkpoint.
    """
    if not loras:
        return graph
    g = copy.deepcopy(graph)
    ckpt_id = None
    for nid, node in g.items():
        if isinstance(node, dict) and node.get("class_type") == "CheckpointLoaderSimple":
            ckpt_id = str(nid)
            break
    if not ckpt_id:
        return g

    model_ref: list[Any] = [ckpt_id, 0]
    clip_ref: list[Any] = [ckpt_id, 1]
    last_id = ckpt_id

    for i, item in enumerate(loras):
        nid = f"lora_{i}"
        # avoid collision
        while nid in g:
            nid = f"lora_{i}_{len(g)}"
        g[nid] = {
            "class_type": "LoraLoader",
            "inputs": {
                "lora_name": item["name"],
                "strength_model": float(item["strength_model"]),
                "strength_clip": float(item["strength_clip"]),
                "model": list(model_ref),
                "clip": list(clip_ref),
            },
        }
        model_ref = [nid, 0]
        clip_ref = [nid, 1]
        last_id = nid

    # rewire consumers of checkpoint model(0) / clip(1)
    for nid, node in g.items():
        if not isinstance(node, dict) or nid == last_id or str(nid).startswith("lora_"):
            # still need to rewire non-lora nodes; skip only if this is a lora we just added
            # and its inputs already point correctly
            pass
        if not isinstance(node, dict):
            continue
        if str(nid).startswith("lora_"):
            continue
        inputs = node.setdefault("inputs", {})
        for key, val in list(inputs.items()):
            if isinstance(val, list) and len(val) >= 2 and str(val[0]) == ckpt_id:
                slot = int(val[1])
                if slot == 0:
                    inputs[key] = list(model_ref)
                elif slot == 1:
                    inputs[key] = list(clip_ref)
    return g


def count_lora_loaders(graph: dict[str, Any]) -> int:
    return sum(
        1
        for n in graph.values()
        if isinstance(n, dict) and n.get("class_type") == "LoraLoader"
    )
