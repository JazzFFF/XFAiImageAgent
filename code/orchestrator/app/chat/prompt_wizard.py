"""W2 prompt wizard — structured Chinese input → Comfy-ready English prompt (PRODUCT)."""

from __future__ import annotations

import re
from typing import Any

STYLE_MAP: dict[str, str] = {
    "写实摄影": "photorealistic, professional photography, sharp focus",
    "概念原画": "concept art, digital painting, artstation, detailed illustration",
    "插画扁平": "flat illustration, clean vector style, modern graphic design",
    "赛博朋克": "cyberpunk, neon lights, futuristic city, cinematic sci-fi",
    "水墨国风": "chinese ink painting style, traditional aesthetics, elegant brushwork",
    "3D渲染": "3d render, octane render, studio lighting, high detail",
}

COMPOSITION_MAP: dict[str, str] = {
    "居中主体": "centered subject, balanced composition",
    "近景特写": "close-up shot, shallow depth of field, detailed foreground",
    "全景环境": "wide shot, environmental context, establishing scene",
    "俯视": "top-down view, overhead perspective",
    "低角度": "low angle shot, dramatic perspective",
}

LIGHTING_MAP: dict[str, str] = {
    "自然光": "natural daylight, soft shadows",
    "棚拍光": "studio lighting, controlled softbox light",
    "黄金时刻": "golden hour, warm sunlight, long shadows",
    "霓虹夜景": "night scene, neon glow, reflective surfaces",
    "柔光": "soft diffused light, gentle highlights",
}

COLOR_MAP: dict[str, str] = {
    "暖色": "warm color palette, cozy tones",
    "冷色": "cool color palette, blue tones",
    "高饱和": "vivid colors, high saturation, vibrant",
    "低饱和": "muted colors, desaturated, subtle tones",
    "粉彩": "pastel colors, soft hues",
    "黑白": "monochrome, black and white, high contrast",
}

PURPOSE_MAP: dict[str, str] = {
    "通用": "high quality, best quality",
    "产品图": "product photography, clean background, commercial shot",
    "海报": "poster design, bold composition, eye-catching layout",
    "角色设定": "character design, full body or portrait, reference sheet style",
    "背景素材": "background art, seamless environment, no text",
}

PURPOSE_NEGATIVE: dict[str, str] = {
    "通用": "text, watermark, logo, blurry, low quality, deformed, bad anatomy",
    "产品图": "text, watermark, cluttered background, blurry, low quality, people",
    "海报": "blurry, low quality, cropped text artifacts, watermark",
    "角色设定": "extra limbs, deformed hands, blurry, low quality, watermark, multiple people",
    "背景素材": "text, watermark, people, logo, blurry, low quality",
}

# Scene from StudioPage — only add if not already covered by STYLE_MAP
SCENE_STYLE_HINT: dict[str, str] = {
    "概念原画": "",
    "写实": "photorealistic",
    "海报底图": "vertical composition",
    "Z-Image Turbo": "high detail, sharp",
}

# Longer phrases first (matched left-to-right after sort by length)
_PHRASE_TABLE: list[tuple[str, str]] = sorted(
    [
        ("一个美女在游泳", "portrait of a beautiful woman swimming, head and shoulders above water in a clear blue swimming pool"),
        ("美女在游泳", "portrait of a beautiful woman swimming, head and shoulders above water in a clear blue swimming pool"),
        ("女人在游泳", "portrait of a woman swimming, head and shoulders above water in a swimming pool"),
        ("女孩在游泳", "portrait of a young woman swimming, head and shoulders above water in a swimming pool"),
        ("在游泳池里游泳", "swimming, head and shoulders above water in a swimming pool"),
        ("在游泳", "swimming, head and shoulders above water in a swimming pool"),
        ("赛博朋克雨夜街道", "cyberpunk rainy night street with neon signs"),
        ("雨夜街道", "rainy night street with neon reflections"),
        ("红苹果在木桌上", "a red apple on a wooden table"),
        ("苹果在木桌上", "a red apple on a wooden table"),
        ("木桌上", "on a wooden table"),
        ("一只猫", "a cat"),
        ("一只狗", "a dog"),
        ("一只红苹果", "a red apple"),
        ("一个美女", "a beautiful woman"),
        ("一位美女", "a beautiful woman"),
        ("一个女人", "a woman"),
        ("一个女孩", "a young woman"),
        ("一个男人", "a man"),
        ("一个男孩", "a young man"),
        ("蓝牙耳机", "wireless bluetooth earbuds"),
        ("咖啡店", "a cozy coffee shop interior"),
        ("夜景城市", "city nightscape skyline"),
        ("山水风景", "traditional chinese landscape mountains and water"),
        ("产品静物", "product still life"),
        ("海报背景", "poster background"),
    ],
    key=lambda x: len(x[0]),
    reverse=True,
)

