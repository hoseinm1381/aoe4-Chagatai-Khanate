"""Build a Monarch correction on top of the selected public release."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import build
from build import HERE, digest, require, run

PATCH = json.loads((HERE / "monarch.json").read_bytes())
DECLARATION = "garrison/civilizations.json"


def patch_script(data):
    marker = b"-- Handle Dominion for this owner-qualified civilization."
    require(hashlib.sha256(data).hexdigest() == PATCH["dispatcher"]["sha256"]
            and data.count(marker) == 1, "Wrong dispatcher revision")
    source = data.split(marker)[0] + (HERE / "dominion.scar").read_bytes()
    expected = PATCH["members"][PATCH["dispatcher"]["member"]]
    require(hashlib.sha256(source).hexdigest() == expected, "Wrong patched script")
    return source


def patch_declaration(data):
    doc = json.loads(data)
    original = PATCH["dispatcher"]
    previous = original["sha256"].encode()
    require(doc["schema"] == "garrison.civilizations/v1" and doc["owner"] == build.RECIPE["owner"]
            and doc["scripts"] == [original] and data.count(previous) == 1, "Wrong script binding")
    return data.replace(previous, PATCH["members"][original["member"]].encode())


def assemble(tool, base, work):
    current = work / "original.sga"
    manifest = build.extract_bundle(base, PATCH["base"], current)
    before = build.members(tool, current)
    entries = {PATCH["dispatcher"]["member"]: patch_script, DECLARATION: patch_declaration}
    batch = work / "changes.txt"
    with batch.open("x", encoding="utf-8") as changes:
        for name, patch in entries.items():
            source = work / Path(name).name
            run(tool, "extract-member", current, name, source)
            source.write_bytes(patch(source.read_bytes()))
            require(digest(source) == PATCH["members"][name], "Unexpected replacement")
            changes.write(f"{name}={source}\n")
    result = work / "result.sga"
    run(tool, "set-members", current, batch, result)
    after = build.members(tool, result)
    require(before.keys() == after.keys()
            and {n for n in before if before[n] != after[n]} == entries.keys(), "Unexpected SGA changes")
    for name in entries:
        target = work / ("verified-" + Path(name).name)
        run(tool, "extract-member", result, name, target)
        require(digest(target) == PATCH["members"][name], "SGA readback failed")
    manifest["members"][0]["sha256"] = digest(result)
    return manifest, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("--archiver", default="sga-archiver")
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    name = f"{build.RECIPE['id']}-{PATCH['version']}.zip"
    target = args.out / name
    require(not target.exists(), f"Already exists: {target}")
    with tempfile.TemporaryDirectory(dir=args.out) as temp:
        work = Path(temp).resolve()
        manifest, result = assemble(args.archiver, args.base, work)
        build.package(args.base, work / name, manifest, result, release=PATCH)
        (work / name).rename(target)
    print(f"{digest(target)}  {target}")


if __name__ == "__main__":
    main()
