"""Import technical evidence from a trusted local Booksmith run, not release approval."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from publication_project import inspect, read as read_manuscript

REQUIRED = ("candidateBuildsPassed","byteIdenticalBuilds","embeddingCoveragePassed",
            "artifactHashesVerified","independentBuildDirectories","identicalEffectiveInputs",
            "pdfQualityPassed","orderedAssociationPassed","pdfUAMachineValidationRequested","pdfUAMachineChecksPassed")
def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def import_evidence(project, evidence, *, verify_only=False, expected_source=None):
    project, evidence = Path(project), Path(evidence)
    manifest = inspect(project)
    evidence = evidence.resolve(strict=True)
    def file(name):
        p = evidence / name
        require(p.is_file() and not p.is_symlink() and evidence in p.resolve().parents, "invalid evidence path: "+name)
        require(p.stat().st_size <= 128*1024*1024, "evidence file too large")
        return p.read_bytes()
    names = ("acceptance-report.json","first.json","second.json","first-embedding.json",
             "second-embedding.json","first-occurrences.json","second-occurrences.json","pdfua/report.json","pdfua/verapdf.xml")
    records = {name:file(name) for name in names}
    a = json.loads(records["acceptance-report.json"])
    require(a.get("schema")=="aift.accessible-publication-test.v1" and all(a.get(k) is True for k in REQUIRED),
            "complete Booksmith technical evidence required")
    require(len(a.get("builds",[]))==2,"two independent builds required")
    builds=[]
    payload=None
    for index, run in enumerate(("first","second")):
        b=json.loads(records[run+".json"])
        coverage=json.loads(records[run+"-embedding.json"])
        order=json.loads(records[run+"-occurrences.json"])
        work=Path(b["work"]).resolve(strict=True)
        p=work/"main.pdf"
        require(p.is_file() and not p.is_symlink() and p.stat().st_size<=128*1024*1024,"invalid candidate PDF")
        data=p.read_bytes()
        digest=sha(data)
        require(data.startswith(b"%PDF-") and b"%%EOF" in data[-2048:],"invalid PDF envelope")
        require(b.get("status")=="EXTERNAL_MATHML_CANDIDATE" and b.get("targetStandard")=="PDF/UA-2" and
                b.get("quality",{}).get("status")=="PASS" and b.get("pdfSha256")==digest==a["builds"][index].get("pdfSha256"),
                "candidate digest or status mismatch")
        count=coverage.get("expectedOccurrences")
        require(type(count) is int and count>0 and coverage.get("status")=="EMBEDDING_COVERAGE_PASS" and
                coverage.get("pdfSha256")==digest and coverage.get("formulaTags")==count==coverage.get("matchedOccurrences") and
                coverage.get("missingMathML")==0==coverage.get("multipleMathML") and
                order.get("status")=="ORDERED_ASSOCIATION_PASS" and order.get("pdfSha256")==digest and
                order.get("expectedOccurrences")==count==order.get("actualOccurrences")==order.get("orderedMatches") and
                order.get("inventorySha256")==b.get("companion",{}).get("inventorySha256"),
                "mathematical evidence mismatch")
        builds.append((work,digest,b,count))
        if index==0:
            payload=data
    x,y=builds
    require(x[0]!=y[0] and x[1]==y[1] and x[3]==y[3],"independent identical builds required")
    for key in ("sourceDigest","candidateSourceDigest","reproducibilityProfile","companion"):
        require(bool(x[2].get(key)) and x[2][key]==y[2].get(key),"effective build inputs differ: "+key)
    if expected_source is not None:
        require(x[2]["sourceDigest"]==expected_source,"candidate source differs from selected project revision")
    ua=json.loads(records["pdfua/report.json"])
    counts=ua.get("counts",{})
    require(ua.get("status")=="MACHINE_CHECKS_PASS_REVIEW_REQUIRED" and ua.get("machineChecksPassed") is True and
            ua.get("pdfSha256")==x[1] and ua.get("validatorExitStatus")==0 and counts.get("failedRules")==0 and
            counts.get("failedChecks")==0 and type(counts.get("passedChecks")) is int and counts["passedChecks"]>0 and
            ua.get("rawReportSha256")==sha(records["pdfua/verapdf.xml"]),"validator evidence mismatch")
    receipt={"schema":"aift.local-publication-evidence.v1","status":"TECHNICAL_EVIDENCE_IMPORTED",
             "projectId":manifest["id"],"localDraftSha256":sha(read_manuscript(project).encode("utf-8")),
             "externalSourceDigest":x[2]["sourceDigest"],"pdfSha256":x[1],"formulaOccurrences":x[3],
             "validatorCounts":counts,"validatorVersion":ua.get("validatorVersion"),
             "sourceAssociationVerified":False,"semanticAcceptance":False,"humanAccessibilityReviewPassed":False,
             "publicationAuthorized":False,"note":"Local report consistency and artifact digests checked; validator was not rerun and imported source is not yet linked to local draft.",
             "evidenceFiles":{name:sha(data) for name,data in records.items()}}
    if verify_only:
        receipt["status"]="TECHNICAL_EVIDENCE_VERIFIED"
        return receipt
    root=project/"verification"
    target=root/x[1]
    require(not target.exists() and not target.is_symlink(),"candidate evidence already exists")
    stage=Path(tempfile.mkdtemp(prefix=".evidence-",dir=root))
    try:
        for name,data in {**records,"main.pdf":payload,"receipt.json":(json.dumps(receipt,indent=2)+"\n").encode()}.items():
            dest=stage/name
            dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with dest.open("xb") as f:
                f.write(data);f.flush();os.fsync(f.fileno())
        target.mkdir(mode=0o700,exist_ok=False)
        try:
            os.replace(stage,target)
        except BaseException:
            target.rmdir()
            raise
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    p.add_argument("acceptance_directory",type=Path)
    a=p.parse_args()
    print(json.dumps(import_evidence(a.project,a.acceptance_directory),indent=2))

if __name__=="__main__":
    main()
