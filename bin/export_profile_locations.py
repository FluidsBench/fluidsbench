#!/usr/bin/env python3
"""Export small, display-only location definitions from the audited submission repo."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_REF = "9bb9b1b8a8229bbd333df24a8be7b94219a8b98f"
# Ground-Wing is defined only in a later submission commit.
GROUND_WING_SOURCE_REF = "cfb7f4e294bbaef030620fe4763786e1326c77bd"
GROUND_WING_TRUTH = ROOT / "assets/data/profile-ground-truth/datasets/ground-wing/native-v1/cases"


def build(source, intake=None):
    def read(relative):
        raw = (source / relative).read_bytes()
        return json.loads(raw), {"file": relative, "sha256": hashlib.sha256(raw).hexdigest()}

    def envelope(dataset, source_ref=SOURCE_REF):
        return {"schema": "fluidsbench-profile-location-guide-v1", "dataset_id": dataset,
                "source_repository": "FluidsBench/fluidsbench-submission", "source_ref": source_ref}

    ahmed = envelope("ahmedml")
    ahmed["definition"], ahmed["source"] = read("benchmark-specs/ahmedml/profile-definition-v1.json")
    cases = {}
    base = source / "benchmark-specs/ahmedml/scoring-support/ahmedml-native-all-splits-support-v1-candidate"
    for path in sorted(base.rglob("case-support.json")):
        record, binding = read(path.relative_to(source).as_posix())
        case = {"case_support_sha256": binding["sha256"],
                "geometry_parameters_mm_or_degrees": record["geometry_parameters_mm_or_degrees"],
                "surface_bounds_m": record["audits"]["surface_bounds_m"]}
        case_id = record["case_id"]
        if case_id in cases and cases[case_id] != case:
            raise ValueError(f"Conflicting geometry for {case_id}")
        cases[case_id] = case
    # The geometry must belong to the exact support already used by the plotted truth.
    truth_cases = {}
    for path in (ROOT / "assets/data/profile-ground-truth/datasets/ahmedml/native-all316-v1").rglob("chunk-*.json"):
        for case in json.loads(path.read_text())["cases"]:
            truth_cases[case["case_id"]] = case["lineage"]["case_support_sha256"]
    if len(truth_cases) != 316 or set(cases) != set(truth_cases):
        raise ValueError("AhmedML location coverage differs from the 316-case native truth")
    for case_id, digest in truth_cases.items():
        if cases[case_id]["case_support_sha256"] != digest:
            raise ValueError(f"Geometry/truth binding mismatch for {case_id}")
    ahmed["cases"] = cases

    windsor = envelope("windsorml")
    windsor["definition"], windsor["source"] = read("benchmark-specs/windsorml/profile-definition-v2.json")
    hilift = envelope("hiliftaeroml")
    manifest, hilift["source"] = read("leaderboard/manifest.json")
    hilift["panels"] = next(d["diagnostic_panels"] for d in manifest["datasets"] if d["slug"] == "hiliftaeroml")
    return {"ahmedml-v1.json": ahmed, "windsorml-v2.json": windsor, "hiliftaeroml-v1.json": hilift,
            "ground-wing-v1.json": ground_wing(intake or source, envelope)}


def ground_wing(source, envelope):
    def read(relative):
        raw = (source / relative).read_bytes()
        return json.loads(raw), {"file": relative, "sha256": hashlib.sha256(raw).hexdigest()}

    """Per-case landmarks, taken from the plotted native truth so that both always agree."""
    guide = envelope("ground-wing", GROUND_WING_SOURCE_REF)
    guide["definition"], guide["source"] = read("benchmark-specs/ground-wing/profile-definition-v1.json")
    index = json.loads((source / "benchmark-specs/ground-wing/proposal/case-support-index.json").read_text())
    cases = {}
    for path in sorted(GROUND_WING_TRUTH.glob("*.json")):
        (case,) = json.loads(path.read_text())["cases"]
        digest = index["cases"][case["case_id"]]["files"]["profile-support.json"]["sha256"]
        if case["profile_support_sha256"] != digest:
            raise ValueError(f"Ground-Wing location/truth binding mismatch for {case['case_id']}")
        cases[case["case_id"]] = {
            "profile_support_sha256": digest,
            "ride_height_m": case["ride_height_m"],
            "wake_height_m": case["wake_height_m"],
            "endplate_te_x_m": case["endplate_te_x_m"],
            "station_fields": ["y_m", "le_x_m", "le_z_m", "sp_x_m", "sp_z_m", "te_x_m", "te_z_m", "chord_m", "local_aoa_deg"],
            "stations": [
                [s["y_m"], s["le_m"][0], s["le_m"][2], s["sp_m"][0], s["sp_m"][2], s["te_m"][0], s["te_m"][2],
                 s["chord_m"], s["local_aoa_deg"]]
                for s in case["stations"]
            ],
        }
    if set(cases) != set(index["cases"]):
        raise ValueError("Ground-Wing location coverage differs from the 211-case native truth")
    guide["cases"] = cases
    return guide


def encode(name, document):
    if name.startswith("ground-wing"):
        # 211 cases of landmark arrays: one line per case keeps the file small and readable.
        head = {k: v for k, v in document.items() if k != "cases"}
        body = ",\n".join(f"    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
                           for k, v in document["cases"].items())
        return json.dumps(head, indent=2, ensure_ascii=False)[:-2] + ',\n  "cases": {\n' + body + "\n  }\n}\n"
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission-root", type=Path, required=True)
    parser.add_argument("--intake-root", type=Path, help="Ground-Wing spec when the result release predates activation")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, document in build(args.submission_root, args.intake_root).items():
        path = ROOT / "assets/data/profile-locations" / name
        content = encode(name, document)
        if args.check:
            if path.read_text() != content:
                raise SystemExit(f"Location definitions differ: {path}")
        else:
            path.write_text(content)
        print(f"{'Checked' if args.check else 'Exported'} {name}")


if __name__ == "__main__":
    main()
