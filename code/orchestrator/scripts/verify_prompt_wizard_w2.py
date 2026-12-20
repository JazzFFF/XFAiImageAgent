"""Verify W2 prompt wizard compose (PRODUCT gate)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.chat.prompt_wizard import compose_prompt, wizard_schema  # noqa: E402


def main() -> int:
    errors: list[str] = []

    schema = wizard_schema()
    if len(schema["steps"]) < 5:
        errors.append("wizard steps < 5")

    basic = compose_prompt(subject="红苹果在木桌上")
    if "apple" not in basic["prompt"].lower():
        errors.append(f"subject not translated to EN: {basic['prompt'][:80]}")
    if "红苹果" in basic["prompt"]:
        errors.append("CJK subject leaked into prompt")
    if not basic["negative"]:
        errors.append("empty negative")

    swim = compose_prompt(subject="一个美女在游泳", style="写实摄影")
    pl = swim["prompt"].lower()
    if "swimming" not in pl or "pool" not in pl:
        errors.append(f"swim scene missing: {swim['prompt'][:100]}")
    if "solo" not in pl:
        errors.append("solo booster missing for person scene")
    if "above water" not in pl and "shoulders" not in pl:
        errors.append("swim framing should prefer shoulders above water")
    if "correct anatomy" not in pl:
        errors.append("anatomy booster missing")
    if "mutated" not in swim["negative"] and "bad anatomy" not in swim["negative"]:
        errors.append("anatomy negative missing")
    if int(swim.get("suggested_steps") or 0) < 28:
        errors.append("person suggested_steps should be >= 28")
    if "concept art" in pl and pl.count("concept art") > 1:
        errors.append("duplicate concept art")

    product = compose_prompt(subject="蓝牙耳机", purpose="产品图")
    if "product" not in product["prompt"].lower() and "earbud" not in product["prompt"].lower():
        errors.append("product purpose not reflected")
    if "watermark" not in product["negative"]:
        errors.append("product negative template missing")

    try:
        compose_prompt(subject="  ")
        errors.append("empty subject should raise")
    except ValueError:
        pass

    if errors:
        print("FAIL CAP-CHAT-W2")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": "CAP-CHAT-W2",
                "sample_apple": basic["prompt"][:90],
                "sample_swim": swim["prompt"][:120],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
