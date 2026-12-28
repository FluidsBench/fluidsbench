"""Prepare a reviewable intake update, leaving the public results release fixed."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from prepare_submission_status import ROOT, revision, snapshot


def pin(config, name, length=40):
    matches = re.findall(rf"^{name}: ([0-9a-f]{{{length}}})$", config, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError(f"Missing or ambiguous {name}")
    return matches[0]


def relevant(path):
    if path in {"docs/MAINTAINERS.md", "docs/LAUNCH_REVIEW.md"}:
        return False
    return (path.startswith(("benchmark-specs/", "schemas/"))
            or path in {"SUBMITTING.md", "docs/pressure-references.json"}
            or path.startswith("docs/") and path.endswith(".md"))


def prepare(site, intake, release):
    config = (site / "_config.yml").read_text()
    old = pin(config, "submission_source_ref")
    current = revision(intake)
    if old == current:
        return False
    changed = subprocess.check_output([
        "git", "-C", str(intake), "diff", "--no-renames", "--name-only", "-z", old, current, "--"
    ]).decode().split("\0")
    if not any(map(relevant, changed)):
        return False

    data = site / "_data"
    def read(name):
        return json.loads((data / (name + ".json")).read_text())

    status = snapshot(intake, read("dataset_catalog"), read("leaderboard_display"), release)
    prior = read("submission_status")
    if (prior["source_commit"] != old
            or status["release_commit"] != pin(config, "leaderboard_source_ref")
            or status["manifest_sha256"] != pin(config, "leaderboard_manifest_sha256", 64)
            or any(status[key] != prior[key] for key in ("release", "manifest_sha256", "release_commit"))):
        raise ValueError("Release or source mismatch. Inspect the pins before updating the site.")
    pressure = intake.resolve() / "docs/pressure-references.json"
    if pressure.resolve() != pressure.absolute() or not pressure.is_file():
        raise ValueError("Expected the regular pressure snapshot")
    payload = pressure.read_bytes()
    json.loads(payload)
    (data / "pressure_references.json").write_bytes(payload)
    (data / "submission_status.json").write_text(json.dumps(status, indent=2) + "\n")
    (site / "_config.yml").write_text(config.replace(
        f"submission_source_ref: {old}", f"submission_source_ref: {current}"))
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("intake", type=Path)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    print("Updated intake metadata." if prepare(ROOT, args.intake, args.release)
          else "No changes to public intake materials.")
