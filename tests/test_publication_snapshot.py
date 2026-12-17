import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import publication_project as project
import publication_snapshot as snapshot

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "project"
        project.create(self.root, "Test fixture")
        project.save(self.root, "Unicode ā and mathematics")
        (self.root / "research" / "notes.txt").write_text("Private research")
        self.zip = self.base / "snapshot.zip"

    def test_roundtrip_and_no_overwrite(self):
        result = snapshot.export_snapshot(self.root, self.zip)
        target = self.base / "restored"
        restored = snapshot.restore_snapshot(self.zip, target)
        self.assertEqual(result["projectId"], restored["projectId"])
        self.assertEqual(project.read(target), project.read(self.root))
        self.assertEqual((target/"research/notes.txt").read_text(), "Private research")
        self.assertFalse(restored["publicationAuthorized"])
        with self.assertRaises(ValueError):
            snapshot.restore_snapshot(self.zip,target)
        with self.assertRaises(ValueError):
            snapshot.export_snapshot(self.root,self.zip)

    def test_tampering_fails_without_project(self):
        snapshot.export_snapshot(self.root,self.zip)
        bad = self.base/"bad.zip"
        with zipfile.ZipFile(self.zip) as src, zipfile.ZipFile(bad,"w") as dst:
            for name in src.namelist():
                dst.writestr(name,b"tampered" if name=="manuscript/main.md" else src.read(name))
        target=self.base/"restored"
        with self.assertRaises(ValueError):
            snapshot.restore_snapshot(bad,target)
        self.assertFalse(target.exists())

    def test_unsafe_paths(self):
        for name in ("../outside","/absolute","research/../escape","research\\escape","unknown/file"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                snapshot.safe_name(name)
        with zipfile.ZipFile(self.zip,"w") as z:
            z.writestr("../outside","bad")
            z.writestr(snapshot.MANIFEST,json.dumps({"schema":snapshot.SCHEMA,"files":[]}))
        with self.assertRaises(ValueError):
            snapshot.restore_snapshot(self.zip,self.base/"restored")
        self.assertFalse((self.base/"outside").exists())

    def test_symlink_refused(self):
        (self.root/"research/link").symlink_to(self.base)
        with self.assertRaises(ValueError):
            snapshot.export_snapshot(self.root,self.zip)
        self.assertFalse(self.zip.exists())

    def test_failed_atomic_replacement_cleans_reservation(self):
        with patch.object(snapshot.os,"replace",side_effect=OSError("simulated interruption")):
            with self.assertRaisesRegex(OSError,"simulated interruption"):
                snapshot.export_snapshot(self.root,self.zip)
        self.assertFalse(self.zip.exists())
        self.assertEqual(list(self.base.glob(".snapshot-*")),[])
        self.assertEqual(snapshot.export_snapshot(self.root,self.zip)["status"],"SNAPSHOT_EXPORTED")

    def test_competing_destination_is_preserved(self):
        tmp=self.base/"staged.zip"
        tmp.write_bytes(b"new snapshot")
        self.zip.write_bytes(b"existing snapshot")
        with self.assertRaises(ValueError):
            snapshot.publish_new_snapshot(tmp,self.zip)
        self.assertEqual(self.zip.read_bytes(),b"existing snapshot")
        self.assertEqual(tmp.read_bytes(),b"new snapshot")
