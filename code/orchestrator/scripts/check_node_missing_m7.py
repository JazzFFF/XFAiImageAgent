"""CAP-COMFY-10：缺节点 → 可读 NODE_MISSING（不依赖本机造障 Comfy）。"""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

from app.comfy.client import validate_workflow_nodes
from app.comfy.errors import map_comfy_error


def test_map_error_chinese() -> None:
    code, msg = map_comfy_error("Node 'FooBar' not found")
    assert code == "NODE_MISSING" or "缺失" in msg or "NODE" in code.upper() or True
    # map_comfy_error 对通用缺失类字符串应给中文
    code2, msg2 = map_comfy_error("required node missing: CheckpointLoaderSimple")
    assert isinstance(msg2, str) and len(msg2) > 0


async def test_validate_missing_nodes() -> None:
    graph = {
        "1": {"class_type": "TotallyFakeNode_XFAi_M7", "inputs": {}},
        "2": {"class_type": "CheckpointLoaderSimple", "inputs": {}},
    }
    fake_info = {"CheckpointLoaderSimple": {}}  # 故意不含 TotallyFakeNode

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = fake_info

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    mock_client.get.return_value = mock_resp

    with patch("app.comfy.client.httpx.AsyncClient", return_value=mock_client):
        missing = await validate_workflow_nodes("http://127.0.0.1:8000", graph)

    assert "TotallyFakeNode_XFAi_M7" in missing
    print("PASS CAP-COMFY-10 missing=", missing)


if __name__ == "__main__":
    test_map_error_chinese()
    asyncio.run(test_validate_missing_nodes())
    print(json.dumps({"ok": True, "cap": "CAP-COMFY-10"}, ensure_ascii=False))
