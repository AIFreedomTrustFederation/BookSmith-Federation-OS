"""Portable local publication project operations; no external sync or release."""
import argparse
import hashlib
import re
import json
import os
from pathlib import Path
import tempfile
import uuid

SCHEMA = "aift.publication.v1"
FOLDERS = ("manuscript", "research", "sources", "citations", "figures", "diagrams", "latex", "proofs", "editions", "permissions", "provenance", "memory", "reviews", "artifacts", "verification")

def atomic_write(path, text):
    if path.is_symlink():
        raise ValueError("symlink destination refused")
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def create(root, title):
    if not title.strip():
        raise ValueError("title required")
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    for folder in FOLDERS:
        (root / folder).mkdir(mode=0o700)
    atomic_write(root / "publication.json", json.dumps({"schema": SCHEMA, "id": str(uuid.uuid4()), "title": title, "status": "draft"}, indent=2) + "\n")
    atomic_write(root / "manuscript" / "main.md", "")
    atomic_write(root / "citations" / "references.bib", "")

def inspect(root):
    manifest = root / "publication.json"
    if root.is_symlink() or manifest.is_symlink():
        raise ValueError("symlink project refused")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA or data.get("status") != "draft" or not isinstance(data.get("title"), str) or not data["title"].strip():
        raise ValueError("invalid draft manifest")
    uuid.UUID(data["id"])
    for folder in FOLDERS:
        p = root / folder
        if p.is_symlink() or not p.is_dir():
            raise ValueError("invalid project directory: " + folder)
    return data

def manuscript_digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def revision_folder(root):
    folder = root / "provenance" / "manuscript-revisions"
    if folder.is_symlink():
        raise ValueError("symlink revision folder refused")
    folder.mkdir(mode=0o700, exist_ok=True)
    return folder

def preserve_revision(root, text):
    digest = manuscript_digest(text)
    target = revision_folder(root) / (digest + ".md")
    if target.is_symlink():
        raise ValueError("symlink revision refused")
    if target.exists():
        if not target.is_file() or target.read_bytes() != text.encode("utf-8"):
            raise ValueError("revision content changed")
    else:
        atomic_write(target, text)
    return digest

def save(root, text, expected_sha256=None):
    current = read(root)
    if expected_sha256 is not None and manuscript_digest(current) != expected_sha256:
        raise ValueError("draft changed; reopen before saving")
    previous = preserve_revision(root, current)
    proposed = preserve_revision(root, text)
    # A failed save retains recoverable content, not a false current revision.
    if read(root) != current:
        raise ValueError("draft changed during save")
    atomic_write(root / "manuscript" / "main.md", text)
    return {"status":"DRAFT_SAVED","previousSha256":previous,"currentSha256":proposed}

def history(root):
    current = manuscript_digest(read(root))
    folder = revision_folder(root)
    revisions = []
    for item in sorted(folder.iterdir()):
        if item.is_symlink() or not item.is_file() or not re.fullmatch(r"[0-9a-f]{64}\.md", item.name):
            raise ValueError("invalid revision entry")
        data = item.read_bytes()
        if hashlib.sha256(data).hexdigest() != item.stem:
            raise ValueError("revision content changed")
        revisions.append({"sha256":item.stem,"bytes":len(data),"current":item.stem==current})
    return {"currentSha256":current,"revisions":revisions,
            "note":"Content snapshots, not a chronological approval history."}

def restore_revision(root, digest, expected_sha256):
    inspect(root)
    if not re.fullmatch(r"[0-9a-f]{64}",digest):
        raise ValueError("invalid revision digest")
    target=revision_folder(root)/(digest+".md")
    if target.is_symlink() or not target.is_file():
        raise ValueError("revision unavailable")
    data=target.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("revision content changed")
    return save(root,data.decode("utf-8"),expected_sha256)

def read(root):
    inspect(root)
    path = root / "manuscript" / "main.md"
    if path.is_symlink():
        raise ValueError("symlink manuscript refused")
    return path.read_text(encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("create", "inspect", "save", "read", "history", "restore-revision"))
    parser.add_argument("project", type=Path)
    parser.add_argument("--title")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--expected-sha256")
    parser.add_argument("--revision")
    args = parser.parse_args()
    if args.operation == "create":
        create(args.project, args.title or "")
    elif args.operation == "inspect":
        print(json.dumps(inspect(args.project)))
    elif args.operation == "save":
        if args.input is None:
            parser.error("--input required")
        print(json.dumps(save(args.project, args.input.read_text(encoding="utf-8"),args.expected_sha256)))
    elif args.operation == "history":
        print(json.dumps(history(args.project),indent=2))
    elif args.operation == "restore-revision":
        if not args.revision or not args.expected_sha256:
            parser.error("--revision and --expected-sha256 required")
        print(json.dumps(restore_revision(args.project,args.revision,args.expected_sha256),indent=2))
    else:
        print(read(args.project), end="")

if __name__ == "__main__":
    main()
