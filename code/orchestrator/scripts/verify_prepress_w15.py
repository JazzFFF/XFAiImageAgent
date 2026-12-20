"""Verify W1.5 prepress — CMYK, bleed pixels, PDF/X structure (PRODUCT gate)."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from app.export.prepress import (  # noqa: E402
    build_print_pack,
    print_spec_with_bleed,
    verify_pdfx_structure,
)


def _make_test_rgb(path: Path, w: int, h: int) -> None:
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = (x * 255 // max(w - 1, 1), y * 255 // max(h - 1, 1), 128)
    im.save(path, format="PNG")


def main() -> int:
    src = Path(tempfile.mkdtemp()) / "src.png"
    _make_test_rgb(src, 512, 768)
    out = Path(tempfile.mkdtemp()) / "pack"

    spec = print_spec_with_bleed(template="A4_portrait", bleed_mm=3.0, cmyk_profile_id="swop")
    result = build_print_pack(
        src, out, template="A4_portrait", bleed_mm=3.0, cmyk_profile_id="swop", asset_id="test-asset"
    )

    tiff = Path(result["paths"]["tiff"])
    pdf = Path(result["paths"]["pdf"])
    errors: list[str] = []

    with Image.open(tiff) as im:
        if im.mode != "CMYK":
            errors.append(f"TIFF not CMYK: {im.mode}")
        exp_w, exp_h = spec["bleed_width_px"], spec["bleed_height_px"]
        if im.size != (exp_w, exp_h):
            errors.append(f"bleed pixels {im.size} != ({exp_w}, {exp_h})")
        if not im.info.get("icc_profile"):
            errors.append("TIFF missing icc_profile")

    pdf_check = verify_pdfx_structure(pdf)
    if not pdf_check["ok"]:
        errors.append(f"PDF/X structure: {pdf_check}")

    if "PDF/X-1a" not in pdf_check.get("gts_pdfx_version", ""):
        errors.append(f"GTS_PDFXVersion missing: {pdf_check.get('gts_pdfx_version')}")

    readme = Path(result["paths"]["readme"]).read_text(encoding="utf-8")
    if "请印前转换" in readme or "Wave1 不含" in readme:
        errors.append("readme still has W1 placeholder text")

    if errors:
        print("FAIL CAP-EXP-05/06 W1.5")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": ["CAP-EXP-05", "CAP-EXP-06"],
                "bleed_px": [spec["bleed_width_px"], spec["bleed_height_px"]],
                "cmyk": result["cmyk_mode"],
                "pdfx": pdf_check,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
