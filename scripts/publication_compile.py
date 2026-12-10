"""Compile an explicitly trusted canonical LaTeX snapshot as a local draft proof."""
import argparse
from contextvars import ContextVar
import time
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
from publication_project import inspect, atomic_write
from publication_source import source_records, source_digest

PROVIDER_FILES=("reproducible-publication-build.mjs","scholarly-gate.mjs","pdf-quality.mjs")
SLUG="local-proof"

def sha(data):
    return hashlib.sha256(data).hexdigest()

# Cancellation applies only to subprocesses launched by this execution context.
CANCEL_EVENT = ContextVar("publication_cancel_event",default=None)

class BuildCancelled(RuntimeError):
    pass

def check_cancelled():
    event=CANCEL_EVENT.get()
    if event is not None and event.is_set():
        raise BuildCancelled("Local build cancelled by operator")

def run_stage(argv, cwd, log, timeout, env):
    check_cancelled()
    deadline=time.monotonic()+timeout
    with log.open("xb") as output:
        proc=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=output,
                              stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:
            while True:
                check_cancelled()
                remaining=deadline-time.monotonic()
                if remaining<=0:
                    raise subprocess.TimeoutExpired(argv,timeout)
                try:
                    status=proc.wait(timeout=min(.25,remaining))
                    break
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            # Only signal the process group created by this Popen call.
            try:
                os.killpg(proc.pid,signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            raise
    if status!=0:
        raise RuntimeError("stage failed (exit %s): %s"%(status,log))
    check_cancelled()

def verify_proof(pdf,expected_source):
    result=json.loads((pdf/"booksmith-reproducible-build.json").read_text())
    quality=json.loads((pdf/"draft-quality.json").read_text())
    def artifact(name):
        p=pdf/name
        if not p.is_file() or p.is_symlink():
            raise ValueError("missing proof artifact: "+name)
        return p.read_bytes()
    payload=artifact("main.pdf")
    if not payload.startswith(b"%PDF-") or b"%%EOF" not in payload[-2048:]:
        raise ValueError("invalid PDF envelope")
    actual=sha(payload)
    if (result.get("schema")!="aift.reproducible-build.v1" or result.get("status")!="PASS" or
        result.get("sourceDigest")!=expected_source or
        any(result.get(k)!=actual for k in ("pdfSha256","firstSha256","secondSha256")) or
        any(sha(artifact(name))!=actual for name in ("repro-first.pdf","repro-second.pdf")) or
        result.get("logSha256")!=sha(artifact("main.log")) or
        result.get("firstConverterWarnings")!=[] or result.get("secondConverterWarnings")!=[]):
        raise ValueError("reproducible proof evidence mismatch")
    geometry=quality.get("geometry",{})
    metadata=quality.get("metadata",{})
    diag=quality.get("diagnostics",{})
    if (quality.get("schema")!="aift.pdf-quality.v1" or quality.get("pdfSha256")!=actual or
        quality.get("logSha256")!=result.get("logSha256") or
        not isinstance(geometry.get("pages"),int) or geometry["pages"]<=0 or
        not isinstance(geometry.get("words"),int) or geometry["words"]<=0 or
        geometry.get("violations")!=[] or diag.get("overfull")!=0 or diag.get("unresolved") is not False or
        metadata.get("title") is not True or metadata.get("author") is not True or
        quality.get("errors") not in ([],["Missing title, author or tagging"])):
        raise ValueError("draft proof quality evidence rejected")
    return {"pdfSha256":actual,"pages":geometry["pages"],"words":geometry["words"],
            "tagged":metadata.get("tagged") is True,"editorialReview":quality.get("editorialReview"),
            "reproducible":True}

def compile_proof(project, provider, revision, digest, epoch, timeout=1900):
    project,provider=Path(project),Path(provider)
    manifest=inspect(project)
    project=project.resolve(strict=True)
    if not re.fullmatch(r"[0-9a-f]{40}",revision) or not re.fullmatch(r"[0-9a-f]{64}",digest):
        raise ValueError("full provider commit and source digest required")
    if not re.fullmatch(r"[0-9]{1,12}",str(epoch)) or not 1<=timeout<=7200:
        raise ValueError("invalid epoch or timeout")
    if provider.is_symlink() or not provider.is_dir():
        raise ValueError("trusted provider checkout required")
    source=project/"latex"/digest
    records=source_records(source)
    if source_digest(records)!=digest or not any(n=="main.tex" for n,_ in records):
        raise ValueError("canonical source digest mismatch")
    # Never execute a local latexmk configuration from the manuscript.
    if any(Path(n).name in ("latexmkrc",".latexmkrc") for n,_ in records):
        raise ValueError("project latexmk configuration requires separate trusted setup")
    run=Path(tempfile.mkdtemp(prefix="draft-build-",dir=project/"proofs"))
    report={"schema":"aift.local-publication-compile.v1","status":"FAILED","projectId":manifest["id"],
            "sourceDigest":digest,"providerRevision":revision,"sourceDateEpoch":str(epoch),
            "publicationAuthorized":False,"semanticAcceptance":False,"pdfUAConformanceVerified":False,
            "workspace":str(run),"providerFiles":{}}
    try:
        scripts=run/"scripts"
        scripts.mkdir(mode=0o700)
        for name in PROVIDER_FILES:
            data=subprocess.check_output(["git","-C",str(provider.resolve()),"show",revision+":scripts/"+name],
                                         stderr=subprocess.DEVNULL,timeout=30)
            (scripts/name).write_bytes(data)
            report["providerFiles"][name]=sha(data)
        # The provider only reads this isolated source copy and writes new artifacts here.
        latex=run/"books"/SLUG/"exports"/"latex"
        latex.mkdir(parents=True)
        for name,expected in records:
            data=(source/name).read_bytes()
            if sha(data)!=expected:
                raise ValueError("source changed during copy")
            dest=latex/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
        if source_digest(source_records(latex))!=digest:
            raise ValueError("isolated source mismatch")
        env={**os.environ,"SOURCE_DATE_EPOCH":str(epoch),"FORCE_SOURCE_DATE":"1","TZ":"UTC"}
        run_stage(["node","scripts/reproducible-publication-build.mjs",SLUG],
                  run,run/"compile.log",timeout,env)
        pdf=run/"books"/SLUG/"exports"/"pdf"
        # Existing Booksmith quality audit also checks tagging. For this canonical
        # draft, only tagging may be absent; all other integrity checks still apply.
        js='import fs from "node:fs"; import {audit} from "./scripts/pdf-quality.mjs"; const p=process.argv[1]; fs.writeFileSync(p+"/draft-quality.json",JSON.stringify(audit(p),null,2)+"\\n",{flag:"wx"});'
        run_stage(["node","--input-type=module","-e",js,str(pdf)],run,run/"quality.log",120,env)
        report.update(verify_proof(pdf,digest))
        if source_digest(source_records(source))!=digest:
            raise ValueError("project source changed during compilation")
        report.update(status="DRAFT_PROOF_VERIFIED",pdf=str(pdf/"main.pdf"))
    except BuildCancelled as exc:
        report.update(status="CANCELLED",error=str(exc))
    except Exception as exc:
        report["error"]=str(exc)
    finally:
        atomic_write(run/"compile-report.json",json.dumps(report,indent=2)+"\n")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    p.add_argument("--provider",type=Path,required=True,help="Explicitly trusted local Booksmith git checkout")
    p.add_argument("--revision",required=True)
    p.add_argument("--source-digest",required=True)
    p.add_argument("--epoch",required=True)
    p.add_argument("--timeout",type=int,default=1900)
    a=p.parse_args()
    report=compile_proof(a.project,a.provider,a.revision,a.source_digest,a.epoch,a.timeout)
    print(json.dumps(report,indent=2))
    return 0 if report["status"]=="DRAFT_PROOF_VERIFIED" else 2

if __name__=="__main__":
    raise SystemExit(main())
