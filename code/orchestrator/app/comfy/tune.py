"""W-Tune-1 · normalize generation tune params (CAP-TUNE-01)."""

from __future__ import annotations

from typing import Any

# Common Comfy KSampler names; unknown values still passed through after strip.
KNOWN_SAMPLERS = (
    "euler",
    "euler_ancestral",
    "heun",
    "dpm_2",
    "dpm_2_ancestral",
    "dpmpp_2m",
    "dpmpp_2m_sde",
    "dpmpp_sde",
    "ddim",
    "uni_pc",
)

KNOWN_SCHEDULERS = (
    "normal",
    "karras",
    "exponential",
    "sgm_uniform",
    "simple",
    "ddim_uniform",
)


def normalize_tune(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Clamp and clean tune dict; omit unset keys."""
    if not raw or not isinstance(raw, dict):
        return {}
    out: dict[str, Any] = {}
    if raw.get("steps") is not None:
        out["steps"] = max(1, min(50, int(raw["steps"])))
    if raw.get("cfg") is not None:
        out["cfg"] = max(1.0, min(20.0, float(raw["cfg"])))
    if raw.get("sampler_name"):
        name = str(raw["sampler_name"]).strip()
        if name:
            out["sampler_name"] = name
    if raw.get("scheduler"):
        sch = str(raw["scheduler"]).strip()
        if sch:
            out["scheduler"] = sch
    if raw.get("width") is not None:
        out["width"] = max(64, min(2048, int(raw["width"]) // 8 * 8))
    if raw.get("height") is not None:
        out["height"] = max(64, min(2048, int(raw["height"]) // 8 * 8))
    if raw.get("denoise") is not None:
        out["denoise"] = max(0.0, min(1.0, float(raw["denoise"])))
    if "seed" in raw and raw["seed"] is not None and str(raw["seed"]).strip() != "":
        out["seed"] = int(raw["seed"])
    return out


def merge_tune_into_params(params: dict[str, Any], tune: dict[str, Any]) -> dict[str, Any]:
    """Promote common tune fields onto top-level params for worker + history."""
    if not tune:
        return params
    params = dict(params)
    params["tune"] = tune
    for key in ("steps", "width", "height", "denoise"):
        if key in tune:
            params[key] = tune[key]
    return params


def resolve_sampler_fields(params: dict[str, Any]) -> tuple[float | None, str | None, str | None]:
    tune = params.get("tune") if isinstance(params.get("tune"), dict) else {}
    cfg = tune.get("cfg")
    sampler = tune.get("sampler_name")
    scheduler = tune.get("scheduler")
    return (
        float(cfg) if cfg is not None else None,
        str(sampler) if sampler else None,
        str(scheduler) if scheduler else None,
    )
