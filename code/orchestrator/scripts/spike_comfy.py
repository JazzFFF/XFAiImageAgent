"""T-SPIKE-01: probe Comfy + load pinned workflow. Never fake success."""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.comfy.client import test_connection  # noqa: E402
from app.comfy.workflows import load_pin  # noqa: E402


async def main() -> int:
    pin = load_pin("txt2img_v1")
    print("PIN", pin["workflow_id"], pin["hash"][:16], pin["path"])
    result = await test_connection("http://127.0.0.1:8188")
    print("COMFY", json.dumps(result, ensure_ascii=False))
    if not result.get("ok"):
        print("SPIKE_STATUS=BLOCKED_NO_COMFY")
        print("说明：测通失败时不得 stub 出图；换模型档或启动 Comfy 后再跑。")
        return 2
    # Real queue prompt would need valid ckpt on disk — validate graph hash only here
    graph_bytes = json.dumps(pin["graph"], ensure_ascii=False).encode("utf-8")
    print("GRAPH_SHA256", hashlib.sha256(graph_bytes).hexdigest())
    ckpt = (
        pin["graph"].get("4", {}).get("inputs", {}).get("ckpt_name", "")
    )
    if "REPLACE_WITH" in str(ckpt):
        print("SPIKE_STATUS=PARTIAL_NEED_CHECKPOINT")
        print("请将 workflows/txt2img_v1.json 中 ckpt_name 改为本机模型后重跑真出图。")
        return 3
    print("SPIKE_STATUS=READY_FOR_QUEUE")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
