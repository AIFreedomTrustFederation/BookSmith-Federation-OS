"""Portable local publication project operations; no external sync or release."""
import argparse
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

def save(root, text):
    inspect(root)
    atomic_write(root / "manuscript" / "main.md", text)

def read(root):
    inspect(root)
    path = root / "manuscript" / "main.md"
    if path.is_symlink():
        raise ValueError("symlink manuscript refused")
    return path.read_text(encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("create", "inspect", "save", "read"))
    parser.add_argument("project", type=Path)
    parser.add_argument("--title")
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    if args.operation == "create":
        create(args.project, args.title or "")
    elif args.operation == "inspect":
        print(json.dumps(inspect(args.project)))
    elif args.operation == "save":
        if args.input is None:
            parser.error("--input required")
        save(args.project, args.input.read_text(encoding="utf-8"))
    else:
        print(read(args.project), end="")

if __name__ == "__main__":
    main()
