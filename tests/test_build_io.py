"""File boundary checks for the source generator and distribution writer."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build


class BuildFiles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_oversize_build_input_is_a_controlled_error(self):
        errors = io.StringIO()
        with patch.object(build, "MAX_FILE_BYTES", 4), contextlib.redirect_stderr(errors):
            self.assertEqual(build.main(["--check"]), 2)
        self.assertIn("file size limit", errors.getvalue())

    def test_product_name_cannot_escape_skills(self):
        (self.root / "product.json").write_bytes(b'{"name":"../outside"}')
        with self.assertRaisesRegex(build.BuildError, "invalid product name"):
            build.load_sources(str(self.root))

    def test_replace_failure_preserves_old_file_and_cleans_temp(self):
        path = self.root / "SHA256SUMS"
        path.write_bytes(b"original")
        with patch.object(build.os, "replace", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                build._atomic_write(path, b"new")
        self.assertEqual(path.read_bytes(), b"original")
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_linked_build_input_and_destination_are_refused(self):
        target = self.root / "source"
        target.write_bytes(b"original")
        link = self.root / "redirect"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("file symlinks unavailable")
        with self.assertRaises(build.BuildError):
            build._read_bytes(link)
        with self.assertRaises(build.BuildError):
            build._atomic_write(link, b"new")
        self.assertEqual(target.read_bytes(), b"original")

    def test_changed_build_input_is_refused(self):
        source = self.root / "input"
        source.write_bytes(b"original")
        original_open = open

        def changed_open(path, mode):
            source.write_bytes(b"new")
            return original_open(path, mode)

        with patch("builtins.open", side_effect=changed_open):
            with self.assertRaisesRegex(build.BuildError, "input changed"):
                build._read_bytes(source)
