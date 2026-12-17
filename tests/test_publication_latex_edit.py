import tempfile
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import publication_project as project
import publication_source as source
import publication_latex_edit as edit
import publication_accessible as accessible

class LatexEditTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        self.project=self.base/"book"
        project.create(self.project,"Fixture")
        staging=self.base/"source"
        staging.mkdir()
        (staging/"main.tex").write_text("Original")
        (staging/"refs.bib").write_text("Bibliography")
        self.parent=source.source_digest(source.source_records(staging))
        self.original=self.project/"latex"/self.parent
        staging.rename(self.original)
        self.hash=source.sha(b"Original")
        self.input=self.base/"edit.tex"
        self.input.write_text("New draft")

    def test_derivative_preserves_parent(self):
        result=edit.edit_source(self.project,self.parent,"main.tex",self.input,self.hash)
        revised=self.project/"latex"/result["sourceDigest"]
        self.assertEqual((revised/"main.tex").read_text(),"New draft")
        self.assertEqual((revised/"refs.bib").read_text(),"Bibliography")
        self.assertEqual((self.original/"main.tex").read_text(),"Original")
        self.assertEqual(source.source_digest(source.source_records(revised)),result["sourceDigest"])
        self.assertFalse(result["publicationAuthorized"])
        with self.assertRaises(ValueError):
            edit.edit_source(self.project,self.parent,"main.tex",self.input,self.hash)

    def test_invalid_and_stale_edits(self):
        for name in ("../main.tex","/main.tex","missing.tex"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                edit.edit_source(self.project,self.parent,name,self.input,self.hash)
        with self.assertRaises(ValueError):
            edit.edit_source(self.project,self.parent,"main.tex",self.input,"0"*64)
        (self.original/"main.tex").write_text("Tampered")
        with self.assertRaises(ValueError):
            edit.edit_source(self.project,self.parent,"main.tex",self.input,self.hash)

    def test_accessible_rejects_external_and_unverified_proof(self):
        with self.assertRaises(ValueError):
            accessible.build_accessible(self.project,self.base,self.base,"a"*40,"local-proof")
        proof=self.project/"proofs"/"unverified"
        proof.mkdir()
        (proof/"compile-report.json").write_text("{}")
        with self.assertRaises(ValueError):
            accessible.build_accessible(self.project,proof,self.base,"a"*40,"local-proof")
