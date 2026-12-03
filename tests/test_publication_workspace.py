import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import publication_workspace as ui
import publication_project as project
from publication_source import source_records, source_digest, sha

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        self.library=self.base/"library"
        self.library.mkdir()
        self.book=self.library/"book"
        project.create(self.book,"Real local fixture")
        self.key=project.inspect(self.book)["id"]
        self.w=ui.Workspace(self.library)
        self.server=ui.LocalServer(self.w,0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.stop)

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(3)

    def request(self,path,data=None,*,session=True,origin=None,host=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        headers={}
        if session: headers["X-Booksmith-Session"]=self.server.token
        if host: headers["Host"]=host
        body=None
        if data is not None:
            headers.update({"Content-Type":"application/json","Origin":origin or self.server.origin})
            body=json.dumps(data).encode()
        try:
            conn.request("POST" if data is not None else "GET",path,body,headers)
            response=conn.getresponse()
            payload=response.read()
            if response.getheader("Content-Type","").startswith("application/json"):
                payload=json.loads(payload)
            return response.status,payload
        finally:
            conn.close()

    def test_home_library_and_origin_boundary(self):
        status,html=self.request("/",session=False)
        self.assertEqual(status,200)
        self.assertIn(b"BookSmith",html)
        self.assertIn(self.server.token.encode(),html)
        self.assertEqual(self.request("/api/library",session=False)[0],403)
        self.assertEqual(self.request("/api/library",host="other.example")[0],403)
        self.assertEqual(self.request("/api/create",{"title":"Rejected"},origin="https://other.example")[0],403)
        self.assertEqual(self.request("/api/library")[1][0]["id"],self.key)
        self.assertEqual(self.request("/app.js",session=False)[0],200)
        self.assertEqual(self.request("/style.css",session=False)[0],200)

    def test_create_save_stale_and_restore_over_http(self):
        status,p=self.request("/api/create",{"title":"Second local draft"})
        self.assertEqual(status,201)
        key=p["id"]
        route="/api/project?project="+key
        current=self.request(route)[1]
        r=self.request("/api/save",{"project":key,"text":"First revision","expected":current["sha256"]})[1]
        later=self.request("/api/save",{"project":key,"text":"Second revision","expected":r["currentSha256"]})[1]
        self.assertEqual(self.request("/api/save",{"project":key,"text":"Stale","expected":r["currentSha256"]})[0],400)
        self.assertEqual(self.request("/api/restore",{"project":key,"revision":r["currentSha256"],"expected":later["currentSha256"]})[0],200)
        self.assertEqual(self.request(route)[1]["text"],"First revision")
        self.assertEqual(self.request("/api/project?project=../outside")[0],400)

    def make_source(self):
        staging=self.base/"source"
        staging.mkdir()
        (staging/"main.tex").write_text("Original LaTeX")
        digest=source_digest(source_records(staging))
        staging.rename(self.book/"latex"/digest)
        return digest

    def test_source_edits_preserve_parent(self):
        digest=self.make_source()
        status,value=self.request("/api/source?project="+self.key+"&digest="+digest+"&file=main.tex")
        self.assertEqual(status,200)
        status,revision=self.request("/api/edit-source",{"project":self.key,"digest":digest,
            "file":"main.tex","expected":value["sha256"],"text":"Revised LaTeX"})
        self.assertEqual(status,201)
        self.assertEqual((self.book/"latex"/digest/"main.tex").read_text(),"Original LaTeX")
        self.assertEqual((self.book/"latex"/revision["sourceDigest"]/"main.tex").read_text(),"Revised LaTeX")
        self.assertEqual(self.request("/api/source?project="+self.key+"&digest="+digest+"&file=../publication.json")[0],400)

    def test_compile_requires_configuration_and_records_interruption(self):
        digest=self.make_source()
        self.assertEqual(self.request("/api/compile",{"project":self.key,"digest":digest})[0],400)
        j={"id":"a"*32,"projectId":self.key,"status":"RUNNING","sourceDigest":digest,"created":1}
        self.w.write_job(self.book,j)
        recovered=ui.Workspace(self.library)
        self.assertEqual(recovered.jobs(self.book)[0]["status"],"INTERRUPTED_INSPECTION_REQUIRED")

    def test_configured_job_runs_and_persists(self):
        digest=self.make_source()
        self.w.provider=self.base
        self.w.revision="b"*40
        with patch.object(ui,"compile_proof",return_value={"status":"DRAFT_PROOF_VERIFIED","pdfSha256":"c"*64,"pages":1}) as run:
            status,j=self.request("/api/compile",{"project":self.key,"digest":digest})
            self.assertEqual(status,202)
            for _ in range(100):
                with self.w.lock:
                    if self.w.active is None:
                        break
                time.sleep(.02)
            self.assertIsNone(self.w.active)
            self.assertEqual(self.w.jobs(self.book)[0]["status"],"VERIFIED")
            run.assert_called_once_with(self.book.resolve(),self.base,"b"*40,digest,"946684800")

    def test_imported_pdf_requires_exact_digest_and_session(self):
        payload=b"%PDF-2.0\nfixture\n%%EOF"
        key=sha(payload)
        proof=self.book/"verification"/key
        proof.mkdir()
        (proof/"main.pdf").write_bytes(payload)
        (proof/"receipt.json").write_text(json.dumps({"projectId":self.key,"pdfSha256":key}))
        route="/api/pdf?project="+self.key+"&kind=imported&key="+key
        self.assertEqual(self.request(route,session=False)[0],403)
        self.assertEqual(self.request(route),(200,payload))
        (proof/"main.pdf").write_bytes(b"changed")
        self.assertEqual(self.request(route)[0],400)

    def test_snapshot_export_uses_local_private_directory(self):
        status,r=self.request("/api/snapshot",{"project":self.key})
        self.assertEqual(status,201)
        archive=Path(r["path"])
        self.assertEqual(archive.parent,self.library/".snapshots")
        self.assertEqual(sha(archive.read_bytes()),r["sha256"])
        self.assertGreater(r["files"],0)

    def test_storage_research_and_interrupted_acknowledgment(self):
        route="/api/project?project="+self.key
        status,d=self.request(route)
        self.assertEqual(status,200)
        self.assertFalse(d["storage"]["automaticDeletion"])
        self.assertGreater(d["storage"]["freeBytes"],0)
        self.assertFalse(d["modelEnabled"])
        self.assertEqual(self.request("/api/propose",{"project":self.key,"prompt":"Edit","context":""})[0],400)
        status,n=self.request("/api/research-note",{"project":self.key,"title":"Test note","locator":"doi:example","notes":"Unverified"})
        self.assertEqual(status,201)
        self.assertEqual(self.request(route)[1]["research"]["sources"],[n])
        digest=self.make_source()
        j={"id":"a"*32,"projectId":self.key,"status":"INTERRUPTED_INSPECTION_REQUIRED","sourceDigest":digest,"created":1}
        self.w.write_job(self.book,j)
        self.assertEqual(self.request("/api/acknowledge-job",{"project":self.key,"job":j["id"],"confirmed":False})[0],400)
        self.assertEqual(self.request("/api/acknowledge-job",{"project":self.key,"job":j["id"],"confirmed":True})[1]["status"],"INTERRUPTED_ACKNOWLEDGED")
        self.assertEqual(self.request("/api/cancel-job",{"project":self.key,"job":j["id"]})[0],400)

    def test_accessible_job_requires_canonical_source_association(self):
        digest=self.make_source()
        self.w.provider=self.base
        self.w.revision="b"*40
        self.w.accessible_slug="fixture"
        proof="draft-build-test"
        with patch.object(self.w,"proof",return_value=(self.base/"main.pdf",{"sourceDigest":"a"*64})):
            self.assertEqual(self.request("/api/compile-accessible",{"project":self.key,"digest":digest,"proof":proof})[0],400)
        with patch.object(self.w,"proof",return_value=(self.base/"main.pdf",{"sourceDigest":digest})),patch.object(ui,"build_accessible",return_value={"status":"ACCESSIBLE_PROOF_MACHINE_VERIFIED","pdfSha256":"c"*64"}) as build:
            status,j=self.request("/api/compile-accessible",{"project":self.key,"digest":digest,"proof":proof})
            self.assertEqual(status,202)
            for _ in range(100):
                with self.w.lock:
                    if self.w.active is None:
                        break
                time.sleep(.02)
            self.assertIsNone(self.w.active)
            self.assertEqual(self.w.jobs(self.book)[0]["status"],"VERIFIED")
            build.assert_called_once_with(self.book.resolve(),self.book.resolve()/"proofs"/proof,self.base,"b"*40,"fixture")
