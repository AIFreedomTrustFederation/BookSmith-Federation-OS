import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import publication_compile as compiler

class CompileTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.payload=b"%PDF-2.0\nsynthetic fixture\n%%EOF"
        self.hash=compiler.sha(self.payload)
        for name in ("main.pdf","repro-first.pdf","repro-second.pdf"):
            (self.root/name).write_bytes(self.payload)
        (self.root/"main.log").write_bytes(b"fixture log")
        self.log_hash=compiler.sha(b"fixture log")
        self.repro={"schema":"aift.reproducible-build.v1","status":"PASS","sourceDigest":"source",
                    "pdfSha256":self.hash,"firstSha256":self.hash,"secondSha256":self.hash,
                    "logSha256":self.log_hash,"firstConverterWarnings":[],"secondConverterWarnings":[]}
        self.quality={"schema":"aift.pdf-quality.v1","pdfSha256":self.hash,"logSha256":self.log_hash,
                      "geometry":{"pages":1,"words":1,"violations":[]},
                      "diagnostics":{"overfull":0,"unresolved":False},
                      "metadata":{"title":True,"author":True,"tagged":False},
                      "errors":["Missing title, author or tagging"]}
        self.write_reports()

    def write_reports(self):
        (self.root/"booksmith-reproducible-build.json").write_text(json.dumps(self.repro))
        (self.root/"draft-quality.json").write_text(json.dumps(self.quality))

    def test_verified_draft_is_not_tagged_approval(self):
        r=compiler.verify_proof(self.root,"source")
        self.assertTrue(r["reproducible"])
        self.assertFalse(r["tagged"])
        with self.assertRaises(ValueError):
            compiler.verify_proof(self.root,"changed source")

    def test_tampered_build_and_quality_rejected(self):
        (self.root/"repro-second.pdf").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            compiler.verify_proof(self.root,"source")
        (self.root/"repro-second.pdf").write_bytes(self.payload)
        self.quality["diagnostics"]["overfull"]=1
        self.write_reports()
        with self.assertRaises(ValueError):
            compiler.verify_proof(self.root,"source")

    def test_provider_process_failure_and_timeout(self):
        with self.assertRaises(RuntimeError):
            compiler.run_stage([sys.executable,"-c","raise SystemExit(3)"],self.root,self.root/"failure.log",5,os.environ.copy())
        with self.assertRaises(subprocess.TimeoutExpired):
            compiler.run_stage([sys.executable,"-c","import time; time.sleep(10)"],self.root,self.root/"timeout.log",0.2,os.environ.copy())
        self.assertTrue((self.root/"timeout.log").is_file())

    def test_cancellation_stops_supervised_subprocess(self):
        event=threading.Event()
        token=compiler.CANCEL_EVENT.set(event)
        timer=threading.Timer(.25,event.set)
        timer.start()
        try:
            with self.assertRaises(compiler.BuildCancelled):
                compiler.run_stage([sys.executable,"-c","import time; time.sleep(30)"],self.root,
                                   self.root/"cancel.log",5,os.environ.copy())
        finally:
            timer.cancel()
            timer.join()
            compiler.CANCEL_EVENT.reset(token)
        self.assertTrue((self.root/"cancel.log").is_file())
