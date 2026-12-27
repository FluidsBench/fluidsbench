"""Submission intake updates must never move the immutable release."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))
import sync_submission_metadata as sync


class SyncTests(unittest.TestCase):
    def commit(self, repo, path, content):
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=Test",
                     "-c", "user.email=test@example.org", "commit", "-qm", "fixture"]):
            subprocess.run(["git", "-C", str(repo), *args], check=True)
        return sync.revision(repo)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.release = self.root / "release"
        self.intake = self.root / "intake"
        self.data = self.root / "_data"
        self.data.mkdir()
        for name in ("dataset_catalog", "leaderboard_display"):
            (self.data / f"{name}.json").write_text("{}")
        manifest = json.dumps({"data_release": {"status": "official", "id": "frozen"}})
        digest = hashlib.sha256(manifest.encode()).hexdigest()
        release = self.commit(self.release, "leaderboard/manifest.json", manifest)
        intake = self.commit(self.intake, "docs/pressure-references.json", "{}")
        self.config = self.root / "_config.yml"
        self.config.write_text(f"submission_source_ref: {intake}\nleaderboard_source_ref: {release}\n"
                               f"leaderboard_manifest_sha256: {digest}\n")
        self.status = self.data / "submission_status.json"
        self.status.write_text(json.dumps(sync.snapshot(self.intake, {}, {}, self.release)))

    def test_package_change_and_no_change_are_noops(self):
        self.assertFalse(sync.prepare(self.root, self.intake, self.release))
        self.commit(self.intake, "submissions/ahmedml/new/submission.json", "{}")
        self.assertFalse(sync.prepare(self.root, self.intake, self.release))

    def test_guidance_refresh_is_idempotent(self):
        previous = json.loads(self.status.read_text())
        head = self.commit(self.intake, "benchmark-specs/windsorml/QUICKSTART.md", "guide")
        self.assertTrue(sync.prepare(self.root, self.intake, self.release))
        self.assertEqual(json.loads(self.status.read_text()), dict(previous, source_commit=head))
        self.assertEqual(sync.pin(self.config.read_text(), "submission_source_ref"), head)
        self.assertFalse(sync.prepare(self.root, self.intake, self.release))

    def test_wrong_release_fails_before_writing(self):
        before = self.config.read_bytes()
        self.commit(self.intake, "docs/pressure-references.json", '{"updated": true}')
        self.commit(self.release, "unexpected", "release moved")
        with self.assertRaises(ValueError):
            sync.prepare(self.root, self.intake, self.release)
        self.assertEqual(self.config.read_bytes(), before)

    def test_pin_is_unambiguous(self):
        text = self.config.read_text()
        with self.assertRaises(ValueError):
            sync.pin(text + text, "submission_source_ref")
