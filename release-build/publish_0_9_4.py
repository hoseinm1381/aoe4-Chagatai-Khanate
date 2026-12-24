"""Publish this reviewed ZIP once and select it only after GitHub confirms the asset."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess


REPO = "hoseinm1381/aoe4-Chagatai-Khanate"
KEY = "chagatai"
VERSION = "0.9.4"
DIGEST = "b5e9fb78e775d36c3671778680bdc46ff14407a8c7c5d7170fb65c3b1bcd1d6e"
TAG = f"{KEY}-v{VERSION}"
ZIP = Path("dist") / f"{KEY}-{VERSION}.zip"
RECIPE = json.loads(Path(__file__).with_name("monarch.json").read_bytes())
SELECTION = f"repos/{REPO}/contents/garrison-publish.json"


def gh(*args, body=None, missing=False):
    data = None if body is None else json.dumps(body).encode()
    result = subprocess.run(["gh", *args], input=data, capture_output=True)
    if missing and result.returncode and b"HTTP 404" in result.stderr:
        return None
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace")[:400])
    return result.stdout


def publish():
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise ValueError("Run this release on the upstream main branch")
    with ZIP.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("The package differs from the reviewed build")
    item = json.loads(gh("api", SELECTION + "?ref=main"))
    selection = json.loads(base64.b64decode(item["content"]))
    offer = selection["mods"][KEY]
    previous = RECIPE["base"]
    selected = (offer["version"], offer["sha256"])
    if selected not in {(previous["version"], previous["zip"]), (VERSION, DIGEST)}:
        raise ValueError("Another release is selected. Review the current version first.")

    endpoint = f"repos/{REPO}/releases/tags/{TAG}"
    raw = gh("api", endpoint, missing=True)
    if raw is None:
        gh("release", "create", TAG, str(ZIP), "--repo", REPO, "--target", os.environ["GITHUB_SHA"],
           "--title", "Chagatai Khanate " + VERSION, "--notes", RECIPE["changes"])
        raw = gh("api", endpoint)
    release = json.loads(raw)
    assets = [a for a in release["assets"] if a["name"] == ZIP.name]
    if (release["draft"] or release["prerelease"] or release["tag_name"] != TAG or len(assets) != 1
            or assets[0]["state"] != "uploaded" or assets[0]["size"] != ZIP.stat().st_size
            or assets[0]["digest"] != "sha256:" + DIGEST):
        raise ValueError("The release asset does not match. No selection was changed.")
    if selected != (VERSION, DIGEST):
        offer.update(version=VERSION, sha256=DIGEST)
        content = (json.dumps(selection, indent=2, ensure_ascii=False) + "\n").encode()
        # GitHub rejects the update if the selection changed during upload.
        gh("api", "--method", "PUT", SELECTION, "--input", "-", body={
            "message": f"Select {TAG} for Garrison", "branch": "main", "sha": item["sha"],
            "content": base64.b64encode(content).decode("ascii")})
    print(f"Verified and selected {TAG} ({DIGEST}).")


if __name__ == "__main__":
    publish()
