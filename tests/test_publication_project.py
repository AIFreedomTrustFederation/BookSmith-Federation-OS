import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("publication_project", Path(__file__).resolve().parents[1] / "scripts/publication_project.py")
project = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project)

class PublicationProjectTests(unittest.TestCase):
    def test_create_save_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "book"
            project.create(root, "Example")
            project.save(root, "Unicode: ā — manuscript")
            self.assertEqual(project.read(root), "Unicode: ā — manuscript")
            self.assertEqual(project.inspect(root)["status"], "draft")
            with self.assertRaises(FileExistsError):
                project.create(root, "Overwrite")
            self.assertEqual(project.read(root), "Unicode: ā — manuscript")

    def test_refuse_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "book"
            project.create(root, "Example")
            target = Path(directory) / "outside"
            target.write_text("unchanged")
            manuscript = root / "manuscript/main.md"
            manuscript.unlink()
            manuscript.symlink_to(target)
            with self.assertRaises(ValueError):
                project.save(root, "bad")
            with self.assertRaises(ValueError):
                project.read(root)
            self.assertEqual(target.read_text(), "unchanged")

    def test_invalid_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "book"
            project.create(root, "Example")
            (root / "publication.json").write_text("{}")
            with self.assertRaises(ValueError):
                project.inspect(root)

    def test_history_and_optimistic_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/"book"
            project.create(root,"Example")
            a=project.save(root,"First revision")
            b=project.save(root,"Second revision",a["currentSha256"])
            with self.assertRaisesRegex(ValueError,"draft changed"):
                project.save(root,"Stale edit",a["currentSha256"])
            self.assertEqual(project.read(root),"Second revision")
            project.restore_revision(root,a["currentSha256"],b["currentSha256"])
            self.assertEqual(project.read(root),"First revision")
            history=project.history(root)
            self.assertEqual(len(history["revisions"]),3)
            self.assertEqual(history["currentSha256"],a["currentSha256"])
            self.assertTrue(any(r["sha256"]==b["currentSha256"] for r in history["revisions"]))

    def test_corrupt_revision_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/"book"
            project.create(root,"Example")
            a=project.save(root,"First")
            b=project.save(root,"Second")
            (root/"provenance/manuscript-revisions"/(a["currentSha256"]+".md")).write_text("changed")
            with self.assertRaisesRegex(ValueError,"revision content changed"):
                project.restore_revision(root,a["currentSha256"],b["currentSha256"])
            self.assertEqual(project.read(root),"Second")
            with self.assertRaises(ValueError):
                project.history(root)
