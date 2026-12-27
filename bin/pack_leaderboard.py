#!/usr/bin/env python3
"""Build an optional lossless download of the four pinned leaderboard files."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "leaderboard/manifest.json"


def pack(files):
    # The feed and version history repeat most lines at different indent levels.
    # Keep the original spelling, order, whitespace and final newline for SHA-256.
    lines = {}
    entries = {}
    for name, data in files.items():
        indices, indents = [], []
        for line in data.decode("utf-8").split("\n"):
            body = line.lstrip(" ")
            indices.append(lines.setdefault(body, len(lines)))
            indents.append(len(line) - len(body))
        entries[name] = {"indices": indices, "indents": indents}
    document = json.dumps({"lines": list(lines), "files": entries}, separators=(",", ":"), ensure_ascii=False)
    return gzip.compress(document.encode(), compresslevel=6, mtime=0)


def release_files(read, manifest_sha256):
    files = {}

    def add(name, digest):
        data = read(name)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected checksum for {name}")
        files[name] = data

    add(MANIFEST, manifest_sha256)
    manifest = json.loads(files[MANIFEST])
    release = manifest["data_release"]
    history, claims = release["revision_history"], release["claims"]
    add(manifest["all_file"], release["feed_sha256"])
    add(history["file"], history["sha256"])
    add(claims["index_file"], claims["index_sha256"])
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-root", type=Path, help="Read the pinned checkout instead of GitHub")
    args = parser.parse_args()
    status = json.loads((ROOT / "_data/submission_status.json").read_text())
    if status["release"]["status"] != "official":
        return
    commit = status["release_commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Expected a pinned release commit")

    def read(name):
        if args.release_root:
            return (args.release_root / name).read_bytes()
        url = f"https://raw.githubusercontent.com/FluidsBench/fluidsbench-submission/{commit}/{name}"
        with urlopen(url, timeout=30) as response:
            return response.read()

    try:
        files = release_files(read, status["manifest_sha256"])
    except (URLError, TimeoutError) as error:
        print(f"Could not download optional leaderboard cache, using original URLs: {error}")
        return
    data = pack(files)
    digest = hashlib.sha256(data)
    path = f"assets/data/leaderboard/{digest.hexdigest()}.gz"
    (ROOT / path).parent.mkdir(exist_ok=True, parents=True)
    (ROOT / path).write_bytes(data)
    metadata = {
        "manifest_sha256": status["manifest_sha256"],
        "path": "/" + path,
        "integrity": "sha256-" + base64.b64encode(digest.digest()).decode(),
    }
    (ROOT / "_data/leaderboard_bundle.json").write_text(json.dumps(metadata) + "\n")
    print(f"Packed {len(files)} verified leaderboard files into {len(data):,} bytes.")


if __name__ == "__main__":
    main()
