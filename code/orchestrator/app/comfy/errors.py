"""Comfy error codes → 中文。"""

from __future__ import annotations


def map_comfy_error(raw: str | None) -> tuple[str, str]:
    text = (raw or "").lower()
    if "cuda out of memory" in text or "out of memory" in text or "oom" in text:
        return "COMFY_OOM", "显存不足（OOM），请降低分辨率或关闭其它占显存程序"
    if "connection" in text and ("refused" in text or "reset" in text):
        return "COMFY_DOWN", "无法连接 ComfyUI"
    if "prompt_outputs_failed_validation" in text or "failed validation" in text:
        return (
            "WORKFLOW_INVALID",
            "工作流校验失败：请确认设置里默认工作流是「文生」(txt2img_v1)，"
            "不要选 img2img。有主图时改图会自动用 img2img，空画布请用文生。",
        )
    if "not in" in text and "list" in text:
        return "NODE_MISSING", f"工作流节点或模型缺失：{raw}"
    if "checkpoint" in text or "ckpt" in text:
        return "MODEL_MISSING", f"模型文件不可用：{raw}"
    if raw:
        return "COMFY_ERROR", f"Comfy 执行失败：{raw[:240]}"
    return "COMFY_ERROR", "Comfy 执行失败（无详细信息）"
