#!/usr/bin/env python3
"""Reject builds that rewrite or omit checksum-bound native profile assets."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Built native profile checksum differs: {path}")
    return data


def check_ground_wing(build):
    root = build / "assets/data/profile-ground-truth"
    status = json.loads((ROOT / "_data/submission_status.json").read_bytes())
    entry = status["datasets"]["ground-wing"]
    if not entry["open"]:
        return
    truth = entry["reference"]["truth"]
    native = truth["native_profile_truth"]
    checked(root / native["master_index_file"], native["master_index_sha256"])
    seen = {}
    for case_set in truth["case_sets"]:
        path = root / case_set["index_file"]
        index = json.loads(checked(path, case_set["index_sha256"]))
        for chunk in index["chunks"]:
            path_to_case = (path.parent / chunk["file"]).resolve()
            digest = chunk["sha256"]
            if path_to_case in seen and seen[path_to_case] != digest:
                raise ValueError("Ground-Wing case has inconsistent hashes across splits")
            if path_to_case not in seen:
                checked(path_to_case, digest)
                seen[path_to_case] = digest
    if len(seen) != native["case_count"]:
        raise ValueError("Incomplete Ground-Wing profile coverage")
    print(f"Built Ground-Wing: verified native profiles for {len(seen)} cases.")


def check(build):
    check_ground_wing(build)
    for dataset in ("airfrans", "drivaernetplusplus"):
        binding = json.loads((ROOT / f"_data/{dataset}_native_profiles.json").read_text())
        path = build / binding["manifest_path"]
        manifest = json.loads(checked(path, binding["manifest_sha256"]))
        for chunk in manifest["chunks"]:
            checked(path.parent / chunk["file"], chunk["sha256"])
        print(f"Built {dataset}: manifest and {len(manifest['chunks'])} native profile artifacts verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    check(parser.parse_args().build)
