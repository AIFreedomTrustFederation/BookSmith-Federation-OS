"""Create a new draft source snapshot without modifying the verified parent."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
from publication_project import inspect
from publication_source import source_records, source_digest, sha

def edit_source(project, parent_digest, relative, replacement, expected_file):
    project=Path(project)
    manifest=inspect(project)
    for value in (parent_digest,expected_file):
        if not re.fullmatch(r"[0-9a-f]{64}",value):
            raise ValueError("full SHA-256 required")
    name=PurePosixPath(relative)
    if (name.is_absolute() or name.as_posix()!=relative or ".." in name.parts
        or "\\" in relative or ":" in relative or name.suffix not in (".tex",".bib")):
        raise ValueError("existing LaTeX or bibliography file required")
    parent=project/"latex"/parent_digest
    records=source_records(parent)
    if source_digest(records)!=parent_digest:
        raise ValueError("parent source changed")
    if dict(records).get(relative)!=expected_file:
        raise ValueError("file changed or not part of parent source")
    replacement=Path(replacement)
    if replacement.is_symlink() or not replacement.is_file() or replacement.stat().st_size>16*1024*1024:
        raise ValueError("regular replacement file required")
    data=replacement.read_bytes()
    data.decode("utf-8")
    new_hash=sha(data)
    if new_hash==expected_file:
        raise ValueError("replacement is unchanged")
    updated=[(n,new_hash if n==relative else h) for n,h in records]
    digest=source_digest(updated)
    target=project/"latex"/digest
    if target.exists() or target.is_symlink():
        raise ValueError("source revision already exists")
    stage=Path(tempfile.mkdtemp(prefix=".edit-",dir=project/"latex"))
    try:
        for n,h in records:
            original=(parent/n).read_bytes()
            if sha(original)!=h:
                raise ValueError("parent file changed during copy")
            dest=stage/n
            dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with dest.open("xb") as f:
                f.write(data if n==relative else original)
                f.flush()
                os.fsync(f.fileno())
        if source_records(stage)!=updated or source_records(parent)!=records:
            raise ValueError("revision verification failed")
        receipt={"schema":"aift.local-latex-revision.v1","status":"DRAFT_SOURCE_CREATED",
                 "projectId":manifest["id"],"parentSourceDigest":parent_digest,
                 "sourceDigest":digest,"path":relative,"previousFileSha256":expected_file,
                 "fileSha256":new_hash,"publicationAuthorized":False}
        receipt_path=project/"provenance"/("latex-revision-"+digest+".json")
        # Reserve both names before installation. One trusted writer at a time.
        with receipt_path.open("x") as f:
            try:
                target.mkdir(mode=0o700,exist_ok=False)
                try:
                    os.replace(stage,target)
                except BaseException:
                    target.rmdir()
                    raise
                f.write(json.dumps(receipt,indent=2)+"\n")
                f.flush()
                os.fsync(f.fileno())
            except BaseException:
                receipt_path.unlink()
                raise
        return receipt
    finally:
        if stage.exists():
            shutil.rmtree(stage)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    p.add_argument("--parent",required=True)
    p.add_argument("--file",required=True)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--expected-sha256",required=True)
    a=p.parse_args()
    print(json.dumps(edit_source(a.project,a.parent,a.file,a.input,a.expected_sha256),indent=2))

if __name__=="__main__":
    main()
