"""Fast checks without a game install. The full build also reads back the SGA."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("candidate", Path(__file__).with_name("build.py"))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class TestRelease(unittest.TestCase):
    def test_texture_inputs(self):
        names = set()
        for name, sha256 in build.RECIPE["members"].items():
            if not name.startswith("ui/"):
                continue
            path = build.HERE / "textures" / name
            self.assertEqual(build.digest(path), sha256)
            with path.open("rb") as stream:
                header = stream.read(384)
            self.assertIn(name[:-6].replace("/", "\\").encode() + b"\0", header)
            names.add(path.stem)
        self.assertNotIn("flag_tile", names)
        self.assertTrue({"flag_list", "flag_list_small", "flag_secondary", "flag_secondary_small",
                         "flag_pattern", "flag_fade", "flag_mastery", "flag_background",
                         "flag_loading"} <= names)

    def test_unrelated_zip_cannot_produce_a_bundle(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "base.zip"
            out = Path(folder) / "candidate.sga"
            bad.write_bytes(b"wrong revision")
            with self.assertRaisesRegex(ValueError, "Wrong release ZIP"):
                build.extract_bundle(bad, build.RECIPE["base"], out)
            self.assertFalse(out.exists())

    def test_changed_script_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "SCAR revision mismatch"):
            build.edit_simulation(b"-- unknown upstream source")


if __name__ == "__main__":
    unittest.main()
