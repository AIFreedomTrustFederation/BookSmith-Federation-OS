import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from booksmith_adapter import compile_draft

class BookSmithAdapterTests(unittest.TestCase):
    def test_missing_then_recovered(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = Path(tmp) / "engine"
            self.assertEqual(compile_draft(engine, "sample").status, "unavailable")
            (engine / "books/sample").mkdir(parents=True)
            (engine / "package.json").write_text(json.dumps({"scripts": {"booksmith:publish": "bash scripts/booksmith-publish-v1.sh"}}))
            def run(argv, **kwargs):
                self.assertEqual(argv, ["npm", "run", "booksmith:publish", "--", "sample", "--publication-ready"])
                self.assertFalse(kwargs["shell"])
                return subprocess.CompletedProcess(argv, 0)
            self.assertEqual(compile_draft(engine, "sample", runner=run).status, "executed")

    def test_invalid_slug(self):
        for slug in ("../outside", "--submit", "a/b"):
            with self.assertRaises(ValueError):
                compile_draft(".", slug)
