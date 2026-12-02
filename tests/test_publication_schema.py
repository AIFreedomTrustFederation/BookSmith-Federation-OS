import json
from pathlib import Path
import re
import unittest

SCHEMA = Path(__file__).resolve().parents[1] / "schemas/publication-v1.schema.json"

class PublicationSchemaContractTests(unittest.TestCase):
    def test_required_draft_fields(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(set(schema["required"]), {"schema", "id", "title", "status"})
        self.assertEqual(schema["properties"]["schema"]["const"], "aift.publication.v1")
        self.assertEqual(schema["properties"]["status"]["const"], "draft")
        self.assertFalse(schema["additionalProperties"])

    def test_identity_and_title_patterns(self):
        props = json.loads(SCHEMA.read_text(encoding="utf-8"))["properties"]
        self.assertIsNotNone(re.fullmatch(props["id"]["pattern"], "12345678-1234-1234-1234-123456789abc"))
        self.assertIsNone(re.fullmatch(props["id"]["pattern"], "../outside"))
        self.assertIsNone(re.search(props["title"]["pattern"], "   "))
        self.assertIsNotNone(re.search(props["title"]["pattern"], "A publication"))
