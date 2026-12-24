"""Check the catalog release path without a game install or network access."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import build
import publish


class CatalogTests(unittest.TestCase):
    def test_numeric_version_choice(self):
        older = {"version": "0.9.9"}
        newer = {"version": "0.9.10", "base": older}
        self.assertEqual(publish.choose_patch(older, newer), ("catalog.py", newer))
        self.assertEqual(publish.choose_patch(newer, older), ("monarch.py", newer))
        with self.assertRaises(ValueError):
            publish.choose_patch(newer, newer)

    def test_cover_and_archive_are_independently_verified(self):
        recipe = json.loads((build.HERE / "catalog.json").read_bytes())
        key = build.RECIPE["id"]
        mod = build.RECIPE["mod_key"]
        self.assertEqual(build.digest(build.HERE / "catalog-flag.webp"), recipe["cover_sha256"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / (mod + ".sga")
            archive.write_bytes(b"unchanged archive")
            recipe["base"]["sga"] = build.digest(archive)
            info = {"bundle_key": key, "details": {"id": key, "cover": "cover.png"},
                    "members": [{"role": "civilization", "mod_key": mod, "path": archive.name,
                                 "sha256": build.digest(archive)}]}
            source = root / "base.zip"
            with zipfile.ZipFile(source, "x") as z:
                z.writestr(key + "/cover.png", b"old cover")
                z.writestr(key + "/garrison.json", json.dumps(info))
                z.write(archive, key + "/" + archive.name)
            target = root / "update.zip"
            build.package(source, target, info, archive, release=recipe)
            with patch.object(publish, "PATCH", recipe), patch.object(publish, "BUILDER", "catalog.py"):
                self.assertEqual(publish.verify(target), build.digest(target))
                with patch.dict(recipe, cover_sha256="0" * 64), self.assertRaisesRegex(ValueError, "flag"):
                    publish.verify(target)
                with patch.dict(recipe["base"], sga="0" * 64), self.assertRaisesRegex(ValueError, "SGA"):
                    publish.verify(target)


if __name__ == "__main__":
    unittest.main()