_WORD_TABLE: list[tuple[str, str]] = sorted(
    [
        ("游泳池", "swimming pool"),
        ("游泳", "swimming"),
        ("美女", "beautiful woman"),
        ("帅哥", "handsome man"),
        ("女人", "woman"),
        ("男人", "man"),
        ("女孩", "young woman"),
        ("男孩", "young man"),
        ("人物", "person"),
        ("红苹果", "red apple"),
        ("苹果", "apple"),
        ("木桌", "wooden table"),
        ("桌子", "table"),
        ("街道", "street"),
        ("城市", "city"),
        ("森林", "forest"),
        ("海边", "seaside"),
        ("沙滩", "beach"),
        ("山", "mountain"),
        ("湖", "lake"),
        ("猫", "cat"),
        ("狗", "dog"),
        ("花", "flowers"),
        ("车", "car"),
        ("耳机", "earbuds"),
        ("咖啡", "coffee"),
        ("雨夜", "rainy night"),
        ("霓虹", "neon lights"),
        ("室内", "indoor"),
        ("室外", "outdoor"),
        ("一个", "a "),
        ("一只", "a "),
        ("一位", "a "),
        ("在", " "),
        ("的", " "),
        ("和", " and "),
        ("与", " and "),
    ],
    key=lambda x: len(x[0]),
    reverse=True,
)

_PERSON_MARKERS = ("美女", "女人", "女孩", "男人", "男孩", "人物", "游泳", "woman", "man", "girl", "boy", "person", "swimming")
_SWIM_MARKERS = ("游泳", "泳池", "游泳池", "swim", "pool")


