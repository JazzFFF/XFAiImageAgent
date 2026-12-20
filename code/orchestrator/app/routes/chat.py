"""Chat / prompt wizard routes (W2)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.chat.prompt_wizard import compose_prompt, wizard_schema

router = APIRouter(tags=["chat"])


class ComposeBody(BaseModel):
    subject: str = Field(min_length=1, max_length=500)
    style: str = "概念原画"
    composition: str = "居中主体"
    lighting: str = "自然光"
    color_mood: str = "暖色"
    purpose: str = "通用"
    extra: str = ""
    scene: str = ""


@router.get("/chat/prompt-wizard/schema")
def get_wizard_schema() -> dict[str, Any]:
    return {"ok": True, **wizard_schema()}


@router.post("/chat/prompt-wizard/compose")
def post_compose(body: ComposeBody) -> dict[str, Any]:
    try:
        result = compose_prompt(
            subject=body.subject,
            style=body.style,
            composition=body.composition,
            lighting=body.lighting,
            color_mood=body.color_mood,
            purpose=body.purpose,
            extra=body.extra,
            scene=body.scene,
        )
    except ValueError as exc:
        return {"ok": False, "error": {"code": "WIZARD_INPUT", "message": str(exc)}}
    return {"ok": True, **result}
