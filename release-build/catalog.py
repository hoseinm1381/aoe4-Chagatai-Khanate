"""Refresh only the Garrison catalog cover, keeping the released SGA intact."""
import argparse
import json
from pathlib import Path
import tempfile

import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    release = json.loads((build.HERE / "catalog.json").read_bytes())
    name = f"{build.RECIPE['id']}-{release['version']}.zip"
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / name
    build.require(not target.exists(), f"Already exists: {target}")
    with tempfile.TemporaryDirectory(dir=args.out) as temp:
        work = Path(temp)
        archive = work / "original.sga"
        manifest = build.extract_bundle(args.base, release["base"], archive)
        build.package(args.base, work / name, manifest, archive, release=release)
        (work / name).rename(target)
    print(f"{build.digest(target)}  {target}")


if __name__ == "__main__":
    main()
