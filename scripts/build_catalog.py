from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, default=Path("catalog"))
    parser.add_argument("--updated", default="2026-12-31")
    args = parser.parse_args()

    root = args.catalog.resolve()
    manifests = sorted((root / "components").glob("*/manifest.json"))
    components = []

    for manifest_path in manifests:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        preview = data.get("preview", {})
        candidates = [
            preview.get("src"),
            preview.get("webm"),
            preview.get("poster"),
        ]
        candidates += [item.get("src") for item in data.get("gallery", [])]
        for relative in filter(None, candidates):
            if not (root / relative).exists():
                raise FileNotFoundError(
                    f"Missing catalog asset for {data.get('id')}: {relative}"
                )
        for field in ("docs", "skill"):
            reference = data.get(field)
            if reference and not (root / reference).resolve().exists():
                raise FileNotFoundError(
                    f"Missing {field} link for {data.get('id')}: {reference}"
                )
        data["manifest"] = manifest_path.relative_to(root).as_posix()
        components.append(data)

    payload = {
        "schema_version": "ai-jianji/catalog@1",
        "project": {
            "name": "AI剪辑",
            "tagline": "给 AI 用的剪辑库",
            "repository": "https://github.com/fubaoer/ai-jianji",
        },
        "updated": args.updated,
        "components": components,
    }

    (root / "index.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (root / "catalog-data.js").write_text(
        "window.AI_JIANJI_CATALOG = "
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + ";\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "components": len(components),
                "index": str(root / "index.json"),
                "data_js": str(root / "catalog-data.js"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
