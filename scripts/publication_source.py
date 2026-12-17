"""Bind a trusted local canonical LaTeX export to an imported proof."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from publication_project import inspect
from publication_snapshot import MAX_BYTES, MAX_FILES

def sha(data):
    return hashlib.sha256(data).hexdigest()

def source_records(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("regular source directory required")
    records=[]
    total=0
    for folder,dirs,files in os.walk(root,followlinks=False):
        for name in dirs+files:
            item=Path(folder)/name
            if item.is_symlink() or (not item.is_dir() and not item.is_file()):
                raise ValueError("nonregular source input")
        for name in files:
            if re.fullmatch(r"booksmith-.*\.(?:json|md)",name):
                continue
            item=Path(folder)/name
            rel=item.relative_to(root).as_posix()
            if "\\" in rel or ":" in rel:
                raise ValueError("nonportable source path")
            total+=item.stat().st_size
            if len(records)>=MAX_FILES or total>MAX_BYTES:
                raise ValueError("source exceeds local limits")
            records.append((rel,sha(item.read_bytes())))
    # Match JavaScript's UTF-16 lexical sort and compact JSON sourceDigest.
    return sorted(records,key=lambda r:r[0].encode("utf-16-be"))

def source_digest(records):
    return sha(json.dumps(records,ensure_ascii=False,separators=(",",":")).encode())

def bind_source(project, source, pdf_sha):
    project,source=Path(project),Path(source)
    manifest=inspect(project)
    if not re.fullmatch(r"[0-9a-f]{64}",pdf_sha):
        raise ValueError("invalid PDF digest")
    proof=project/"verification"/pdf_sha
    receipt_path=proof/"receipt.json"
    pdf=proof/"main.pdf"
    if proof.is_symlink() or receipt_path.is_symlink() or pdf.is_symlink():
        raise ValueError("symlink evidence refused")
    receipt=json.loads(receipt_path.read_text())
    if (receipt.get("schema")!="aift.local-publication-evidence.v1" or receipt.get("projectId")!=manifest["id"] or
        receipt.get("pdfSha256")!=pdf_sha or sha(pdf.read_bytes())!=pdf_sha):
        raise ValueError("proof receipt mismatch")
    records=source_records(source)
    digest=source_digest(records)
    if digest!=receipt.get("externalSourceDigest") or not any(n=="main.tex" for n,_ in records):
        raise ValueError("canonical source does not match imported proof")
    parent=project/"latex"
    target=parent/digest
    if target.exists() or target.is_symlink():
        raise ValueError("source snapshot already exists")
    stage=Path(tempfile.mkdtemp(prefix=".source-",dir=parent))
    try:
        for rel,expected in records:
            data=(source/rel).read_bytes()
            if sha(data)!=expected:
                raise ValueError("source changed during import")
            dest=stage/rel
            dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with dest.open("xb") as f:
                f.write(data);f.flush();os.fsync(f.fileno())
        if source_records(stage)!=records or source_records(source)!=records:
            raise ValueError("source snapshot verification failed")
        target.mkdir(mode=0o700,exist_ok=False)
        try:
            os.replace(stage,target)
        except BaseException:
            target.rmdir()
            raise
        link={"schema":"aift.local-publication-source-binding.v1","status":"EXACT_SOURCE_ASSOCIATED",
              "projectId":manifest["id"],"sourceDigest":digest,"pdfSha256":pdf_sha,
              "receiptSha256":sha(receipt_path.read_bytes()),"sourcePath":"latex/"+digest,
              "sourceFiles":len(records),"publicationAuthorized":False,
              "note":"Exact imported LaTeX source association, not approval of the manuscript or its claims."}
        # Record association separately, preserving the immutable evidence receipt.
        link_file=project/"provenance"/("proof-source-"+pdf_sha+".json")
        with link_file.open("x") as f:
            json.dump(link,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
        return link
    finally:
        if stage.exists():
            shutil.rmtree(stage)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    p.add_argument("source",type=Path)
    p.add_argument("pdf_sha256")
    a=p.parse_args()
    print(json.dumps(bind_source(a.project,a.source,a.pdf_sha256),indent=2))

if __name__=="__main__":
    main()
