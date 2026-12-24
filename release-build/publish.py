"""Build the latest pinned patch and select its verified GitHub release."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
RECIPE = json.loads((HERE / "release.json").read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def choose_patch(monarch, catalog):
    """Keep both builders usable as the selected release advances."""
    def version(recipe):
        return tuple(map(int, recipe["version"].split(".")))

    require(version(monarch) != version(catalog), "Each release needs a distinct version")
    if version(catalog) > version(monarch):
        require(version(catalog) > version(catalog["base"]), "Catalog version must advance")
        return "catalog.py", catalog
    return "monarch.py", monarch


BUILDER, PATCH = choose_patch(
    json.loads((HERE / "monarch.json").read_bytes()),
    json.loads((HERE / "catalog.json").read_bytes()),
)


def gh(*args, body=None, missing=False):
    result = subprocess.run(["gh", *args], input=None if body is None else json.dumps(body).encode(),
                            capture_output=True)
    if missing and result.returncode and b"HTTP 404" in result.stderr:
        return None
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace"))
    return result.stdout


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(path):
    key = RECIPE["id"]
    with zipfile.ZipFile(path) as archive:
        require(archive.testzip() is None, "Invalid ZIP")
        manifest = json.loads(archive.read(key + "/garrison.json"))
        member, = manifest["members"]
        require(manifest["bundle_key"] == key and manifest["details"]["version"] == PATCH["version"]
                and member["role"] == "civilization" and member["mod_key"] == RECIPE["mod_key"],
                "Unexpected Garrison manifest")
        with archive.open(key + "/" + member["path"]) as stream:
            require(digest(stream) == member["sha256"], "SGA hash mismatch")
        if BUILDER == "catalog.py":
            cover = key + "/cover.webp"
            require(member["sha256"] == PATCH["base"]["sga"], "Catalog update changed the SGA")
            require(manifest["details"]["cover"] == "cover.webp"
                    and archive.namelist().count(cover) == 1
                    and key + "/cover.png" not in archive.namelist()
                    and hashlib.sha256(archive.read(cover)).hexdigest() == PATCH["cover_sha256"],
                    "Catalog flag mismatch")
    with path.open("rb") as stream:
        return digest(stream)


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    require(os.environ["GITHUB_REF"] == "refs/heads/main", "Run on main")
    key = RECIPE["id"]
    version = PATCH["version"]
    base = PATCH["base"]
    tag = key + "-v" + version
    base_tag = key + "-v" + base["version"]
    selection_path = f"repos/{repo}/contents/garrison-publish.json"
    item = json.loads(gh("api", selection_path + "?ref=main"))
    selection = json.loads(base64.b64decode(item["content"]))
    offer = selection["mods"][key]
    require((offer["version"], offer["sha256"]) == (base["version"], base["zip"])
            or offer["version"] == version, "Catalog has moved; review the release")
    gh("release", "download", base_tag, "--repo", repo, "--pattern", base["name"])
    with Path(base["name"]).open("rb") as stream:
        require(digest(stream) == base["zip"], "Wrong base ZIP")
    subprocess.run([sys.executable, str(HERE / BUILDER), base["name"], "--out", "dist"], check=True)
    path = Path("dist") / f"{key}-{version}.zip"
    sha = verify(path)
    endpoint = f"repos/{repo}/releases/tags/{tag}"
    raw = gh("api", endpoint, missing=True)
    if raw is None:
        gh("release", "create", tag, str(path), "--repo", repo, "--target", os.environ["GITHUB_SHA"],
           "--title", key + " " + version, "--notes", PATCH["changes"])
        raw = gh("api", endpoint)
    release = json.loads(raw)
    assets = [a for a in release["assets"] if a["name"] == path.name]
    require(not release["draft"] and not release["prerelease"] and len(assets) == 1
            and assets[0]["state"] == "uploaded" and assets[0]["size"] == path.stat().st_size
            and assets[0]["digest"] == "sha256:" + sha, "Release asset mismatch")
    if (offer["version"], offer["sha256"]) != (version, sha):
        require(offer["version"] == base["version"], "Selected release differs")
        offer.update(version=version, sha256=sha)
        content = (json.dumps(selection, indent=2, ensure_ascii=False) + "\n").encode()
        gh("api", "--method", "PUT", selection_path, "--input", "-", body={
            "message": f"Select {tag} for Garrison", "branch": "main", "sha": item["sha"],
            "content": base64.b64encode(content).decode("ascii")})
    print(f"Verified and selected {tag} ({sha})")


if __name__ == "__main__":
    main()
