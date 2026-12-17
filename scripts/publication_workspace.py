"""Loopback-only, single-operator Phase 1 publication workspace."""
import argparse
import fcntl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import threading
import time
from urllib.parse import urlsplit, parse_qs
import uuid

import publication_project as project
from publication_source import source_records, source_digest, sha
from publication_compile import compile_proof, verify_proof, SLUG, CANCEL_EVENT
from publication_latex_edit import edit_source
from publication_snapshot import export_snapshot
from publication_accessible import build_accessible
from publication_evidence import import_evidence
from publication_research import add_source, propose, list_records
import tempfile

HEX = re.compile(r"[0-9a-f]{64}")
JOB = re.compile(r"[0-9a-f]{32}")
BUILD = re.compile(r"draft-build-[A-Za-z0-9_]+")
ACCESSIBLE = re.compile(r"accessible-build-[A-Za-z0-9_]+")
ASSETS = Path(__file__).resolve().with_name("publication_ui")
MAX_BODY = 2 * 1024 * 1024

def read_json(p):
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 16*1024*1024:
        raise ValueError("Invalid local record")
    return json.loads(p.read_text(encoding="utf-8"))

def regular_inside(root, p):
    if p.is_symlink() or not p.is_file() or root.resolve() not in p.resolve().parents:
        raise ValueError("Invalid local file")
    # Refuse linked intermediate directories, even if they point inside.
    for parent in p.parents:
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError("Linked directory refused")
    return p

