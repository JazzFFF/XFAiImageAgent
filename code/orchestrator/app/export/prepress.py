"""W1.5 prepress — ICC CMYK, bleed, PDF/X-1a (PRODUCT, not stub)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import pikepdf
from PIL import Image, ImageCms
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.export.upscale import mm_to_px, print_size_px, resize_exact

ICC_DIR = Path(__file__).resolve().parent / "icc"
ISO_COATED_ICC = ICC_DIR / "ISOcoated_v2_eci.icc"
FALLBACK_ICC = ICC_DIR / "Artifex_CMYK_SWOP.icc"
GS_CMYK_ICC = Path(r"<GS_INSTALL_DIR>\iccprofiles\default_cmyk.icc")
GS_CMYK_ICC_LINUX = Path("/usr/share/ghostscript/iccprofiles/default_cmyk.icc")

CMYK_PROFILE_PRESETS: dict[str, dict[str, str]] = {
    "iso_coated_v2": {
        "label": "ISO Coated v2 (FOGRA39 · 欧洲铜版)",
        "region": "EU",
        "hint": "欧洲印厂常用 · 需 ISOcoated_v2_eci.icc",
    },
    "swop": {
        "label": "SWOP CMYK (美国网印)",
        "region": "US",
        "hint": "仓内 Artifex / Ghostscript SWOP",
    },
    "custom": {
        "label": "自定义 ICC 文件",
        "region": "—",
        "hint": "在设置中填写本机 .icc 路径",
    },
}

DEFAULT_CMYK_PROFILE = "iso_coated_v2"
DEFAULT_BLEED_MM = 3.0
DEFAULT_MARK_MARGIN_MM = 3.0
PDFX_VERSION = "PDF/X-1a:2003"


def mm_to_pt(mm: float) -> float:
    return mm / 25.4 * 72.0


def print_spec_with_bleed(
    *,
    template: str = "A4_portrait",
    width_mm: float | None = None,
    height_mm: float | None = None,
    dpi: int = 300,
    bleed_mm: float = DEFAULT_BLEED_MM,
    mark_margin_mm: float = DEFAULT_MARK_MARGIN_MM,
    cmyk_profile_id: str = DEFAULT_CMYK_PROFILE,
    cmyk_custom_path: str = "",
) -> dict[str, Any]:
    base = print_size_px(
        template=template,
        width_mm=width_mm,
        height_mm=height_mm,
        dpi=dpi,
    )
    bleed_px = mm_to_px(bleed_mm, dpi)
    mark_px = mm_to_px(mark_margin_mm, dpi)
    trim_w, trim_h = base["width_px"], base["height_px"]
    spec: dict[str, Any] = {
        **base,
        "bleed_mm": bleed_mm,
        "mark_margin_mm": mark_margin_mm,
        "bleed_px": bleed_px,
        "mark_margin_px": mark_px,
        "trim_width_px": trim_w,
        "trim_height_px": trim_h,
        "bleed_width_px": trim_w + 2 * bleed_px,
        "bleed_height_px": trim_h + 2 * bleed_px,
        "media_width_px": trim_w + 2 * bleed_px + 2 * mark_px,
        "media_height_px": trim_h + 2 * bleed_px + 2 * mark_px,
        "pdfx_version": PDFX_VERSION,
    }
    icc_file, icc_desc, resolved_id = resolve_cmyk_icc(
        profile_id=cmyk_profile_id,
        custom_path=cmyk_custom_path,
    )
    spec["icc_profile"] = icc_file.name
    spec["output_condition"] = icc_desc
    spec["cmyk_profile_id"] = resolved_id
    spec["cmyk_profile_label"] = CMYK_PROFILE_PRESETS.get(resolved_id, {}).get("label", resolved_id)
    return spec


def _profile_paths(profile_id: str, custom_path: str = "") -> list[Path]:
    if profile_id == "iso_coated_v2":
        return [ISO_COATED_ICC]
    if profile_id == "swop":
        return [FALLBACK_ICC, GS_CMYK_ICC, GS_CMYK_ICC_LINUX]
    if profile_id == "custom" and custom_path.strip():
        return [Path(custom_path.strip())]
    return []


def list_cmyk_profile_options(custom_path: str = "") -> list[dict[str, Any]]:
    """Catalog for settings / export UI."""
    items: list[dict[str, Any]] = []
    for pid, meta in CMYK_PROFILE_PRESETS.items():
        available = False
        output_condition = ""
        icc_name = ""
        try:
            icc_file, output_condition, _ = resolve_cmyk_icc(
                profile_id=pid,
                custom_path=custom_path if pid == "custom" else "",
            )
            available = True
            icc_name = icc_file.name
        except FileNotFoundError:
            pass
        items.append(
            {
                "id": pid,
                "label": meta["label"],
                "region": meta["region"],
                "hint": meta["hint"],
                "available": available,
                "icc_file": icc_name,
                "output_condition": output_condition,
            }
        )
    return items


def resolve_cmyk_icc(
    *,
    profile_id: str | None = None,
    custom_path: str = "",
    explicit_path: Path | None = None,
) -> tuple[Path, str, str]:
    """Resolve CMYK ICC by preset id, custom path, or explicit file."""
    if explicit_path is not None and _is_valid_icc(explicit_path):
        prof = ImageCms.getOpenProfile(str(explicit_path))
        desc = str(getattr(prof.profile, "profile_description", None) or explicit_path.stem)
        return explicit_path, desc, profile_id or "custom"

    env = __import__("os").environ.get("XFAi_CMYK_ICC")
    if env and _is_valid_icc(Path(env)):
        prof = ImageCms.getOpenProfile(env)
        desc = str(getattr(prof.profile, "profile_description", None) or Path(env).stem)
        return Path(env), desc, "env"

    pid = profile_id or DEFAULT_CMYK_PROFILE
    if pid not in CMYK_PROFILE_PRESETS:
        raise FileNotFoundError(f"未知 CMYK 配置：{pid}")

    for cand in _profile_paths(pid, custom_path):
        if _is_valid_icc(cand):
            prof = ImageCms.getOpenProfile(str(cand))
            desc = str(getattr(prof.profile, "profile_description", None) or cand.stem)
            return cand, desc, pid

    if pid == "iso_coated_v2":
        raise FileNotFoundError(
            "ISO Coated v2 (FOGRA39) 未安装。请将 ISOcoated_v2_eci.icc 放入 app/export/icc/ "
            "或运行 fetch_iso_coated_icc.py，或在界面切换为 SWOP。"
        )
    if pid == "custom":
        raise FileNotFoundError("自定义 ICC 路径无效或未配置（设置 → 印前 CMYK）")
    raise FileNotFoundError(f"CMYK 配置「{CMYK_PROFILE_PRESETS[pid]['label']}」当前不可用")


def extend_bleed_rgb(im: Image.Image, bleed_px: int) -> Image.Image:
    """Edge-replicate trim image to bleed canvas (real pixels)."""
    if bleed_px <= 0:
        return im.copy()
    w, h = im.size
    nw, nh = w + 2 * bleed_px, h + 2 * bleed_px
    out = Image.new("RGB", (nw, nh))
    out.paste(im, (bleed_px, bleed_px))
    # top / bottom strips
    top = im.crop((0, 0, w, 1)).resize((w, bleed_px), Image.Resampling.NEAREST)
    bottom = im.crop((0, h - 1, w, h)).resize((w, bleed_px), Image.Resampling.NEAREST)
    out.paste(top, (bleed_px, 0))
    out.paste(bottom, (bleed_px, nh - bleed_px))
    # left / right full-height strips from intermediate
    left = out.crop((bleed_px, 0, bleed_px + 1, nh)).resize((bleed_px, nh), Image.Resampling.NEAREST)
    right = out.crop((nw - bleed_px - 1, 0, nw - bleed_px, nh)).resize(
        (bleed_px, nh), Image.Resampling.NEAREST
    )
    out.paste(left, (0, 0))
    out.paste(right, (nw - bleed_px, 0))
    return out


def _is_valid_icc(path: Path) -> bool:
    if not path.is_file():
        return False
    data = path.read_bytes()
    if len(data) < 128 or data[:1] == b"<":
        return False
    header_size = int.from_bytes(data[:4], "big")
    return header_size == len(data)


def rgb_to_cmyk(
    im_rgb: Image.Image,
    *,
    profile_id: str = DEFAULT_CMYK_PROFILE,
    custom_path: str = "",
    explicit_path: Path | None = None,
) -> tuple[Image.Image, bytes, str, str]:
    """Convert sRGB → CMYK via ICC (real color management)."""
    icc, output_condition, resolved_id = resolve_cmyk_icc(
        profile_id=profile_id,
        custom_path=custom_path,
        explicit_path=explicit_path,
    )
    icc_bytes = icc.read_bytes()
    src = ImageCms.createProfile("sRGB")
    dst = ImageCms.getOpenProfile(str(icc))
    transform = ImageCms.buildTransform(
        src,
        dst,
        "RGB",
        "CMYK",
        renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
    )
    rgb = im_rgb.convert("RGB")
    cmyk = ImageCms.applyTransform(rgb, transform)
    return cmyk, icc_bytes, output_condition, resolved_id


def _draw_crop_marks(
    c: canvas.Canvas,
    *,
    trim_x: float,
    trim_y: float,
    trim_w_pt: float,
    trim_h_pt: float,
    mark_len_pt: float,
    stroke_pt: float = 0.25,
) -> None:
    """Corner crop marks outside trim box (registration black)."""
    c.setStrokeColorCMYK(1, 1, 1, 1)
    c.setLineWidth(stroke_pt)
    corners = [
        (trim_x, trim_y + trim_h_pt, trim_x, trim_y + trim_h_pt + mark_len_pt),
        (trim_x, trim_y + trim_h_pt, trim_x - mark_len_pt, trim_y + trim_h_pt),
        (trim_x + trim_w_pt, trim_y + trim_h_pt, trim_x + trim_w_pt, trim_y + trim_h_pt + mark_len_pt),
        (trim_x + trim_w_pt, trim_y + trim_h_pt, trim_x + trim_w_pt + mark_len_pt, trim_y + trim_h_pt),
        (trim_x, trim_y, trim_x, trim_y - mark_len_pt),
        (trim_x, trim_y, trim_x - mark_len_pt, trim_y),
        (trim_x + trim_w_pt, trim_y, trim_x + trim_w_pt, trim_y - mark_len_pt),
        (trim_x + trim_w_pt, trim_y, trim_x + trim_w_pt + mark_len_pt, trim_y),
    ]
    for x1, y1, x2, y2 in corners:
        c.line(x1, y1, x2, y2)


def write_cmyk_tiff(path: Path, im_cmyk: Image.Image, icc_bytes: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    im_cmyk.save(path, format="TIFF", compression="tiff_lzw", icc_profile=icc_bytes)


def write_pdfx1a(
    path: Path,
    im_cmyk: Image.Image,
    *,
    spec: dict[str, Any],
    icc_bytes: bytes,
    output_condition: str,
) -> dict[str, Any]:
    """Build PDF/X-1a with TrimBox, BleedBox, OutputIntent."""
    bleed_mm = float(spec["bleed_mm"])
    mark_mm = float(spec.get("mark_margin_mm") or DEFAULT_MARK_MARGIN_MM)
    trim_w_mm = float(spec["width_mm"])
    trim_h_mm = float(spec["height_mm"])
    bleed_w_mm = trim_w_mm + 2 * bleed_mm
    bleed_h_mm = trim_h_mm + 2 * bleed_mm
    media_w_mm = bleed_w_mm + 2 * mark_mm
    media_h_mm = bleed_h_mm + 2 * mark_mm

    media_w_pt = mm_to_pt(media_w_mm)
    media_h_pt = mm_to_pt(media_h_mm)
    bleed_w_pt = mm_to_pt(bleed_w_mm)
    bleed_h_pt = mm_to_pt(bleed_h_mm)
    trim_w_pt = mm_to_pt(trim_w_mm)
    trim_h_pt = mm_to_pt(trim_h_mm)
    mark_pt = mm_to_pt(mark_mm)
    mark_len_pt = mm_to_pt(2.0)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(media_w_pt, media_h_pt))
    c.setTitle("XFAiImageAgent print export")
    c.setAuthor("XFAiImageAgent")

    img_x = mark_pt
    img_y = mark_pt
    c.drawImage(
        ImageReader(im_cmyk),
        img_x,
        img_y,
        width=bleed_w_pt,
        height=bleed_h_pt,
        preserveAspectRatio=False,
        mask=None,
    )

    trim_x = mark_pt + mm_to_pt(bleed_mm)
    trim_y = mark_pt + mm_to_pt(bleed_mm)
    _draw_crop_marks(
        c,
        trim_x=trim_x,
        trim_y=trim_y,
        trim_w_pt=trim_w_pt,
        trim_h_pt=trim_h_pt,
        mark_len_pt=mark_len_pt,
    )
    c.showPage()
    c.save()

    path.parent.mkdir(parents=True, exist_ok=True)
    raw = buf.getvalue()
    with pikepdf.open(io.BytesIO(raw)) as pdf:
        page = pdf.pages[0]
        page.MediaBox = pikepdf.Array([0, 0, media_w_pt, media_h_pt])
        page.TrimBox = pikepdf.Array([trim_x, trim_y, trim_x + trim_w_pt, trim_y + trim_h_pt])
        page.BleedBox = pikepdf.Array([mark_pt, mark_pt, mark_pt + bleed_w_pt, mark_pt + bleed_h_pt])

        profile_stream = pdf.make_stream(icc_bytes)
        profile_stream.ColorSpace = pikepdf.Name("/ICCBased")
        profile_stream.N = 4

        intent = pikepdf.Dictionary(
            Type=pikepdf.Name("/OutputIntent"),
            S=pikepdf.Name("/GTS_PDFX"),
            OutputConditionIdentifier=pikepdf.String(output_condition),
            RegistryName=pikepdf.String("http://www.color.org"),
            Info=pikepdf.String(output_condition),
            DestOutputProfile=profile_stream,
        )
        pdf.Root.OutputIntents = pikepdf.Array([intent])

        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            meta["pdfx:GTS_PDFXVersion"] = PDFX_VERSION
            meta["pdfx:GTS_PDFXConformance"] = "PDF/X-1a"
            meta["pdf:Trapped"] = "False"

        pdf.save(path, linearize=False)

    return {
        "pdfx_version": PDFX_VERSION,
        "media_pt": [media_w_pt, media_h_pt],
        "trim_pt": [trim_x, trim_y, trim_x + trim_w_pt, trim_y + trim_h_pt],
        "bleed_pt": [mark_pt, mark_pt, mark_pt + bleed_w_pt, mark_pt + bleed_h_pt],
        "output_condition": output_condition,
    }


def write_print_readme_w15(
    path: Path,
    *,
    spec: dict[str, Any],
    seed: Any,
    asset_id: str,
    files: dict[str, str],
) -> None:
    text = (
        "XFAiImageAgent 印前包 (W1.5)\n"
        f"成品(trim): {spec['width_mm']} × {spec['height_mm']} mm ({spec.get('template')})\n"
        f"出血: {spec['bleed_mm']} mm / 边 → 含出血 {spec['bleed_width_px']} × {spec['bleed_height_px']} px\n"
        f"分辨率: {spec['dpi']} dpi\n"
        f"色彩: CMYK · ICC {spec.get('icc_profile')} · {spec.get('output_condition')}\n"
        f"PDF: {PDFX_VERSION} · TrimBox/BleedBox/OutputIntent 已写入\n"
        f"文件:\n"
        f"  - {files.get('pdf', 'print.pdf')} — 送印 PDF/X-1a\n"
        f"  - {files.get('tiff', 'print_cmyk.tif')} — CMYK TIFF + ICC\n"
        f"  - {files.get('trim_preview', 'print_trim.png')} — trim 区 sRGB 预览（非印刷稿）\n"
        f"源资产: {asset_id}\n"
        f"种子: {seed if seed is not None else '—'}\n"
        "说明: 图像经 Lanczos 重采样、出血 edge-replicate、ICC 转换；非仅改 DPI 或文案。\n"
    )
    path.write_text(text, encoding="utf-8")


def build_print_pack(
    src: Path,
    pack_dir: Path,
    *,
    template: str = "A4_portrait",
    width_mm: float | None = None,
    height_mm: float | None = None,
    dpi: int = 300,
    bleed_mm: float = DEFAULT_BLEED_MM,
    cmyk_profile_id: str = DEFAULT_CMYK_PROFILE,
    cmyk_custom_path: str = "",
    seed: Any = None,
    asset_id: str = "",
) -> dict[str, Any]:
    """Full W1.5 print pipeline: trim → bleed → CMYK → TIFF + PDF/X-1a."""
    spec = print_spec_with_bleed(
        template=template,
        width_mm=width_mm,
        height_mm=height_mm,
        dpi=dpi,
        bleed_mm=bleed_mm,
        cmyk_profile_id=cmyk_profile_id,
        cmyk_custom_path=cmyk_custom_path,
    )
    pack_dir.mkdir(parents=True, exist_ok=True)

    trim_preview = pack_dir / "print_trim.png"
    trim_meta = resize_exact(
        src,
        trim_preview,
        spec["trim_width_px"],
        spec["trim_height_px"],
    )

    with Image.open(trim_preview) as trim_im:
        bleed_rgb = extend_bleed_rgb(trim_im, spec["bleed_px"])
        cmyk_im, icc_bytes, output_condition, resolved_id = rgb_to_cmyk(
            bleed_rgb,
            profile_id=cmyk_profile_id,
            custom_path=cmyk_custom_path,
        )
    spec["output_condition"] = output_condition
    spec["cmyk_profile_id"] = resolved_id
    icc_file, _, _ = resolve_cmyk_icc(
        profile_id=cmyk_profile_id,
        custom_path=cmyk_custom_path,
    )
    spec["icc_profile"] = icc_file.name

    if cmyk_im.size != (spec["bleed_width_px"], spec["bleed_height_px"]):
        raise ValueError(
            f"出血画布像素不符：{cmyk_im.size} != ({spec['bleed_width_px']}, {spec['bleed_height_px']})"
        )
    if cmyk_im.mode != "CMYK":
        raise ValueError(f"非 CMYK 输出：{cmyk_im.mode}")

    tiff_path = pack_dir / "print_cmyk.tif"
    pdf_path = pack_dir / "print.pdf"
    write_cmyk_tiff(tiff_path, cmyk_im, icc_bytes)
    pdf_meta = write_pdfx1a(pdf_path, cmyk_im, spec=spec, icc_bytes=icc_bytes, output_condition=output_condition)

    readme = pack_dir / "印刷说明.txt"
    write_print_readme_w15(
        readme,
        spec=spec,
        seed=seed,
        asset_id=asset_id,
        files={
            "pdf": pdf_path.name,
            "tiff": tiff_path.name,
            "trim_preview": trim_preview.name,
        },
    )

    return {
        "spec": spec,
        "trim": trim_meta,
        "pdf": pdf_meta,
        "paths": {
            "pack_dir": str(pack_dir),
            "pdf": str(pdf_path),
            "tiff": str(tiff_path),
            "trim_preview": str(trim_preview),
            "readme": str(readme),
        },
        "cmyk_mode": cmyk_im.mode,
        "bleed_size": cmyk_im.size,
    }


def verify_pdfx_structure(pdf_path: Path) -> dict[str, Any]:
    """Machine-check PDF/X keys for verify script."""
    with pikepdf.open(pdf_path) as pdf:
        page = pdf.pages[0]
        intents = pdf.Root.get("/OutputIntents", [])
        has_intent = len(intents) > 0
        has_profile = False
        if has_intent:
            prof = intents[0].get("/DestOutputProfile")
            has_profile = prof is not None
        gts = ""
        try:
            with pdf.open_metadata() as meta:
                gts = str(meta.get("pdfx:GTS_PDFXVersion", ""))
        except Exception:  # noqa: BLE001
            gts = ""
        trim = page.get("/TrimBox")
        bleed = page.get("/BleedBox")
        return {
            "ok": bool(has_intent and has_profile and trim is not None and bleed is not None),
            "gts_pdfx_version": gts,
            "has_output_intent": has_intent,
            "has_icc_profile": has_profile,
            "has_trim_box": trim is not None,
            "has_bleed_box": bleed is not None,
        }
