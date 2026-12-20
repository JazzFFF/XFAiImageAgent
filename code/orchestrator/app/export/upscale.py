"""Export helpers — real pixel resize (never DPI-only fake)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from PIL import Image


PRINT_PRESETS: dict[str, tuple[float, float]] = {
    "A4_portrait": (210.0, 297.0),
    "A3_portrait": (297.0, 420.0),
}


def mm_to_px(mm: float, dpi: int = 300) -> int:
    """mm → pixels at dpi. CAP-EXP-03."""
    return max(1, int(round(mm / 25.4 * dpi)))


def print_size_px(
    *,
    template: str = "A4_portrait",
    width_mm: float | None = None,
    height_mm: float | None = None,
    dpi: int = 300,
) -> dict[str, Any]:
    if template == "custom":
        if width_mm is None or height_mm is None:
            raise ValueError("自定义 mm 须同时提供宽高")
        w_mm, h_mm = float(width_mm), float(height_mm)
    else:
        if template not in PRINT_PRESETS:
            raise ValueError(f"未知印刷模板：{template}")
        w_mm, h_mm = PRINT_PRESETS[template]
    return {
        "width_mm": w_mm,
        "height_mm": h_mm,
        "dpi": dpi,
        "width_px": mm_to_px(w_mm, dpi),
        "height_px": mm_to_px(h_mm, dpi),
        "template": template,
    }


def resize_long_edge(src: Path, dest: Path, long_edge: int = 3840) -> dict[str, Any]:
    """Upscale/downscale so max(w,h)==long_edge using Lanczos — real pixels."""
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        scale = long_edge / max(w, h)
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        # ensure exact long edge
        if max(nw, nh) != long_edge:
            if nw >= nh:
                nw, nh = long_edge, max(1, int(round(h * (long_edge / w))))
            else:
                nh, nw = long_edge, max(1, int(round(w * (long_edge / h))))
        out = im.resize((nw, nh), Image.Resampling.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        out.save(dest, format="PNG", optimize=True)
        return {"w": nw, "h": nh, "src_w": w, "src_h": h, "method": "lanczos"}


def resize_exact(src: Path, dest: Path, width: int, height: int) -> dict[str, Any]:
    with Image.open(src) as im:
        im = im.convert("RGB")
        src_w, src_h = im.size
        # cover-fit then center-crop to exact print pixels (real resample)
        scale = max(width / src_w, height / src_h)
        rw = max(1, int(math.ceil(src_w * scale)))
        rh = max(1, int(math.ceil(src_h * scale)))
        scaled = im.resize((rw, rh), Image.Resampling.LANCZOS)
        left = max(0, (rw - width) // 2)
        top = max(0, (rh - height) // 2)
        cropped = scaled.crop((left, top, left + width, top + height))
        dest.parent.mkdir(parents=True, exist_ok=True)
        cropped.save(dest, format="PNG", optimize=True)
        return {"w": width, "h": height, "src_w": src_w, "src_h": src_h, "method": "lanczos_cover_crop"}


def write_print_readme(path: Path, *, spec: dict[str, Any], seed: Any, asset_id: str) -> None:
    text = (
        "XFAiImageAgent 印刷最小包\n"
        f"尺寸: {spec['width_mm']} × {spec['height_mm']} mm ({spec.get('template')})\n"
        f"分辨率: {spec['dpi']} dpi\n"
        f"像素: {spec['width_px']} × {spec['height_px']}\n"
        "色彩: sRGB（印刷请印前转换为 CMYK）\n"
        "出血/裁切: Wave1 不含，见 W1.5\n"
        f"源资产: {asset_id}\n"
        f"种子: {seed if seed is not None else '—'}\n"
        "说明: 图像为真像素重采样输出，非仅修改 DPI 元数据。\n"
    )
    path.write_text(text, encoding="utf-8")