def _has_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def translate_subject_zh_to_en(subject: str) -> tuple[str, bool]:
    """
    Rule-based ZH→EN for wizard subject.
    Returns (english_or_original, translated).
    """
    raw = subject.strip()
    if not raw:
        return raw, False
    if not _has_cjk(raw):
        return raw, False

    # Exact / contained phrase hits
    for zh, en in _PHRASE_TABLE:
        if zh == raw or zh in raw:
            # If exact or the phrase covers most of the string, use phrase EN
            if zh == raw or len(zh) >= max(4, len(raw) // 2):
                return en, True

    # Token replace remaining CJK
    rest = raw
    pieces: list[str] = []
    while rest:
        hit = False
        for zh, en in _PHRASE_TABLE + _WORD_TABLE:
            if rest.startswith(zh):
                if en.strip():
                    pieces.append(en.strip())
                rest = rest[len(zh) :]
                hit = True
                break
        if not hit:
            # skip unknown CJK char, keep ascii as-is
            ch = rest[0]
            if _has_cjk(ch):
                rest = rest[1:]
            else:
                pieces.append(ch)
                rest = rest[1:]

    en = " ".join(p for p in pieces if p).strip()
    en = re.sub(r"\s+", " ", en)
    en = re.sub(r"\ba\s+a\b", "a", en, flags=re.I)
    if not en or _has_cjk(en):
        # fallback: keep original but prefix note is not useful for Comfy — use generic
        return f"{raw}, detailed scene", False
    return en, True


def _scene_boosters(subject_zh: str, subject_en: str) -> list[str]:
    blob = f"{subject_zh} {subject_en}".lower()
    boost: list[str] = []
    if any(m in blob for m in _SWIM_MARKERS):
        boost.extend(
            [
                "swimming pool",
                "water surface",
                "head and shoulders above water",
                "wet hair clinging to face",
                "swimwear",
                "solo subject",
                "one woman only",
                "correct anatomy",
                "natural proportions",
                "detailed face",
                "sharp focus on face",
                "soft underwater blur below shoulders",
            ]
        )
    elif any(m in subject_zh or m in subject_en.lower() for m in _PERSON_MARKERS):
        boost.extend(
            [
                "solo subject",
                "one person only",
                "correct anatomy",
                "natural proportions",
                "detailed face",
                "well-formed hands",
            ]
        )
    return boost


def _person_negative_extra(subject_zh: str, subject_en: str) -> str:
    blob = f"{subject_zh} {subject_en}".lower()
    base_anatomy = (
        "deformed, mutated, disfigured, bad anatomy, bad proportions, "
        "extra limbs, missing limbs, fused limbs, twisted arms, swollen arm, "
        "deformed shoulder, broken wrist, bad hands, extra fingers, fused fingers, "
        "deformed face, asymmetric eyes, blurry face, plastic skin, oversmoothed"
    )
    if any(m in blob for m in _SWIM_MARKERS):
        return (
            f"{base_anatomy}, multiple people, two women, indoor room, living room, "
            "window interior, dry clothes, fully submerged distorted body, "
            "underwater mutated limbs, giant arm underwater, melting body in water"
        )
    if any(m in subject_zh or m in subject_en.lower() for m in _PERSON_MARKERS):
        return f"{base_anatomy}, multiple people, crowd"
    return ""


def _suggested_job_params(subject_zh: str, subject_en: str, composition: str) -> dict[str, Any]:
    """Hints for Studio: more steps + safer framing for people."""
    blob = f"{subject_zh} {subject_en}".lower()
    person = any(m in blob for m in _PERSON_MARKERS) or any(m in blob for m in _SWIM_MARKERS)
    out: dict[str, Any] = {}
    if person:
        out["steps"] = 28
        # 全身+水下肢体对 SD1.5 极易崩；人物默认建议近景
        if composition in ("居中主体", "全景环境", "低角度", "俯视"):
            out["preferred_composition"] = "近景特写"
    return out


def _dedupe_csv_parts(parts: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for part in parts:
        for token in [t.strip() for t in part.split(",") if t.strip()]:
            key = token.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(token)
    return out


def wizard_schema() -> dict[str, Any]:
    return {
        "steps": [
            {"id": "subject", "title": "画什么", "required": True},
            {"id": "style_purpose", "title": "风格与用途"},
            {"id": "composition_light", "title": "构图与光线"},
            {"id": "color_extra", "title": "色彩与补充"},
            {"id": "preview", "title": "预览确认"},
        ],
        "fields": {
            "style": list(STYLE_MAP.keys()),
            "composition": list(COMPOSITION_MAP.keys()),
            "lighting": list(LIGHTING_MAP.keys()),
            "color_mood": list(COLOR_MAP.keys()),
            "purpose": list(PURPOSE_MAP.keys()),
        },
        "defaults": {
            "style": "写实摄影",
            "composition": "近景特写",
            "lighting": "自然光",
            "color_mood": "暖色",
            "purpose": "通用",
        },
        "subject_translate": True,
        "person_quality_hint": "人物建议近景特写 + steps≥28；全身水下肢体在 SD1.5 上易变形",
    }


def compose_prompt(
    *,
    subject: str,
    style: str = "写实摄影",
    composition: str = "近景特写",
    lighting: str = "自然光",
    color_mood: str = "暖色",
    purpose: str = "通用",
    extra: str = "",
    scene: str = "",
) -> dict[str, Any]:
    subj = subject.strip()
    if not subj:
        raise ValueError("请先填写「画什么」")

    subject_en, translated = translate_subject_zh_to_en(subj)
    # 人物场景：若用户仍选全景，合成时自动偏近景（减少肢体崩坏）
    effective_composition = composition
    job_hints = _suggested_job_params(subj, subject_en, composition)
    if job_hints.get("preferred_composition"):
        effective_composition = str(job_hints["preferred_composition"])

    breakdown: dict[str, str] = {
        "subject": subj,
        "subject_en": subject_en,
        "subject_translated": "true" if translated else "false",
    }

    parts: list[str] = [subject_en]
    parts.extend(_scene_boosters(subj, subject_en))

    if style in STYLE_MAP:
        parts.append(STYLE_MAP[style])
        breakdown["style"] = style
    if effective_composition in COMPOSITION_MAP:
        parts.append(COMPOSITION_MAP[effective_composition])
        breakdown["composition"] = effective_composition
        if effective_composition != composition:
            breakdown["composition_user"] = composition
            breakdown["composition_auto"] = effective_composition
    if lighting in LIGHTING_MAP:
        parts.append(LIGHTING_MAP[lighting])
        breakdown["lighting"] = lighting
    if color_mood in COLOR_MAP:
        parts.append(COLOR_MAP[color_mood])
        breakdown["color_mood"] = color_mood
    if purpose in PURPOSE_MAP:
        parts.append(PURPOSE_MAP[purpose])
        breakdown["purpose"] = purpose

    scene_hint = SCENE_STYLE_HINT.get(scene, "")
    if scene_hint:
        style_blob = STYLE_MAP.get(style, "").lower()
        if scene_hint.lower() not in style_blob:
            parts.append(scene_hint)
            breakdown["scene"] = scene

    if extra.strip():
        extra_en, _ = translate_subject_zh_to_en(extra.strip())
        parts.append(extra_en if extra_en else extra.strip())
        breakdown["extra"] = extra.strip()

    tokens = _dedupe_csv_parts(parts)
    prompt = ", ".join(tokens)

    negative = PURPOSE_NEGATIVE.get(purpose, PURPOSE_NEGATIVE["通用"])
    extra_neg = _person_negative_extra(subj, subject_en)
    if extra_neg:
        negative = f"{negative}, {extra_neg}"

    zh_bits = [subj]
    for k in ("style", "composition", "lighting", "color_mood", "purpose"):
        if k in breakdown:
            zh_bits.append(breakdown[k])
    if extra.strip():
        zh_bits.append(extra.strip())
    user_summary = " · ".join(zh_bits)

    return {
        "prompt": prompt,
        "negative": negative,
        "breakdown": breakdown,
        "user_summary": user_summary,
        "subject_en": subject_en,
        "subject_translated": translated,
        "suggested_steps": int(job_hints.get("steps") or 20),
        "suggested_composition": effective_composition,
    }
