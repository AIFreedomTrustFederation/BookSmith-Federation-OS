import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import publication_project as project
import publication_source as source

class SourceTests(unittest.TestCase):
    def test_bind_exact_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            draft=root/"draft"
            project.create(draft,"Test fixture")
            canonical=root/"source"
            canonical.mkdir()
            (canonical/"main.tex").write_text("Unicode ā")
            (canonical/"booksmith-ignored.json").write_text("{}")
            digest=source.source_digest(source.source_records(canonical))
            payload=b"%PDF-test"
            pdf_sha=source.sha(payload)
            proof=draft/"verification"/pdf_sha
            proof.mkdir()
            (proof/"main.pdf").write_bytes(payload)
            (proof/"receipt.json").write_text(json.dumps({"schema":"aift.local-publication-evidence.v1",
                "projectId":project.inspect(draft)["id"],"pdfSha256":pdf_sha,"externalSourceDigest":digest}))
            (canonical/"main.tex").write_text("changed")
            with self.assertRaises(ValueError):
                source.bind_source(draft,canonical,pdf_sha)
            (canonical/"main.tex").write_text("Unicode ā")
            record=source.bind_source(draft,canonical,pdf_sha)
            self.assertEqual(record["sourceDigest"],digest)
            self.assertFalse(record["publicationAuthorized"])
            self.assertEqual((draft/record["sourcePath"]/"main.tex").read_text(),"Unicode ā")
            self.assertFalse((draft/record["sourcePath"]/"booksmith-ignored.json").exists())
            with self.assertRaises(ValueError):
                source.bind_source(draft,canonical,pdf_sha)
