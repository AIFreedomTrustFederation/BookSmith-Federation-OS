import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import publication_project as project
import publication_evidence as evidence

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.book=self.root/"book"
        project.create(self.book,"Test fixture")
        self.run=self.root/"run"
        (self.run/"pdfua").mkdir(parents=True)
        self.raw=b"synthetic validator evidence"
        (self.run/"pdfua/verapdf.xml").write_bytes(self.raw)
        self.pdf=b"%PDF-2.0\nsynthetic test bytes\n%%EOF"
        self.digest=evidence.sha(self.pdf)
        builds=[]
        for label in ("first","second"):
            work=self.root/label
            work.mkdir()
            (work/"main.pdf").write_bytes(self.pdf)
            b={"work":str(work),"status":"EXTERNAL_MATHML_CANDIDATE","targetStandard":"PDF/UA-2",
               "pdfSha256":self.digest,"quality":{"status":"PASS"},"sourceDigest":"source",
               "candidateSourceDigest":"candidate","reproducibilityProfile":{"identity":"fixture"},
               "companion":{"inventorySha256":"inventory"}}
            self.write(label+".json",b)
            self.write(label+"-embedding.json",{"status":"EMBEDDING_COVERAGE_PASS","pdfSha256":self.digest,
                       "expectedOccurrences":1,"formulaTags":1,"matchedOccurrences":1,"missingMathML":0,"multipleMathML":0})
            self.write(label+"-occurrences.json",{"status":"ORDERED_ASSOCIATION_PASS","pdfSha256":self.digest,
                       "expectedOccurrences":1,"actualOccurrences":1,"orderedMatches":1,"inventorySha256":"inventory"})
            builds.append(b)
        self.write("acceptance-report.json",{"schema":"aift.accessible-publication-test.v1","builds":builds,
                   **{k:True for k in evidence.REQUIRED}})
        self.write("pdfua/report.json",{"status":"MACHINE_CHECKS_PASS_REVIEW_REQUIRED","machineChecksPassed":True,
                   "pdfSha256":self.digest,"validatorExitStatus":0,"counts":{"passedChecks":100,"failedChecks":0,"failedRules":0},
                   "rawReportSha256":evidence.sha(self.raw)})

    def write(self,name,value):
        (self.run/name).write_text(json.dumps(value))

    def test_import_is_local_and_not_approval(self):
        receipt=evidence.import_evidence(self.book,self.run)
        self.assertEqual(receipt["pdfSha256"],self.digest)
        self.assertFalse(receipt["publicationAuthorized"])
        self.assertFalse(receipt["sourceAssociationVerified"])
        saved=self.book/"verification"/self.digest
        self.assertEqual((saved/"main.pdf").read_bytes(),self.pdf)
        self.assertEqual(project.inspect(self.book)["status"],"draft")
        with self.assertRaises(ValueError):
            evidence.import_evidence(self.book,self.run)

    def test_tampered_pdf_or_raw_report_rejected(self):
        for target in (self.root/"second/main.pdf",self.run/"pdfua/verapdf.xml"):
            original=target.read_bytes()
            target.write_bytes(original+b"tampered")
            with self.assertRaises(ValueError):
                evidence.import_evidence(self.book,self.run)
            self.assertFalse((self.book/"verification"/self.digest).exists())
            target.write_bytes(original)

    def test_missing_gate_rejected(self):
        a=json.loads((self.run/"acceptance-report.json").read_text())
        a["orderedAssociationPassed"]=False
        self.write("acceptance-report.json",a)
        with self.assertRaises(ValueError):
            evidence.import_evidence(self.book,self.run)

    def test_verify_only_preserves_existing_edition_and_checks_source(self):
        evidence.import_evidence(self.book,self.run)
        target=self.book/"verification"/self.digest/"receipt.json"
        original=target.read_bytes()
        receipt=evidence.import_evidence(self.book,self.run,verify_only=True,expected_source="source")
        self.assertEqual(receipt["status"],"TECHNICAL_EVIDENCE_VERIFIED")
        self.assertEqual(target.read_bytes(),original)
        with self.assertRaises(ValueError):
            evidence.import_evidence(self.book,self.run,verify_only=True,expected_source="wrong")
        self.assertEqual(target.read_bytes(),original)
