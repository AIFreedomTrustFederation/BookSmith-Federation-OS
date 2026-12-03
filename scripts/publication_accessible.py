"""Run the pinned Booksmith accessibility pipeline on an exact local source snapshot."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from publication_project import inspect, atomic_write
from publication_compile import verify_proof, run_stage, SLUG, BuildCancelled
from publication_source import source_records, source_digest, sha
from publication_evidence import import_evidence

SCRIPTS=("accessible-publication.mjs","tagged-pdf-probe.mjs","scholarly-gate.mjs",
         "pdf-quality.mjs","mathml-review-queue.py","assemble-mathml-candidate.py",
         "accept-mathml-embedding.sh","audit-pdf-mathml.py","audit-mathml-occurrences.py",
         "compare-pdf-builds.py","validate-pdfua.py","prepare-publication-review.mjs")
TESTS=("test_mathml_embedding.py","test_mathml_review_queue.py","test_pdfua_validation.py")

def build_accessible(project, proof, provider, revision, slug, timeout=7200):
    project,proof,provider=map(Path,(project,proof,provider))
    manifest=inspect(project)
    project=project.resolve(strict=True)
    if (proof.is_symlink() or not proof.is_dir() or
        proof.resolve().parent!=project/"proofs"):
        raise ValueError("proof must be a local project proof directory")
    proof=proof.resolve()
    if not re.fullmatch(r"[0-9a-f]{40}",revision) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*",slug):
        raise ValueError("full provider commit and valid compatibility slug required")
    if not 1<=timeout<=14400 or provider.is_symlink() or not provider.is_dir():
        raise ValueError("invalid deadline or provider checkout")
    previous=json.loads((proof/"compile-report.json").read_text())
    digest=previous.get("sourceDigest","")
    if (previous.get("schema")!="aift.local-publication-compile.v1"
        or previous.get("status")!="DRAFT_PROOF_VERIFIED"
        or previous.get("projectId")!=manifest["id"]
        or not re.fullmatch(r"[0-9a-f]{64}",digest)):
        raise ValueError("verified local canonical proof required")
    old_pdf=proof/"books"/SLUG/"exports"/"pdf"
    verified=verify_proof(old_pdf,digest)
    if verified["pdfSha256"]!=previous.get("pdfSha256"):
        raise ValueError("canonical proof digest differs")
    repro=old_pdf/"booksmith-reproducible-build.json"
    repro_data=repro.read_bytes()
    epoch=str(json.loads(repro_data)["sourceDateEpoch"])
    if epoch!=previous.get("sourceDateEpoch") or not re.fullmatch(r"[0-9]{1,12}",epoch):
        raise ValueError("canonical epoch mismatch")
    source=project/"latex"/digest
    records=source_records(source)
    if source_digest(records)!=digest or any(Path(n).name in ("latexmkrc",".latexmkrc") for n,_ in records):
        raise ValueError("source changed or contains local compiler configuration")
    run=Path(tempfile.mkdtemp(prefix="accessible-build-",dir=project/"proofs"))
    report={"schema":"aift.local-accessible-compile.v1","status":"FAILED","projectId":manifest["id"],
            "sourceDigest":digest,"providerRevision":revision,"sourceDateEpoch":epoch,
            "canonicalPdfSha256":verified["pdfSha256"],"compatibilitySlug":slug,
            "workspace":str(run),"providerFiles":{},"publicationAuthorized":False,
            "semanticAcceptance":False,"humanAccessibilityReviewPassed":False,
            "pdfUAConformanceVerified":False}
    try:
        for folder,names in (("scripts",SCRIPTS),("tests",TESTS)):
            (run/folder).mkdir(mode=0o700)
            for name in names:
                data=subprocess.check_output(["git","-C",str(provider.resolve()),"show",
                    revision+":"+folder+"/"+name],stderr=subprocess.DEVNULL,timeout=30)
                (run/folder/name).write_bytes(data)
                report["providerFiles"][folder+"/"+name]=sha(data)
        export=run/"books"/slug/"exports"
        latex=export/"latex"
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
        pdf=export/"pdf"
        pdf.mkdir()
        (pdf/repro.name).write_bytes(repro_data)
        evidence=run/"evidence"
        env={**os.environ,"SOURCE_DATE_EPOCH":epoch,"TZ":"UTC","FORCE_SOURCE_DATE":"1",
             "BOOKSMITH_VALIDATE_PDFUA":"1","PYTHONDONTWRITEBYTECODE":"1"}
        run_stage(["node","scripts/accessible-publication.mjs",slug,"--evidence-dir",str(evidence)],
                  run,run/"accessibility.log",timeout,env)
        pipeline=json.loads((evidence/"pipeline-report.json").read_text())
        if (pipeline.get("status")!="TECHNICAL_PASS_REVIEW_REQUIRED" or
            pipeline.get("sourceDigest")!=digest or pipeline.get("pdfUAMachineChecksPassed") is not True or
            pipeline.get("orderedAssociationPassed") is not True):
            raise ValueError("accessibility pipeline evidence rejected")
        acceptance=evidence/"embedding"
        # Recheck actual independent PDFs and reports, not just process exit.
        receipt=import_evidence(project,acceptance,verify_only=True,expected_source=digest)
        if receipt["pdfSha256"]!=pipeline.get("pdfSha256") or source_digest(source_records(source))!=digest:
            raise ValueError("accessible proof or project source mismatch")
        review=evidence/"human-review"/"review-queue.json"
        queue=json.loads(review.read_text())
        if (queue.get("status")!="REVIEW_REQUIRED" or
            queue.get("technical",{}).get("pdfSha256")!=receipt["pdfSha256"] or
            queue.get("technical",{}).get("sourceDigest")!=digest):
            raise ValueError("review queue association failed")
        report.update(status="ACCESSIBLE_PROOF_MACHINE_VERIFIED",pdfSha256=receipt["pdfSha256"],
                      formulaOccurrences=receipt["formulaOccurrences"],validatorCounts=receipt["validatorCounts"],
                      acceptance=str(acceptance),reviewQueue=str(review),
                      reviewQueueSha256=sha(review.read_bytes()),technicalReceipt=receipt)
    except BuildCancelled as exc:
        report.update(status="CANCELLED",error=str(exc))
    except Exception as exc:
        report["error"]=str(exc)
    finally:
        atomic_write(run/"accessible-report.json",json.dumps(report,indent=2)+"\n")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    p.add_argument("--proof",required=True,type=Path)
    p.add_argument("--provider",required=True,type=Path)
    p.add_argument("--revision",required=True)
    p.add_argument("--slug",required=True)
    p.add_argument("--timeout",type=int,default=7200)
    a=p.parse_args()
    r=build_accessible(a.project,a.proof,a.provider,a.revision,a.slug,a.timeout)
    print(json.dumps(r,indent=2))
    return 0 if r["status"]=="ACCESSIBLE_PROOF_MACHINE_VERIFIED" else 2

if __name__=="__main__":
    raise SystemExit(main())
