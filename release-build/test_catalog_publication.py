"""Rehearse release retries and refusal paths without GitHub or mod contents."""
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import publish_0_9_4 as release


class Publication(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        package = Path(temp.name) / "example.zip"
        package.write_bytes(b"fixture")
        digest = hashlib.sha256(package.read_bytes()).hexdigest()
        self.start = release.RECIPE["base"]
        self.offer = dict(version=self.start["version"], sha256=self.start["zip"], tags=["variant"])
        self.asset = dict(name=package.name, size=7, state="uploaded", digest="sha256:" + digest)
        self.created = self.writes = 0
        self.available = False
        for context in (patch.object(release, "gh", self.gh),
                        patch.object(release, "ZIP", package),
                        patch.object(release, "DIGEST", digest),
                        patch.dict(release.os.environ, GITHUB_REPOSITORY=release.REPO,
                                   GITHUB_REF="refs/heads/main", GITHUB_SHA="a" * 40)):
            context.start()
            self.addCleanup(context.stop)

    def gh(self, *args, body=None, missing=False):
        if args[0] == "release":
            self.assertFalse(self.available)
            self.created += 1
            self.available = True
        elif args[1] == "--method":
            self.assertEqual(body["sha"], "reviewed")
            self.assertEqual(body["branch"], "main")
            self.offer = json.loads(base64.b64decode(body["content"]))["mods"][release.KEY]
            self.writes += 1
        elif args[1] == release.SELECTION + "?ref=main":
            data = json.dumps({"mods": {release.KEY: self.offer}}).encode()
            return json.dumps(dict(sha="reviewed", content=base64.b64encode(data).decode()))
        elif self.available:
            return json.dumps(dict(tag_name=release.TAG, draft=False, prerelease=False, assets=[self.asset]))
        else:
            self.assertTrue(missing)

    def test_retry_reuses_verified_asset_and_preserves_tags(self):
        release.publish()
        release.publish()
        self.assertEqual((self.created, self.writes), (1, 1))
        self.assertEqual(self.offer, dict(version=release.VERSION, sha256=release.DIGEST, tags=["variant"]))

    def test_never_overwrite_another_asset_or_selection(self):
        self.available = True
        self.asset["digest"] = "sha256:" + "0" * 64
        with self.assertRaises(ValueError):
            release.publish()
        self.available = False
        self.offer["version"] = "99.0.0"
        with self.assertRaises(ValueError):
            release.publish()
        self.assertEqual((self.created, self.writes), (0, 0))

    def test_fork_and_unreviewed_bytes(self):
        with patch.dict(release.os.environ, GITHUB_REPOSITORY="other/repo"), self.assertRaises(ValueError):
            release.publish()
        release.ZIP.write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            release.publish()
        self.assertEqual((self.created, self.writes), (0, 0))


if __name__ == "__main__":
    unittest.main()
