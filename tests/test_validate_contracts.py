import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("validate_contracts", ROOT / "scripts/validate_contracts.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

class ContractTests(unittest.TestCase):
    def test_config(self):
        data = json.loads((ROOT / "federation.config.json").read_text())
        schema = validator.load_schema("federation-config")
        validator.validate(data, schema)
        data["canonRule"]["aiOutput"] = "approved"
        with self.assertRaises(ValueError):
            validator.validate(data, schema)

    def test_publication(self):
        schema = validator.load_schema("publication-v1")
        data = {"schema": "aift.publication.v1", "id": "12345678-1234-1234-1234-123456789abc", "title": "Book", "status": "draft"}
        validator.validate(data, schema)
        for key, value in (("status", "published"), ("title", " "), ("id", "../escape"), ("unknown", True)):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    validator.validate(dict(data, **{key: value}), schema)

    def test_unsupported_keyword_fails(self):
        with self.assertRaises(ValueError):
            validator.validate("x", {"oneOf": []})
