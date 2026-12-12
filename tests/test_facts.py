"""Facts and fictional demo contract, adapted from the sibling facts test."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/sheetmorph/scripts/sheetmorph.py"
sys.path.insert(0, str(ROOT / "tools"))
import build


class Facts(unittest.TestCase):
    def test_minimum_python_version_is_not_claimed(self):
        skill = (ROOT / "skills/sheetmorph/SKILL.md").read_text(encoding="utf-8")
        compatibility = next(line for line in skill.splitlines() if line.startswith("compatibility:"))
        workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        matrix = re.search(r'^        python: (\["\d+\.\d+"(?:, "\d+\.\d+")*\])$', workflow, re.MULTILINE)
        self.assertIsNotNone(matrix, "Missing inline Python test matrix in ci.yml")
        versions = json.loads(matrix.group(1))
        listed_versions = ", ".join(versions[:-1]) + " and " + versions[-1]
        self.assertRegex(
            compatibility,
            r"^compatibility: Uses only the Python standard library\. "
            r"CI runs unit tests on Python " + re.escape(listed_versions)
            + r"\. Run the fictional example on your interpreter\.$",
        )

    def test_output_claims_have_local_evidence_and_guard_tests(self):
        product = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
        guards = {
            "formula_inventory": ("exit code 3", "test_fr14_incomplete_formulas_are_visible_with_exit_and_log"),
            "run_log": ("only the exit-code line", "test_nfr10_logs_exclude_cell_contents"),
            "fresh_output": ("existing directories are rejected", "test_existing_output_directory_preserves_contents"),
        }
        for key, (claim, guard) in guards.items():
            with self.subTest(key=key):
                evidence = product["evidence"][key]
                self.assertIn(claim, evidence["claim"])
                self.assertEqual(evidence["sources"], [
                    "skills/sheetmorph/references/contracts.md",
                    "skills/sheetmorph/scripts/sheetmorph.py",
                ])
                for source in evidence["sources"]:
                    self.assertTrue((ROOT / source).is_file(), source)
                self.assertEqual(evidence["test"], "tests/test_requirements.py::Requirements::" + guard)
                tree = ast.parse((ROOT / "tests/test_requirements.py").read_text(encoding="utf-8"))
                self.assertTrue(any(isinstance(node, ast.FunctionDef) and node.name == guard
                                    for node in ast.walk(tree)))

    def test_facts_match_script_count_and_standard_library_only(self):
        facts = build.load_sources(str(ROOT))["product"]["facts"]
        scripts = list(SCRIPT.parent.glob("*.py"))
        self.assertEqual(facts["scripts"]["value"], len(scripts))
        self.assertEqual(facts["dependencies"]["value"], 0)
        for path in scripts:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else ([node.module] if isinstance(node, ast.ImportFrom) else [])
                for name in names:
                    stdlib = getattr(sys, "stdlib_module_names", None)  # Python 3.10+
                    if stdlib is None:
                        self.skipTest("sys.stdlib_module_names needs Python 3.10+")
                    self.assertIn(name.split(".")[0], stdlib)

    def test_fictional_demo_values_match_readme_expectations(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary) / "report"
            run = subprocess.run([sys.executable, "-I", str(SCRIPT), "balance", str(ROOT / "examples/demo_noor.csv"), "--confirm-ownership", "--confirm-sensitive-data", "--out", str(out)], capture_output=True)
            self.assertEqual(run.returncode, 4, run.stderr)
            report = json.loads((out / "balance.json").read_text(encoding="utf-8"))
            self.assertEqual(report["entries"][0]["difference"], "250.0000")
            for readme in ("README.md", "README.ar.md"):
                self.assertIn("250.0000", (ROOT / readme).read_text(encoding="utf-8"))

    def test_placeholder_and_pending_runtime_claims_are_explicit(self):
        product = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
        self.assertRegex(product["repo"], r"^(<owner>|[A-Za-z0-9-]+)/sheetmorph$")
        self.assertFalse(product["allow_implicit_invocation"])
        self.assertLessEqual(len(product["limits"]), 4)


if __name__ == "__main__":
    unittest.main()
