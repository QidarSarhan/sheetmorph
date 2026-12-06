"""Offline contract tests for the Agent Plugins 1.0.0 package layout."""
import copy
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("apm_build", ROOT / "tools" / "build.py")
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"


class AgentPluginsLayoutContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name) / "product"
        shutil.copytree(ROOT, cls.root, ignore=shutil.ignore_patterns(
            "__pycache__", ".git", "dist"))
        cls.run_build()
        cls.source = build.load_sources(str(cls.root))
        cls.manifest = json.loads((cls.root / "plugin.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def run_build(cls, *args):
        result = subprocess.run([sys.executable, "-I", str(cls.root / "tools" / "build.py"), *args],
                                capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        return result

    def test_apm_root_manifest_exists_after_generation(self):
        self.assertTrue((self.root / "plugin.json").is_file())

    def test_apm_closed_top_level_fields_and_deterministic_order(self):
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        self.assertLessEqual(set(self.manifest), allowed)
        expected = ["$schema", "name", "version", "description", "license", "keywords"]
        if "repository" in self.manifest:
            expected.append("repository")
        self.assertEqual(list(self.manifest), expected)

    def test_apm_schema_uri_is_exact(self):
        self.assertEqual(self.manifest["$schema"], SCHEMA)

    def test_apm_name_matches_product_and_skill_directory_rules(self):
        name = self.manifest["name"]
        self.assertEqual(name, self.source["product"]["name"])
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)
        self.assertEqual(sorted(p.name for p in (self.root / "skills").iterdir()), [name])

    def test_apm_version_matches_existing_source_and_changelog(self):
        # product.json has no version today; SKILL.md metadata is the existing source.
        version = self.manifest["version"]
        self.assertEqual(version, self.source["version"])
        if "version" in self.source["product"]:
            self.assertEqual(version, self.source["product"]["version"])
        changelog = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(changelog, r"(?m)^## \[" + re.escape(version) + r"\] - (?:Unreleased|[0-9]{4}-[0-9]{2}-[0-9]{2})$")

    def test_apm_auto_discovered_skill_is_present(self):
        self.assertTrue((self.root / "skills" / self.manifest["name"] / "SKILL.md").is_file())
        self.assertNotIn("skills", self.manifest)

    def test_apm_no_mcp_configuration_is_shipped(self):
        self.assertFalse(list(self.root.rglob("mcp.json")))

    def test_apm_two_builds_are_byte_identical(self):
        def snapshot():
            return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts}
        before = snapshot()
        self.run_build()
        self.assertEqual(snapshot(), before)

    def test_apm_check_detects_modified_root_manifest(self):
        path = self.root / "plugin.json"
        original = path.read_bytes()
        try:
            path.write_bytes(original + b"\n")
            result = subprocess.run([sys.executable, "-I", str(self.root / "tools" / "build.py"), "--check"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("plugin.json", result.stderr)
            self.assertEqual(path.read_bytes(), original + b"\n")
        finally:
            path.write_bytes(original)
        self.run_build("--check")

    def test_apm_repository_omits_placeholder_and_includes_real_slug(self):
        source = copy.deepcopy(self.source)
        for repo in ("<owner>/sheetmorph", "", "your-owner/sheetmorph", "example/sheetmorph"):
            source["product"]["repo"] = repo
            self.assertNotIn("repository", json.loads(build.gen_agent_plugins_manifest(source)))
        source["product"]["repo"] = "OmniMesh/sheetmorph"
        self.assertEqual(json.loads(build.gen_agent_plugins_manifest(source))["repository"],
                         "https://github.com/OmniMesh/sheetmorph")


if __name__ == "__main__":
    unittest.main()
