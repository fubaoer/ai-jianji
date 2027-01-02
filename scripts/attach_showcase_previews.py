from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"
SKIP = {"keyword-captions", "follow-end-card"}


def main() -> int:
    scenes = json.loads(
        (CATALOG / "showcase" / "scenes.json").read_text(encoding="utf-8")
    )
    updated = []
    for scene in scenes:
        scene_id = scene["id"]
        if scene_id in SKIP:
            continue
        manifest_path = CATALOG / "components" / scene_id / "manifest.json"
        asset_dir = CATALOG / "assets" / scene_id
        if not manifest_path.exists() or not (asset_dir / "preview.mp4").exists():
            continue

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["preview"] = {
            "type": "video",
            "src": f"assets/{scene_id}/preview.mp4",
            "webm": f"assets/{scene_id}/preview.webm",
            "poster": f"assets/{scene_id}/preview.png",
            "live": f"showcase/index.html?focus={scene_id}",
        }
        gallery = [
            item
            for item in manifest.get("gallery", [])
            if item.get("src") != f"assets/{scene_id}/preview.gif"
        ]
        gallery.insert(
            0,
            {
                "src": f"assets/{scene_id}/preview.gif",
                "caption": "示意动画：浏览器 Canvas 实时绘制后导出",
            },
        )
        manifest["gallery"] = gallery
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        updated.append(scene_id)
    print(json.dumps({"updated": len(updated), "components": updated}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
