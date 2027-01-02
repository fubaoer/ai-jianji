import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_ROOT = REPO_ROOT / "catalog"
REQUIRED_MANIFEST_FIELDS = (
    "id",
    "name",
    "category",
    "status",
    "summary",
    "tags",
    "native_first",
    "preview",
    "props",
    "ai_usage",
)
VALID_STATUSES = {"ready", "partial", "prototype"}


class CatalogTests(unittest.TestCase):
    def manifest_paths(self) -> list[Path]:
        return sorted((CATALOG_ROOT / "components").glob("*/manifest.json"))

    def test_manifests_have_required_fields_assets_and_links(self) -> None:
        seen_ids: set[str] = set()
        for manifest_path in self.manifest_paths():
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            for field in REQUIRED_MANIFEST_FIELDS:
                self.assertIn(field, data, f"{manifest_path}: missing {field}")
            self.assertEqual(data["id"], manifest_path.parent.name)
            self.assertNotIn(data["id"], seen_ids)
            seen_ids.add(data["id"])
            self.assertIn(data["status"], VALID_STATUSES)
            self.assertIsInstance(data["native_first"], bool)
            if not data["native_first"]:
                # 非原生优先的条目必须显式说明回退原因。
                self.assertIn("fallback", json.dumps(data, ensure_ascii=False).lower())

            preview = data["preview"]
            self.assertIn(preview["type"], {"image", "video", "flow"})
            if preview["type"] in {"image", "video"}:
                self.assertTrue(
                    (CATALOG_ROOT / preview["src"]).is_file(),
                    f"{data['id']} preview missing: {preview['src']}",
                )
            for entry in data.get("gallery", []):
                self.assertTrue(
                    (CATALOG_ROOT / entry["src"]).is_file(),
                    f"{data['id']} gallery missing: {entry['src']}",
                )

            for field in ("docs", "skill"):
                reference = data.get(field)
                if not reference:
                    continue
                resolved = (CATALOG_ROOT / reference).resolve()
                self.assertTrue(resolved.is_file(), f"{data['id']} {field} missing")
                self.assertTrue(
                    str(resolved).lower().startswith(str(REPO_ROOT).lower()),
                    f"{data['id']} {field} points outside repo",
                )

            for prop in data["props"]:
                for key in ("name", "type", "default", "description"):
                    self.assertIn(key, prop, f"{data['id']} prop missing {key}")

    def test_index_and_data_js_match_manifests(self) -> None:
        payload = json.loads((CATALOG_ROOT / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["schema_version"], "ai-jianji/catalog@1")
        self.assertEqual(payload["project"]["repository"], "https://github.com/fubaoer/ai-jianji")

        expected_components = []
        for manifest_path in self.manifest_paths():
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            data["manifest"] = manifest_path.relative_to(CATALOG_ROOT).as_posix()
            expected_components.append(data)
        self.assertEqual(payload["components"], expected_components)

        data_js = (CATALOG_ROOT / "catalog-data.js").read_text(encoding="utf-8")
        prefix = "window.AI_JIANJI_CATALOG = "
        self.assertTrue(data_js.startswith(prefix))
        embedded = json.loads(data_js[len(prefix):].strip().rstrip(";").strip())
        self.assertEqual(embedded, payload)

    def test_keyword_captions_is_registered_and_linked_to_skill(self) -> None:
        manifest = json.loads(
            (
                CATALOG_ROOT / "components" / "keyword-captions" / "manifest.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["status"], "ready")
        self.assertEqual(manifest["skill"], "../skills/keyword-captions/SKILL.md")
        self.assertTrue((CATALOG_ROOT / manifest["skill"]).resolve().is_file())
        self.assertTrue(
            (REPO_ROOT / "skills" / "keyword-captions" / "scripts" / "run.py").is_file()
        )
        self.assertIn("转写", manifest["ai_usage"])

        skill_text = (
            REPO_ROOT / "skills" / "keyword-captions" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("--dry-run", skill_text)
        self.assertIn("转写", skill_text)
        self.assertIn("LocalJianyingBackend", skill_text)

    def test_pause_tightening_is_registered_and_linked_to_skill(self) -> None:
        manifest = json.loads(
            (
                CATALOG_ROOT / "components" / "pause-tightening" / "manifest.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["status"], "ready")
        self.assertEqual(manifest["skill"], "../skills/pause-tightening/SKILL.md")
        self.assertTrue((CATALOG_ROOT / manifest["skill"]).resolve().is_file())
        self.assertTrue(
            (REPO_ROOT / "skills" / "pause-tightening" / "scripts" / "run.py").is_file()
        )
        self.assertIn("source range", manifest["summary"])

        skill_text = (
            REPO_ROOT / "skills" / "pause-tightening" / "SKILL.md"
        ).read_text(encoding="utf-8")
        for needle in ("--dry-run", "--plan", "keep-pause", "转写", "source range"):
            self.assertIn(needle, skill_text)

        root_skill = (REPO_ROOT / "skills" / "ai-jianji" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("../pause-tightening/SKILL.md", root_skill)
        self.assertIn("skills/pause-tightening", root_skill)

    def test_every_skill_is_linked_from_catalog(self) -> None:
        manifest_skills: set[Path] = set()
        for manifest_path in self.manifest_paths():
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            skill = data.get("skill")
            if skill:
                manifest_skills.add((CATALOG_ROOT / skill).resolve())
        skill_files = sorted((REPO_ROOT / "skills").glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skill_files), 24)
        for skill_file in skill_files:
            if skill_file.parent.name == "ai-jianji":
                continue
            self.assertIn(
                skill_file.resolve(),
                manifest_skills,
                f"catalog missing manifest for {skill_file.parent.name}",
            )

    def test_root_skill_routes_to_keyword_captions(self) -> None:
        skill_text = (REPO_ROOT / "skills" / "ai-jianji" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("../keyword-captions/SKILL.md", skill_text)
        self.assertIn("skills/keyword-captions", skill_text)


if __name__ == "__main__":
    unittest.main()
