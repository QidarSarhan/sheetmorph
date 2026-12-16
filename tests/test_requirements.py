"""Requirement contracts using fictional Noor inputs only; no external packages."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "sheetmorph" / "scripts"))
import sheetmorph as sm


class Requirements(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "demo_noor.csv"
        self.source.write_text("entry_id,assets,liabilities,equity,currency\nJE-07,1000.0000,500.0000,250.0000,EGP\n", encoding="utf-8")

    def run_command(self, command="inspect", extra=None, source=None, consent=True, output="out"):
        args = [command, str(source or self.source), "--out", str(self.root / output)]
        if consent:
            args += ["--confirm-ownership", "--confirm-sensitive-data"]
        args += extra or []
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return sm.main(args)

    def workbook(self, formula=False, extra=None, protected=False):
        path = self.root / "demo_noor.xlsx"
        sheet = '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:B2"/><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>الصنف</t></is></c></row><row r="2"><c r="B2"><f>IF(A2=1,2,3)</f><v>2</v></c></row></sheetData>%s</worksheet>' % ('<sheetProtection/>' if protected else '')
        if not formula:
            sheet = sheet.replace('<f>IF(A2=1,2,3)</f>', '')
        entries = {
            "[Content_Types].xml": '<Types/>',
            "xl/workbook.xml": '<workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Noor" sheetId="1" state="hidden" r:id="rId1"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>',
            "xl/worksheets/sheet1.xml": sheet,
        }
        entries.update(extra or {})
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in entries.items():
                archive.writestr(name, data)
        return path

    def test_fr01_inventory_xlsx_hash_headers_and_hidden_sheet(self):
        path = self.workbook()
        before = path.read_bytes()
        self.assertEqual(self.run_command(source=path), 0)
        report = json.loads((self.root / "out/inspect.json").read_text(encoding="utf-8"))
        self.assertEqual(report["sheet_count"], 1)
        self.assertEqual(report["sheets"][0]["state"], "hidden")
        self.assertEqual(report["sheets"][0]["headers"][0]["value"], "الصنف")
        self.assertEqual(report["sheets"][0]["declared_dimension"], "A1:B2")
        self.assertEqual(report["sha256_before"], hashlib.sha256(before).hexdigest())
        self.assertEqual(report["sha256_before"], report["sha256_after"])
        self.assertEqual(path.read_bytes(), before)
        self.assertTrue((self.root / "out/inspect.md").is_file())

    def test_fr02_explicit_difference_and_suspense_without_correction(self):
        before = self.source.read_bytes()
        self.assertEqual(self.run_command("balance", ["--suspense", "9999"]), 4)
        report = json.loads((self.root / "out/balance.json").read_text(encoding="utf-8"))
        row = report["entries"][0]
        self.assertEqual((row["entry_id"], row["difference"], row["suspense_account"], row["source_row"]), ("JE-07", "250.0000", "9999", 2))
        self.assertEqual(self.source.read_bytes(), before)

    def test_fr14_incomplete_formulas_are_visible_with_exit_and_log(self):
        path = self.workbook(formula=True)
        self.assertEqual(self.run_command(source=path), 3)
        report = json.loads((self.root / "out/inspect.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["sheets"][0]["formulas"][0]["status"], "unresolved")
        self.assertEqual((self.root / "out/run.log").read_text(), "sheetmorph: exit 3\n")

    def test_fr15_ownership_is_checked_before_any_source_access(self):
        with patch.object(Path, "is_file", side_effect=AssertionError("source accessed")):
            with self.assertRaises(sm.Failure) as caught:
                sm.read_source(self.source, False, True)
        self.assertEqual(caught.exception.code, 5)
        self.assertEqual(self.run_command(consent=False), 5)

    def test_fr15_sensitive_confirmation_is_separate(self):
        with self.assertRaises(sm.Failure) as caught:
            sm.read_source(self.source, True, False)
        self.assertEqual(caught.exception.code, 5)

    def test_fr16_rejects_macro_external_protected_and_traversal(self):
        variants = [({"xl/vbaProject.bin": "data"}, False),
                    ({"xl/evil.rels": '<Relationships><Relationship TargetMode="External" Target="https://invalid.example/"/></Relationships>'}, False),
                    ({"../escape.xml": '<x/>'}, False), ({}, True),
                    ({"xl/evil.xml": '<!DOCTYPE x [<!ENTITY e "text">]><x>&e;</x>'}, False)]
        for index, (extra, protected) in enumerate(variants):
            with self.subTest(index=index):
                self.assertEqual(self.run_command(source=self.workbook(extra=extra, protected=protected), output="unsafe%d" % index), 5)
        self.assertFalse((self.root / "escape.xml").exists())

    def test_fr16_enforces_size_member_and_cell_limits(self):
        with patch.object(sm, "MAX_BYTES", 5):
            self.assertEqual(self.run_command(output="small"), 5)
        with patch.object(sm, "MAX_MEMBERS", 1):
            self.assertEqual(self.run_command(source=self.workbook(), output="members"), 5)
        with patch.object(sm, "MAX_CELLS", 1):
            self.assertEqual(self.run_command(output="cells"), 5)

    def test_repeated_shared_strings_fail_before_report_serialization(self):
        cells = ''.join('<c r="%s1" t="s"><v>0</v></c>' % c for c in "ABCDE")
        path = self.workbook(extra={
            "xl/sharedStrings.xml": "<sst><si><t>%s</t></si></sst>" % ("x" * 1000),
            "xl/worksheets/sheet1.xml": "<worksheet>%s</worksheet>" % cells,
        })
        with patch.object(sm, "MAX_REPORT_BYTES", 4096):
            with self.assertRaisesRegex(sm.Failure, "report size limit"):
                sm.xlsx_sheets(path.read_bytes())
            self.assertEqual(self.run_command(source=path), 5)
        self.assertIn("report size limit", (self.root / "out/error.json").read_text())
        self.assertFalse((self.root / "out/inspect.json").exists())

    def test_report_limit_counts_utf8_escaping_and_markdown_wrapper(self):
        self.source.write_bytes(('مرحبا\t' * 100 + '\n').encode('utf-8'))
        self.assertEqual(self.run_command(output="baseline"), 0)
        size = (self.root / "baseline/inspect.md").stat().st_size
        with patch.object(sm, "MAX_REPORT_BYTES", size):
            self.assertEqual(self.run_command(output="exact"), 0)
        with patch.object(sm, "MAX_REPORT_BYTES", size - 1):
            self.assertEqual(self.run_command(), 5)
        self.assertEqual(sorted(p.name for p in (self.root / "out").iterdir()),
                         ["error.json", "error.md", "run.log"])
        self.assertFalse(list(self.root.glob(".sheetmorph-*")))

    def test_blank_csv_rows_cannot_bypass_limit(self):
        self.source.write_bytes(b"\n\n\n")
        with patch.object(sm, "MAX_CELLS", 2):
            self.assertEqual(self.run_command(), 5)

    def test_linked_source_and_output_parents_are_refused(self):
        target = self.root / "outside"
        target.mkdir()
        (target / "book.csv").write_bytes(b"private\n")
        link = self.root / "redirect"
        try:
            link.symlink_to(target, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("directory symlinks unavailable")
        self.assertEqual(self.run_command(source=link / "book.csv"), 5)
        for cmd in ("inspect", "generate"):
            self.assertEqual(self.run_command(cmd, output="redirect/report"), 2)
        self.assertFalse((target / "report").exists())

    def test_report_publish_failure_leaves_no_partial_directory(self):
        with patch.object(sm.os, "replace", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                sm.write_report(self.root / "out", "inspect", {}, 0)
        self.assertFalse((self.root / "out").exists())
        self.assertFalse(list(self.root.glob(".sheetmorph-*")))

    def test_change_after_second_read_blocks_publication(self):
        original = sm.read_source
        calls = []

        def change_source(*args):
            result = original(*args)
            calls.append(True)
            if len(calls) == 2:
                self.source.write_bytes(b"changed\n")
            return result

        with patch.object(sm, "read_source", side_effect=change_source):
            self.assertEqual(self.run_command(), 5)
        self.assertIn("source changed", (self.root / "out/error.json").read_text())
        self.assertFalse((self.root / "out/inspect.md").exists())

    def test_concurrent_output_creation_preserves_other_writer(self):
        out = self.root / "out"

        def competing_writer():
            out.mkdir()
            (out / "run.log").write_bytes(b"other")

        with self.assertRaisesRegex(sm.Failure, "must not exist"):
            sm.write_report(out, "inspect", {}, 0, competing_writer)
        self.assertEqual((out / "run.log").read_bytes(), b"other")
        self.assertFalse(list(self.root.glob(".sheetmorph-*")))

    def test_fr17_production_request_refuses_without_reading_input(self):
        with patch.object(sm, "read_source", side_effect=AssertionError("read")):
            self.assertEqual(self.run_command("migrate", ["--to", "production"]), 2)
        self.assertTrue((self.root / "out/refusal.md").is_file())

    def test_fr18_compliance_refuses_with_official_authority_and_limits(self):
        self.assertEqual(self.run_command("compliance", ["--eta"]), 2)
        text = (self.root / "out/refusal.md").read_text(encoding="utf-8")
        self.assertIn("eta.gov.eg", text)
        self.assertIn("not accounting, legal or tax advice", text)
        self.assertEqual(sorted(p.name for p in (self.root / "out").iterdir()), ["refusal.json", "refusal.md", "run.log"])

    def test_nfr02_reports_are_deterministic(self):
        self.assertEqual(self.run_command(output="first"), 0)
        self.assertEqual(self.run_command(output="second"), 0)
        for path in (self.root / "first").iterdir():
            self.assertEqual(path.read_bytes(), (self.root / "second" / path.name).read_bytes())

    def test_nfr10_logs_exclude_cell_contents(self):
        self.source.write_text("fictional_person,fictional_account\nNoor Example,000000000000\n", encoding="utf-8")
        self.assertEqual(self.run_command(), 0)
        self.assertEqual((self.root / "out/run.log").read_text(), "sheetmorph: exit 0\n")

    def test_brl14_existing_output_cannot_overwrite_source(self):
        before = self.source.read_bytes()
        self.assertEqual(self.run_command(output="demo_noor.csv"), 2)
        self.assertEqual(self.source.read_bytes(), before)

    def test_existing_output_directory_preserves_contents(self):
        out = self.root / "out"
        out.mkdir()
        sentinel = out / "run.log"
        sentinel.write_bytes(b"existing report must survive\n")
        with patch.object(sm, "read_source", side_effect=AssertionError("source read")):
            self.assertEqual(self.run_command(), 2)
        self.assertEqual(sorted(path.name for path in out.iterdir()), ["run.log"])
        self.assertEqual(sentinel.read_bytes(), b"existing report must survive\n")

    def test_balance_rejects_nonfinite_rounding_mixed_currency_duplicates(self):
        header = "entry_id,assets,liabilities,equity,currency\n"
        bad = ["JE-01,NaN,0,0,EGP\n", "JE-01,1.00001,0,0,EGP\n", "JE-01,1e2,0,0,EGP\n",
               "JE-01,1,0,0,EGP\nJE-02,1,0,0,USD\n", "JE-01,1,0,0,EGP\nJE-01,1,0,0,EGP\n"]
        for index, row in enumerate(bad):
            self.source.write_text(header + row, encoding="utf-8")
            self.assertEqual(self.run_command("balance", output="bad%d" % index), 2)

    def test_balance_balanced_rows_do_not_create_suspense(self):
        self.source.write_text("entry_id,assets,liabilities,equity,currency\nJE-01,0.3000,0.1000,0.2000,EGP\n", encoding="utf-8")
        self.assertEqual(self.run_command("balance"), 0)
        report = json.loads((self.root / "out/balance.json").read_text())
        self.assertIsNone(report["entries"][0]["suspense_account"])

    def test_generation_is_unimplemented_with_declared_exit_six(self):
        self.assertEqual(self.run_command("generate"), 6)

    def test_csv_formula_is_literal_and_invalid_options_fail(self):
        self.source.write_text('name,value\nNoor,=1+1\n', encoding="utf-8")
        self.assertEqual(self.run_command(), 0)
        self.assertEqual(self.run_command(extra=["--unknown"], output="unknown"), 2)


    def test_evidence_input_and_pii_flag_aliases(self):
        args = ["inspect", "--input", str(self.source), "--confirm-ownership", "--confirm-pii", "--out", str(self.root / "aliases")]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(sm.main(args), 0)

if __name__ == "__main__":
    unittest.main()
