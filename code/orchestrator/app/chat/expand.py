"""Prompt expand — optional; never blocks raw generation."""

from __future__ import annotations

from app import settings_store


def maybe_expand(prompt: str) -> dict:
    """
    Wave1: no local LLM wired → expand unavailable, keep original.
    """
    enabled = bool(settings_store.get_value("prompt_expand_enabled"))
    if not enabled:
        return {
            "expanded": prompt,
            "used_expand": False,
            "available": False,
            "detail": "扩写已关闭",
        }
    # No LLM key / service → do not block
    key = settings_store.get_value("llm_api_key") or ""
    if not key:
        return {
            "expanded": prompt,
            "used_expand": False,
            "available": False,
            "detail": "无本地 LLM，已保留原文（不阻断生成）",
        }
    return {
        "expanded": prompt,
        "used_expand": False,
        "available": False,
        "detail": "本地 LLM 扩写尚未接线，已保留原文",
    }