class Workspace:
    def __init__(self, library, extra=(), provider=None, revision=None, epoch="946684800", accessible_slug=None, model=None):
        self.library = Path(library)
        if self.library.is_symlink() or not self.library.is_dir():
            raise ValueError("Existing private library directory required")
        self.library = self.library.resolve()
        self.paths = {}
        self.lock = threading.RLock()
        self.active = None
        self.cancel_event = None
        self.provider = Path(provider) if provider else None
        self.revision = revision
        self.epoch = str(epoch)
        self.accessible_slug = accessible_slug
        self.model = model
        if accessible_slug is not None and not re.fullmatch(r"[a-z0-9][a-z0-9-]*",accessible_slug):
            raise ValueError("Invalid accessibility compatibility slug")
        if self.provider is not None:
            if self.provider.is_symlink() or not self.provider.is_dir() or not re.fullmatch(r"[0-9a-f]{40}", revision or ""):
                raise ValueError("Trusted provider and full revision required")
            self.provider = self.provider.resolve()
        if not re.fullmatch(r"[0-9]{1,12}",self.epoch):
            raise ValueError("Invalid epoch")
        for p in sorted(self.library.iterdir()):
            if p.is_dir() and not p.is_symlink() and (p/"publication.json").is_file():
                self.add(p)
        for p in extra:
            self.add(Path(p))
        # Never silently resume a previously running compiler.
        for p in self.paths.values():
            for job in self.jobs(p):
                if job["status"] in ("QUEUED","RUNNING","CANCELLATION_REQUESTED"):
                    job["status"]="INTERRUPTED_INSPECTION_REQUIRED"
                    self.write_job(p,job)

    def add(self,p):
        m=project.inspect(p)
        key=m["id"]
        uuid.UUID(key)
        real=p.resolve()
        if key in self.paths and self.paths[key]!=real:
            raise ValueError("Duplicate project identity; choose one restored copy")
        self.paths[key]=real
        return m

    def get(self,key):
        if key not in self.paths:
            raise ValueError("Unknown publication")
        p=self.paths[key]
        if p.is_symlink() or project.inspect(p)["id"]!=key:
            raise ValueError("Project identity changed")
        return p

    def list(self):
        return [project.inspect(p) for p in self.paths.values()]

    def create(self,title):
        if not isinstance(title,str) or not title.strip() or len(title)>250:
            raise ValueError("Title required (maximum 250 characters)")
        p=self.library/("publication-"+uuid.uuid4().hex)
        project.create(p,title.strip())
        return self.add(p)

    def source(self,p,digest):
        if not isinstance(digest,str) or not HEX.fullmatch(digest):
            raise ValueError("Invalid source digest")
        root=p/"latex"/digest
        records=source_records(root)
        if source_digest(records)!=digest:
            raise ValueError("Source integrity mismatch")
        return root,records

    def sources(self,p):
        result=[]
        for root in sorted((p/"latex").iterdir()):
            if not HEX.fullmatch(root.name):
                continue
            try:
                _,records=self.source(p,root.name)
                result.append({"digest":root.name,"files":[{"path":n,"sha256":h} for n,h in records if Path(n).suffix in (".tex",".bib")]})
            except (ValueError,OSError):
                result.append({"digest":root.name,"error":"Source integrity check failed","files":[]})
        return result

    def read_source(self,p,digest,name):
        root,records=self.source(p,digest)
        if name not in dict(records) or Path(name).suffix not in (".tex",".bib"):
            raise ValueError("Unknown editable source file")
        data=regular_inside(root,root/name).read_bytes()
        if sha(data)!=dict(records)[name] or len(data)>MAX_BODY:
            raise ValueError("Source changed or too large")
        return {"text":data.decode("utf-8"),"sha256":sha(data)}

    def proof(self,p,kind,key):
        if kind=="imported" and HEX.fullmatch(key):
            root=p/"verification"/key
            receipt=read_json(regular_inside(p,root/"receipt.json"))
            pdf=regular_inside(p,root/"main.pdf")
            if (receipt.get("projectId")!=project.inspect(p)["id"] or receipt.get("pdfSha256")!=key or
                sha(pdf.read_bytes())!=key):
                raise ValueError("Imported proof integrity mismatch")
            return pdf,{"kind":kind,"key":key,"sha256":key,"sourceDigest":receipt.get("externalSourceDigest"),
                        "label":"Imported technical evidence","validatorCounts":receipt.get("validatorCounts"),
                        "publicationAuthorized":False}
        if kind=="canonical" and BUILD.fullmatch(key):
            root=p/"proofs"/key
            report=read_json(regular_inside(p,root/"compile-report.json"))
            if report.get("projectId")!=project.inspect(p)["id"] or report.get("status")!="DRAFT_PROOF_VERIFIED":
                raise ValueError("Unverified draft proof")
            pdf=root/"books"/SLUG/"exports"/"pdf"
            regular_inside(p,pdf/"main.pdf")
            verified=verify_proof(pdf,report.get("sourceDigest"))
            if verified["pdfSha256"]!=report.get("pdfSha256"):
                raise ValueError("Canonical proof digest mismatch")
            return pdf/"main.pdf",{"kind":kind,"key":key,"sha256":verified["pdfSha256"],
                "sourceDigest":report.get("sourceDigest"),"label":"Reproducible canonical draft",
                "pages":verified["pages"],"editorialReview":verified.get("editorialReview"),
                "publicationAuthorized":False}
        if kind=="accessible" and ACCESSIBLE.fullmatch(key):
            root=p/"proofs"/key
            report=read_json(regular_inside(p,root/"accessible-report.json"))
            if report.get("projectId")!=project.inspect(p)["id"] or report.get("status")!="ACCESSIBLE_PROOF_MACHINE_VERIFIED":
                raise ValueError("Unverified accessible proof")
            evidence=root/"evidence"/"embedding"
            receipt=import_evidence(p,evidence,verify_only=True,expected_source=report["sourceDigest"])
            if receipt["pdfSha256"]!=report.get("pdfSha256"):
                raise ValueError("Accessible proof digest mismatch")
            first=read_json(regular_inside(root,evidence/"first.json"))
            pdf=regular_inside(root,Path(first["work"])/"main.pdf")
            review=regular_inside(root,root/"evidence"/"human-review"/"review-queue.json")
            if sha(review.read_bytes())!=report.get("reviewQueueSha256"):
                raise ValueError("Review queue digest mismatch")
            queue=read_json(review)
            if queue.get("technical",{}).get("pdfSha256")!=receipt["pdfSha256"]:
                raise ValueError("Review association mismatch")
            return pdf,{"kind":kind,"key":key,"sha256":receipt["pdfSha256"],"sourceDigest":report["sourceDigest"],
                        "label":"Accessible proof · machine verified","validatorCounts":receipt["validatorCounts"],
                        "formulaOccurrences":receipt["formulaOccurrences"],"reviewRequired":True,
                        "publicationAuthorized":False}
        raise ValueError("Unknown proof")

    def proofs(self,p):
        result=[]
        for kind,folder,pattern in (("imported","verification",HEX),("canonical","proofs",BUILD),("accessible","proofs",ACCESSIBLE)):
            for item in sorted((p/folder).iterdir()):
                if pattern.fullmatch(item.name):
                    try:
                        result.append(self.proof(p,kind,item.name)[1])
                    except (ValueError,OSError,KeyError,TypeError):
                        result.append({"kind":kind,"key":item.name,"label":"Incomplete or invalid proof","error":True})
        return result

    def job_dir(self,p):
        path=p/"provenance"/"workspace-jobs"
        if path.is_symlink():
            raise ValueError("Linked job directory refused")
        path.mkdir(mode=0o700,exist_ok=True)
        return path

    def jobs(self,p):
        result=[]
        for file in sorted(self.job_dir(p).glob("*.json")):
            if JOB.fullmatch(file.stem):
                j=read_json(file)
                if j.get("id")!=file.stem or j.get("projectId")!=project.inspect(p)["id"]:
                    raise ValueError("Invalid job identity")
                result.append(j)
        return sorted(result,key=lambda j:j.get("created",0),reverse=True)

    def write_job(self,p,j):
        project.atomic_write(self.job_dir(p)/(j["id"]+".json"),json.dumps(j,indent=2)+"\n")

    def start_compile(self,p,digest,proof_key=None):
        if self.provider is None:
            raise ValueError("Configure a trusted Booksmith provider at launch")
        if self.active is not None:
            raise ValueError("A compilation is already running")
        if any(j["status"]=="INTERRUPTED_INSPECTION_REQUIRED" for j in self.jobs(p)):
            raise ValueError("Inspect interrupted jobs before launching another compilation")
        self.source(p,digest)
        if proof_key is not None:
            if not self.accessible_slug or not isinstance(proof_key,str) or not BUILD.fullmatch(proof_key):
                raise ValueError("Configure accessibility slug and select a verified canonical proof")
            _,canonical=self.proof(p,"canonical",proof_key)
            if canonical["sourceDigest"]!=digest:
                raise ValueError("Canonical proof source mismatch")
        minimum=(1024 if proof_key else 512)*1024*1024
        if shutil.disk_usage(p).free < minimum:
            raise ValueError("Insufficient free storage for this build")
        j={"id":uuid.uuid4().hex,"projectId":project.inspect(p)["id"],"status":"QUEUED",
           "sourceDigest":digest,"providerRevision":self.revision,"created":time.time(),
           "mode":"accessible" if proof_key else "canonical","canonicalProof":proof_key,
           "publicationAuthorized":False}
        self.write_job(p,j)
        self.active=j["id"]
        event=threading.Event()
        self.cancel_event=event
        def worker():
            context=CANCEL_EVENT.set(event)
            try:
                with self.lock:
                    j["status"]="CANCELLATION_REQUESTED" if event.is_set() else "RUNNING"
                    self.write_job(p,j)
                result=(build_accessible(p,p/"proofs"/proof_key,self.provider,self.revision,self.accessible_slug)
                        if proof_key else compile_proof(p,self.provider,self.revision,digest,self.epoch))
                with self.lock:
                    j["status"]="VERIFIED" if result.get("status")==("ACCESSIBLE_PROOF_MACHINE_VERIFIED" if proof_key else "DRAFT_PROOF_VERIFIED") else "FAILED"
                    if result.get("status")=="CANCELLED":
                        j["status"]="CANCELLED"
                    j["result"]={k:result.get(k) for k in ("status","pdfSha256","pages","error","workspace")}
                    self.write_job(p,j)
            except Exception:
                with self.lock:
                    j["status"]="FAILED"
                    j["message"]="Compilation or evidence recording failed; inspect local proof directory."
                    self.write_job(p,j)
            finally:
                with self.lock:
                    self.active=None
                    self.cancel_event=None
                CANCEL_EVENT.reset(context)
        threading.Thread(target=worker,daemon=False).start()
        return j.copy()

    def cancel(self,p,key):
        job=next((j for j in self.jobs(p) if j["id"]==key),None)
        if not job or self.active!=key or self.cancel_event is None or job["status"] not in ("QUEUED","RUNNING","CANCELLATION_REQUESTED"):
            raise ValueError("No matching active supervised job")
        self.cancel_event.set()
        job["status"]="CANCELLATION_REQUESTED"
        self.write_job(p,job)
        return job

    def acknowledge_interrupted(self,p,key,confirmed):
        if self.active is not None or confirmed is not True or not isinstance(key,str) or not JOB.fullmatch(key):
            raise ValueError("Inspect prior processes and explicitly confirm they have stopped")
        job=next((j for j in self.jobs(p) if j["id"]==key),None)
        if not job or job["status"]!="INTERRUPTED_INSPECTION_REQUIRED":
            raise ValueError("Only interrupted jobs may be acknowledged")
        job["status"]="INTERRUPTED_ACKNOWLEDGED"
        job["acknowledgedAt"]=time.time()
        job["message"]="Operator confirmed prior build processes stopped; evidence retained. No proof acceptance."
        self.write_job(p,job)
        return job

    def storage(self,p):
        totals={}
        for name in project.FOLDERS:
            total=0
            for folder,dirs,files in os.walk(p/name,followlinks=False):
                dirs[:]=[d for d in dirs if not (Path(folder)/d).is_symlink()]
                for file in files:
                    path=Path(folder)/file
                    if not path.is_symlink() and path.is_file():
                        total+=path.stat().st_size
            totals[name]=total
        usage=shutil.disk_usage(p)
        return {"projectBytes":sum(totals.values()),"folders":totals,"freeBytes":usage.free,
                "totalBytes":usage.total,"automaticDeletion":False}

    def snapshot(self,p):
        if self.active is not None:
            raise ValueError("Wait for active compilation before taking a snapshot")
        root=self.library/".snapshots"
        if root.is_symlink():
            raise ValueError("Linked snapshot directory refused")
        root.mkdir(mode=0o700,exist_ok=True)
        filename=project.inspect(p)["id"]+"-"+uuid.uuid4().hex+".zip"
        result=export_snapshot(p,root/filename)
        return {**result,"path":str(root/filename)}

    def detail(self,p):
        text=project.read(p)
        return {"project":project.inspect(p),"text":text,"sha256":project.manuscript_digest(text),
                "history":project.history(p),"sources":self.sources(p),"proofs":self.proofs(p),
                "jobs":self.jobs(p),"compileEnabled":self.provider is not None,"active":self.active,
                "accessibleEnabled":self.provider is not None and self.accessible_slug is not None,
                "storage":self.storage(p),"research":list_records(p),"modelEnabled":self.model is not None}

