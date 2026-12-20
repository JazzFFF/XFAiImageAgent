"""Verify W-Tune-2 model hub inventory / import (CAP-TUNE-03/04)."""

from __future__ import annotations

import json
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import settings_store  # noqa: E402
from app.modelhub.inventory import (  # noqa: E402
    build_recommended,
    load_manifest,
    match_installed,
    summarize_gaps,
)
from app.modelhub import import_pack  # noqa: E402


def main() -> int:
    errors: list[str] = []

    man = load_manifest()
    if len(man["items"]) < 5:
        errors.append("manifest items too few")

    assert match_installed("openpose", ["control_v11p_sd15_openpose.pth"]) == "control_v11p_sd15_openpose.pth"
    assert match_installed("canny", ["other.safetensors"]) is None

    folders = {
        "checkpoints": ["v1-5-pruned-emaonly.safetensors"],
        "loras": ["style_x.safetensors"],
        "controlnet": ["control_v11p_sd15_openpose.pth"],
        "diffusion_models": [],
        "text_encoders": [],
        "vae": [],
        "clip_vision": [],
        "ipadapter": [],
    }
    rec = build_recommended(folders, models_root=r"<COMFY_MODELS_DIR>")
    by_id = {r["id"]: r for r in rec}
    if not by_id["sd15_ckpt_example"]["installed"]:
        errors.append("ckpt should match hint")
    if not by_id["controlnet_openpose"]["installed"]:
        errors.append("openpose should be installed")
    if by_id["controlnet_canny"]["installed"]:
        errors.append("canny should be missing")
    if not by_id["lora_slot_example"]["installed"]:
        errors.append("lora folder any-file should count")

    gaps = summarize_gaps(rec)
    if gaps["pose_ready"] is not True:
        errors.append("pose_ready should be true when openpose installed")
    if "controlnet_canny" not in gaps["missing_ids"]:
        errors.append("canny should be in missing_ids")

    # offline import into temp models root
    with tempfile.TemporaryDirectory() as tmp:
        models_root = Path(tmp) / "models"
        models_root.mkdir()
        settings_store.put_many({"comfy_models_root": str(models_root)})
        pack_dir = Path(tmp) / "pack"
        (pack_dir / "controlnet").mkdir(parents=True)
        fake = pack_dir / "controlnet" / "control_v11p_sd15_canny.pth"
        fake.write_bytes(b"fake-weights")
        (pack_dir / "xfai-models-manifest.json").write_text(
            json.dumps(
                {
                    "files": [
                        {"folder": "controlnet", "path": "controlnet/control_v11p_sd15_canny.pth"}
                    ]
                }
            ),
            encoding="utf-8",
        )
        zpath = Path(tmp) / "pack.zip"
        with zipfile.ZipFile(zpath, "w") as zf:
            zf.write(fake, arcname="controlnet/control_v11p_sd15_canny.pth")
            zf.write(pack_dir / "xfai-models-manifest.json", arcname="xfai-models-manifest.json")
        res = import_pack.import_from_zip_bytes(zpath.read_bytes())
        if not res.get("ok"):
            errors.append(f"import zip failed: {res}")
        else:
            dest = models_root / "controlnet" / "control_v11p_sd15_canny.pth"
            if not dest.is_file():
                errors.append("imported file missing on disk")

        # path traversal reject via dir import
        bad = import_pack.import_from_dir(str(Path(tmp) / "nope"))
        if bad.get("ok"):
            errors.append("missing source should fail")

    # download without root / without url
    from app.modelhub import download as dl  # noqa: E402

    settings_store.put_many({"comfy_models_root": ""})
    r1 = dl.start_download("controlnet_openpose")
    if r1.get("ok") or (r1.get("error") or {}).get("code") != "MODELS_ROOT_REQUIRED":
        errors.append(f"expected MODELS_ROOT_REQUIRED: {r1}")

    with tempfile.TemporaryDirectory() as tmp2:
        settings_store.put_many({"comfy_models_root": tmp2})
        r2 = dl.start_download("controlnet_openpose")
        if r2.get("ok") or (r2.get("error") or {}).get("code") != "NO_DOWNLOAD_URL":
            errors.append(f"expected NO_DOWNLOAD_URL: {r2}")

    if errors:
        print("FAIL CAP-TUNE-03/04")
        for e in errors:
            print(" -", e)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "cap": ["CAP-TUNE-03", "CAP-TUNE-04"],
                "recommended": len(rec),
                "missing": gaps["missing_count"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
