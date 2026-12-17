"""Export and restore local draft projects without network or release actions."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
import zipfile

from publication_project import inspect, FOLDERS

SCHEMA = "aift.publication-snapshot.v1"
MAX_FILES = 10000
MAX_BYTES = 512 * 1024 * 1024
MANIFEST = "snapshot-manifest.json"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def safe_name(name):
    parts = PurePosixPath(name).parts
    if (not parts or "\\" in name or ":" in name or "\x00" in name or
        name != "/".join(parts) or any(p in ("..", ".") for p in parts) or
        (name != "publication.json" and (parts[0] not in FOLDERS or len(parts) < 2))):
        raise ValueError("unsafe project entry: " + name)
    return parts

def project_files(root):
    inspect(root)
    result = []
    for folder, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            item = Path(folder) / name
            if item.is_symlink():
                raise ValueError("symlink snapshot input refused")
            if not item.is_file() and not item.is_dir():
                raise ValueError("nonregular snapshot input refused")
        for name in files:
            item = Path(folder) / name
            relative = item.relative_to(root).as_posix()
            safe_name(relative)
            result.append((relative, item))
    if len(result) > MAX_FILES or sum(p.stat().st_size for _, p in result) > MAX_BYTES:
        raise ValueError("snapshot exceeds local limits")
    return sorted(result)

def publish_new_snapshot(tmp, target):
    """Reserve a new name exclusively, then atomically replace our reservation.

    Works without hard-link support on Android. A hard interruption before
    replacement may leave an empty reservation, never a partial valid archive.
    The destination directory must remain under trusted local control.
    """
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(target, flags, 0o600)
    except FileExistsError as exc:
        raise ValueError("snapshot destination already exists") from exc
    try:
        reserved = os.fstat(fd)
        current = os.lstat(target)
        if (current.st_dev, current.st_ino) != (reserved.st_dev, reserved.st_ino) or not stat.S_ISREG(current.st_mode):
            raise ValueError("snapshot reservation changed")
        os.replace(tmp, target)
    except BaseException:
        # Remove only our own reservation, not a competing writer's file.
        try:
            current = os.lstat(target)
            if (current.st_dev, current.st_ino) == (reserved.st_dev, reserved.st_ino):
                os.unlink(target)
        except FileNotFoundError:
            pass
        raise
    finally:
        os.close(fd)

def export_snapshot(root, target):
    root, target = Path(root), Path(target)
    if target.exists() or target.is_symlink() or root.resolve() in target.resolve().parents:
        raise ValueError("snapshot destination must be new and outside the project")
    project = inspect(root)
    entries = project_files(root)
    fd, tmp = tempfile.mkstemp(prefix=".snapshot-", dir=target.parent)
    os.close(fd)
    try:
        records = []
        total = 0
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, item in entries:
                data = item.read_bytes()
                total += len(data)
                if total > MAX_BYTES:
                    raise ValueError("snapshot exceeds byte limit")
                z.writestr(name, data)
                records.append({"path": name, "sha256": digest(data), "size": len(data)})
            z.writestr(MANIFEST, json.dumps({"schema": SCHEMA, "projectId": project["id"],
                "files": records}, sort_keys=True, indent=2))
        # Verify that no file was added, removed, or changed during the snapshot.
        if [(n, digest(p.read_bytes())) for n, p in project_files(root)] != [(r["path"], r["sha256"]) for r in records]:
            raise ValueError("project changed during export; retry from stable source")
        with open(tmp, "rb") as f:
            os.fsync(f.fileno())
        publish_new_snapshot(tmp, target)
        return {"status": "SNAPSHOT_EXPORTED", "projectId": project["id"],
                "sha256": digest(target.read_bytes()), "files": len(records)}
    finally:
        if os.path.lexists(tmp):
            os.unlink(tmp)

def restore_snapshot(archive, target):
    archive, target = Path(archive), Path(target)
    if target.exists() or target.is_symlink() or archive.is_symlink():
        raise ValueError("restore requires a new project directory and regular archive")
    stage = Path(tempfile.mkdtemp(prefix=".restore-", dir=target.parent))
    try:
        with zipfile.ZipFile(archive) as z:
            infos = z.infolist()
            names = [i.filename for i in infos]
            if len(names) != len(set(names)) or len(names) > MAX_FILES+1 or MANIFEST not in names:
                raise ValueError("invalid or duplicate snapshot entries")
            if sum(i.file_size for i in infos) > MAX_BYTES+4*1024*1024:
                raise ValueError("snapshot exceeds extraction limits")
            for i in infos:
                mode = (i.external_attr >> 16) & 0o170000
                if i.is_dir() or mode not in (0, stat.S_IFREG) or i.flag_bits & 1:
                    raise ValueError("nonregular or encrypted archive entry")
                if i.filename != MANIFEST:
                    safe_name(i.filename)
            if z.getinfo(MANIFEST).file_size > 4*1024*1024:
                raise ValueError("snapshot manifest too large")
            m = json.loads(z.read(MANIFEST))
            if m.get("schema") != SCHEMA or not isinstance(m.get("files"), list):
                raise ValueError("invalid snapshot manifest")
            records = m["files"]
            paths = [r["path"] for r in records]
            if len(paths) != len(set(paths)) or set(paths) != set(names)-{MANIFEST}:
                raise ValueError("snapshot inventory mismatch")
            for f in FOLDERS:
                (stage / f).mkdir(mode=0o700)
            total = 0
            for record in records:
                name = record["path"]
                dest = stage.joinpath(*safe_name(name))
                info = z.getinfo(name)
                if type(record["size"]) is not int or record["size"] != info.file_size:
                    raise ValueError("snapshot size mismatch")
                total += info.file_size
                if total > MAX_BYTES:
                    raise ValueError("snapshot exceeds extraction limit")
                data = z.read(info)
                if len(data) != record["size"] or digest(data) != record["sha256"]:
                    raise ValueError("snapshot digest mismatch: " + name)
                dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                with dest.open("xb") as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
            project = inspect(stage)
            if project["id"] != m.get("projectId"):
                raise ValueError("snapshot identity mismatch")
        # Reserve destination exclusively. A failed restore cannot replace a user project.
        target.mkdir(mode=0o700, exist_ok=False)
        try:
            # rename over the empty directory just reserved by this process.
            os.replace(stage, target)
        except BaseException:
            target.rmdir()
            raise
        return {"status":"SNAPSHOT_RESTORED","projectId":project["id"],"files":len(records),
                "publicationAuthorized":False}
    finally:
        if stage.exists():
            shutil.rmtree(stage)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=("export","restore"))
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    print(json.dumps((export_snapshot if a.operation=="export" else restore_snapshot)(a.source,a.destination),indent=2))

if __name__ == "__main__":
    main()