class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,workspace,port=8796):
        self.workspace=workspace
        self.token=secrets.token_hex(32)
        super().__init__(("127.0.0.1",port),Handler)
        self.origin="http://127.0.0.1:"+str(self.server_port)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass  # No manuscript or session data in shared HTTP logs.

    def send_data(self,status,data,ctype):
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def json(self,status,value):
        self.send_data(status,json.dumps(value,ensure_ascii=False).encode("utf-8"),"application/json; charset=utf-8")

    def authorized(self,mutation=False):
        if self.headers.get("Host")!=self.server.origin.removeprefix("http://") or self.headers.get("Sec-Fetch-Site")=="cross-site":
            self.json(403,{"error":"Local origin required"})
            return False
        if mutation and self.headers.get("Origin")!=self.server.origin:
            self.json(403,{"error":"Same-origin mutation required"})
            return False
        return True

    def session(self):
        if not secrets.compare_digest(self.headers.get("X-Booksmith-Session",""),self.server.token):
            self.json(403,{"error":"Local session required"})
            return False
        return True

    def do_GET(self):
        if not self.authorized():
            return
        route=urlsplit(self.path)
        if route.path in ("/","/app.js","/style.css"):
            name={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[route.path]
            data=(ASSETS/name).read_bytes()
            if name=="index.html":
                data=data.replace(b"__LOCAL_SESSION__",self.server.token.encode())
            self.send_data(200,data,{"index.html":"text/html; charset=utf-8","app.js":"text/javascript; charset=utf-8","style.css":"text/css; charset=utf-8"}[name])
            return
        if not self.session():
            return
        w=self.server.workspace
        params=parse_qs(route.query)
        def arg(name):
            values=params.get(name,[])
            if len(values)!=1:
                raise ValueError("Missing or repeated "+name)
            return values[0]
        try:
            with w.lock:
                if route.path=="/api/library":
                    return self.json(200,w.list())
                p=w.get(arg("project"))
                if route.path=="/api/project":
                    return self.json(200,w.detail(p))
                if route.path=="/api/source":
                    return self.json(200,w.read_source(p,arg("digest"),arg("file")))
                if route.path=="/api/pdf":
                    pdf,_=w.proof(p,arg("kind"),arg("key"))
                    if pdf.stat().st_size>128*1024*1024:
                        raise ValueError("Proof too large for local preview")
                    return self.send_data(200,pdf.read_bytes(),"application/pdf")
                self.json(404,{"error":"Unknown local route"})
        except (ValueError,OSError,KeyError,TypeError) as exc:
            self.json(400,{"error":str(exc)})

    def do_POST(self):
        if not self.authorized(True) or not self.session():
            return
        w=self.server.workspace
        try:
            if self.headers.get_content_type()!="application/json":
                raise ValueError("JSON body required")
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=MAX_BODY:
                raise ValueError("Invalid request size")
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError("Object required")
            with w.lock:
                if self.path=="/api/create":
                    return self.json(201,w.create(data.get("title")))
                p=w.get(data["project"])
                if self.path=="/api/research-note":
                    return self.json(201,add_source(p,data["title"],data.get("locator",""),data.get("notes","")))
                if self.path=="/api/propose":
                    if not w.model:
                        raise ValueError("Local model is not configured")
                    if w.active is not None:
                        raise ValueError("Wait for the current local compilation")
                    return self.json(201,propose(p,w.model,data["prompt"],data.get("context","")))
                if self.path=="/api/save":
                    if not isinstance(data["text"],str) or not HEX.fullmatch(data["expected"]):
                        raise ValueError("Invalid draft or digest")
                    return self.json(200,project.save(p,data["text"],data["expected"]))
                if self.path=="/api/restore":
                    return self.json(200,project.restore_revision(p,data["revision"],data["expected"]))
                if self.path=="/api/edit-source":
                    if not isinstance(data["text"],str):
                        raise ValueError("Text required")
                    with tempfile.TemporaryDirectory(dir=p/"artifacts") as tmp:
                        replacement=Path(tmp)/"replacement.tex"
                        replacement.write_text(data["text"],encoding="utf-8")
                        result=edit_source(p,data["digest"],data["file"],replacement,data["expected"])
                    return self.json(201,result)
                if self.path=="/api/snapshot":
                    return self.json(201,w.snapshot(p))
                if self.path=="/api/cancel-job":
                    return self.json(202,w.cancel(p,data["job"]))
                if self.path=="/api/acknowledge-job":
                    return self.json(200,w.acknowledge_interrupted(p,data["job"],data.get("confirmed")))
                if self.path=="/api/compile-accessible":
                    return self.json(202,w.start_compile(p,data["digest"],data["proof"]))
                if self.path=="/api/compile":
                    return self.json(202,w.start_compile(p,data["digest"]))
                self.json(404,{"error":"Unknown local route"})
        except (ValueError,OSError,KeyError,TypeError) as exc:
            self.json(400,{"error":str(exc)})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--library",type=Path,required=True)
    p.add_argument("--project",type=Path,action="append",default=[])
    p.add_argument("--provider",type=Path)
    p.add_argument("--revision")
    p.add_argument("--epoch",default="946684800")
    p.add_argument("--port",type=int,default=8796)
    p.add_argument("--accessible-slug")
    p.add_argument("--model",help="Explicit local llama.cpp model name at 127.0.0.1:8080")
    a=p.parse_args()
    os.umask(0o077)
    # Hold the library lock for the entire process lifetime, including worker shutdown.
    if a.library.is_symlink() or not a.library.is_dir():
        raise ValueError("Existing private library required")
    fd=os.open(a.library/".workspace.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except (OSError,AttributeError):
        os.close(fd)
        raise SystemExit("Library lock unavailable or another workspace owns this library")
    # Keep the descriptor open until process exit; no second runtime over this library.
    w=Workspace(a.library,a.project,a.provider,a.revision,a.epoch,a.accessible_slug,a.model)
    with LocalServer(w,a.port) as server:
        print("BookSmith local workspace: "+server.origin,flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Closing workspace; active compilation may finish before exit.",flush=True)

if __name__=="__main__":
    main()
