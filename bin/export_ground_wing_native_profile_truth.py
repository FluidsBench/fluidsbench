#!/usr/bin/env python3
"""Export the Ground-Wing profile truth for the website plots.

Only Python's standard library is needed. The truth values come without
resampling from the evaluator's hash-pinned profile-support files.

Export mode needs --support-root, a directory with <case_id>/profile-support.json
for the 211 test runs. The release index in the submission repository pins
the SHA-256 of each file.

--check needs no support files. It checks each case file against the release
index (support SHA-256, series counts and sample counts) and against the
series rules. It then compares every index byte with a regeneration. Add
--support-root to also regenerate each case file byte for byte.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRUTH_ROOT = ROOT / "assets/data/profile-ground-truth"
DATASET_ID = "ground-wing"
BUNDLE = f"datasets/{DATASET_ID}/native-v1"
RELEASE = "ground-wing-native-profile-truth-v1"
REVISION = "f47db91ed778f223d2095ac262fb7b094d3441d4"
SUPPORT_INDEX_SHA = "a70c1cc6fb75d6a6f99ccf342ae8c3e1945afe92692df5bca43a38817d73321d"
SOURCE_PIN_SHA = "9f37773a892b79276169e0b733cf9dd0c1fac0c62e968b40ee75b5bc0b0590a1"
DEFINITION_SHA = "b17ce50726c679f6f600b6f756fa760aa96291850f43e367e9bdcddc13403dcb"
CASE_COUNT = 211
SPLITS = ["stratified", "drag_outlier", "interpolated"]
FAMILIES = {
    "cp_cut": ("pressure_profiles", 39, "raw_native_cell_id"),
    "ground_gap_velocity": ("velocity_profiles", 117, "raw_native_point_id"),
    "endplate_wake": ("velocity_profiles", 2, "raw_native_point_id"),
}
SERIES_PER_CASE = sum(count for _, count, _ in FAMILIES.values())
CASE_SCHEMA = "ground-wing-native-profile-truth-case-v1"
SPLIT_SCHEMA = "ground-wing-native-profile-truth-split-index-v1"
MASTER_SCHEMA = "ground-wing-native-profile-truth-index-v1"
SERIES_KEYS = (
    "station_id",
    "quantity_id",
    "coordinate_id",
    "coordinate_unit",
    "native_association",
    "native_field",
    "support_identity_sha256",
)
STATION_KEYS = ("station_id", "y_m", "le_m", "te_m", "sp_m", "chord_m", "local_aoa_deg")


def binding():
    return {
        "schema_version": "1.0",
        "release_id": RELEASE,
        "dataset_id": DATASET_ID,
        "dataset_revision": REVISION,
        "case_support_index_sha256": SUPPORT_INDEX_SHA,
        "native_source_pin_sha256": SOURCE_PIN_SHA,
        "profile_definition_sha256": DEFINITION_SHA,
        "source_kind": "native_cfd",
        "analytical_dummy": False,
        "status": "candidate_owner_review_required",
        "usage": "browser_visualization_only_not_metric_recomputation",
        "series_per_case": SERIES_PER_CASE,
    }


def encode(value):
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    ).encode()


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def pinned(path, expected):
    payload = Path(path).read_bytes()
    if digest(payload) != expected:
        raise ValueError(f"{path}: differs from the pinned SHA-256")
    return json.loads(payload)


def spec_root(submission_root):
    return Path(submission_root) / f"benchmark-specs/{DATASET_ID}"


def load_contract(submission_root):
    """Return (support index, specification, split case IDs), all hash-pinned."""

    root = spec_root(submission_root)
    index = pinned(root / "proposal/case-support-index.json", SUPPORT_INDEX_SHA)
    pinned(root / "proposal/native-source-pin.json", SOURCE_PIN_SHA)
    pinned(root / "profile-definition-v1.json", DEFINITION_SHA)
    specification = json.loads((root / "submission-spec.json").read_text())
    if [s["id"] for s in specification["splits"]] != SPLITS:
        raise ValueError("Ground-Wing must declare the three official test splits")
    if index["support_release"]["revision"] != REVISION:
        raise ValueError("the support index revision differs from the export revision")
    splits = {}
    for split in specification["splits"]:
        case_ids = pinned(root / split["index_file"], split["sha256"])["case_ids"]
        if len(case_ids) != split["case_count"] or len(set(case_ids)) != len(case_ids):
            raise ValueError(f"{split['id']}: incomplete or duplicate case IDs")
        if any(case_id not in index["cases"] for case_id in case_ids):
            raise ValueError(f"{split['id']}: a case has no release support")
        splits[split["id"]] = (split, case_ids)
    if len(index["cases"]) != CASE_COUNT or set(index["cases"]) != {
        case_id for _, ids in splits.values() for case_id in ids
    }:
        raise ValueError("the truth must cover exactly the 211-run test union")
    return index, specification, splits


def finite(values):
    return all(type(v) in (int, float) and math.isfinite(v) for v in values)


def series_errors(case_id, series, index_entry):
    """Return the rule violations of one case's series list."""

    errors = []
    counts = {family: 0 for family in FAMILIES}
    samples = {family: 0 for family in FAMILIES}
    seen = set()
    for item in series:
        family = item.get("family_id")
        label = f"{case_id}/{item.get('station_id')}"
        if family not in FAMILIES:
            errors.append(f"{label}: unknown family {family!r}")
            continue
        panel, _, id_key = FAMILIES[family]
        key = (item.get("panel_id"), item.get("station_id"), item.get("quantity_id"))
        if item.get("panel_id") != panel or key in seen:
            errors.append(f"{label}: wrong panel or duplicate series")
        seen.add(key)
        coordinate, value, ids = item.get("coordinate"), item.get("value"), item.get(id_key)
        n = item.get("sample_count")
        if not all(isinstance(a, list) for a in (coordinate, value, ids)) or not (
            n == len(coordinate) == len(value) == len(ids) and n >= 2
        ):
            errors.append(f"{label}: sample arrays differ in length or have fewer than 2 points")
            continue
        if not (finite(coordinate) and finite(value)):
            errors.append(f"{label}: non-finite coordinate or value")
        if any(a >= b for a, b in zip(coordinate, coordinate[1:])):
            errors.append(f"{label}: coordinates must increase")
        if any(type(i) is not int or i < 0 for i in ids):
            errors.append(f"{label}: invalid native IDs")
        if family == "cp_cut":
            display = item.get("display_x_over_c")
            if not isinstance(display, list) or len(display) != n or not finite(display):
                errors.append(f"{label}: invalid display x/c")
        counts[family] += 1
        samples[family] += n
    if counts != index_entry["profile_series_counts"]:
        errors.append(f"{case_id}: series counts differ from the release index")
    if samples != index_entry["profile_sample_counts"]:
        errors.append(f"{case_id}: sample counts differ from the release index")
    return errors


def case_payload(case_id, support, support_sha256):
    """Return the website case file bytes for one profile-support document."""

    if support.get("case_id") != case_id:
        raise ValueError(f"{case_id}: profile support names another case")
    series = []
    for source in support["series"]:
        family = source["family_id"]
        panel, _, id_key = FAMILIES[family]
        item = {"panel_id": panel, "family_id": family}
        item.update({key: source[key] for key in SERIES_KEYS})
        item["sample_count"] = len(source["coordinate"])
        item["coordinate"] = source["coordinate"]
        item["value"] = source["value"]
        item[id_key] = source[id_key]
        if family == "cp_cut":
            item["display_x_over_c"] = source["display_x_over_c"]
            item["upper_branch_emitted_index_stop"] = source["upper_branch_emitted_index_stop"]
        item["segments"] = source["segments"]
        item["unsupported_samples"] = source["unsupported_samples"]
        series.append(item)
    case = {
        "case_id": case_id,
        "profile_support_sha256": support_sha256,
        "ride_height_m": support["ride_height_m"],
        "wake_height_m": support["wake_height_m"],
        "wake_height_rule": support["wake_height_rule"],
        "endplate_te_x_m": support["endplate_te_x_m"],
        "pitching_moment_reference": support["pitching_moment_reference"],
        "stations": [{key: s[key] for key in STATION_KEYS} for s in support["stations"]],
        "series": series,
    }
    return encode({**binding(), "schema": CASE_SCHEMA, "cases": [case]})


def case_document_errors(case_id, document, index_entry):
    if {k: document.get(k) for k in binding()} != binding() or document.get("schema") != CASE_SCHEMA:
        return [f"{case_id}: case file has a stale or wrong release binding"]
    cases = document.get("cases")
    if not isinstance(cases, list) or len(cases) != 1 or cases[0].get("case_id") != case_id:
        return [f"{case_id}: case file must hold exactly this case"]
    case = cases[0]
    if case.get("profile_support_sha256") != index_entry["files"]["profile-support.json"]["sha256"]:
        return [f"{case_id}: profile-support SHA-256 differs from the release index"]
    if len(case.get("stations", [])) != FAMILIES["cp_cut"][1]:
        return [f"{case_id}: expected 39 stations"]
    return series_errors(case_id, case.get("series", []), index_entry)


def assemble(case_files, splits):
    """Return (index files, manifest dataset entry) for verified case files."""

    files = {}
    references = {
        case_id: {
            "file": f"../cases/{case_id}.json",
            "case_ids": [case_id],
            "sha256": digest(payload),
        }
        for case_id, payload in case_files.items()
    }
    dataset = {"id": DATASET_ID, "name": "Ground-Wing", "splits": [], "case_sets": []}
    master_splits = []
    for split_id, (split, case_ids) in splits.items():
        payload = encode(
            {
                **binding(),
                "schema": SPLIT_SCHEMA,
                "split_id": split_id,
                "case_set_id": split["case_set_id"],
                "case_id_status": "official",
                "case_count": len(case_ids),
                "case_ids": case_ids,
                "chunks": [references[c] for c in case_ids],
            }
        )
        name = f"splits/{split_id}.json"
        files[name] = payload
        dataset["splits"].append(
            {
                "id": split_id,
                "label": split["label"],
                "case_set_id": split["case_set_id"],
                "case_count": len(case_ids),
            }
        )
        dataset["case_sets"].append(
            {
                "id": split["case_set_id"],
                "index_file": f"{BUNDLE}/{name}",
                "index_sha256": digest(payload),
                "case_count": len(case_ids),
                "case_id_status": "official",
            }
        )
        master_splits.append({"split_id": split_id, "path": name, "sha256": digest(payload)})
    case_ids = sorted(case_files)
    master = encode(
        {
            **binding(),
            "schema": MASTER_SCHEMA,
            "case_count": len(case_ids),
            "case_ids": case_ids,
            "cases": [
                {**references[c], "file": f"cases/{c}.json"} for c in case_ids
            ],
            "splits": master_splits,
        }
    )
    files["index.json"] = master
    dataset["native_profile_truth"] = {
        **binding(),
        "case_count": len(case_ids),
        "case_set_count": len(splits),
        "master_index_file": f"{BUNDLE}/index.json",
        "master_index_sha256": digest(master),
    }
    return files, dataset


def export(submission_root, support_root):
    index, _, splits = load_contract(submission_root)
    case_files = {}
    for case_id, entry in sorted(index["cases"].items()):
        record = entry["files"]["profile-support.json"]
        support = pinned(Path(support_root) / case_id / "profile-support.json", record["sha256"])
        payload = case_payload(case_id, support, record["sha256"])
        errors = case_document_errors(case_id, json.loads(payload), entry)
        if errors:
            raise ValueError("\n".join(errors))
        case_files[case_id] = payload
    files, dataset = assemble(case_files, splits)
    files.update({f"cases/{c}.json": p for c, p in case_files.items()})
    return files, dataset


def bundle_errors(truth_root, dataset, submission_root, support_root=None):
    """Return the differences between the website bundle and the release."""

    try:
        index, _, splits = load_contract(submission_root)
    except (OSError, ValueError, KeyError) as error:
        return [f"{DATASET_ID}: cannot load the release contract: {error}"]
    root = Path(truth_root) / BUNDLE
    errors = []
    case_files = {}
    for case_id, entry in sorted(index["cases"].items()):
        path = root / "cases" / f"{case_id}.json"
        if not path.is_file():
            errors.append(f"{DATASET_ID}/{case_id}: case file is missing")
            continue
        payload = path.read_bytes()
        try:
            errors.extend(case_document_errors(case_id, json.loads(payload), entry))
        except ValueError as error:
            errors.append(f"{DATASET_ID}/{case_id}: {error}")
        case_files[case_id] = payload
    if errors:
        return errors
    if support_root is not None:
        expected, _ = export(submission_root, support_root)
    else:
        expected, _ = assemble(case_files, splits)
        expected.update({f"cases/{c}.json": p for c, p in case_files.items()})
    _, expected_dataset = assemble(case_files, splits)
    if dataset != expected_dataset:
        errors.append(f"{DATASET_ID}: release declaration differs from the native truth bundle")
    actual = {str(p.relative_to(root)) for p in root.rglob("*.json")}
    if actual != set(expected):
        errors.append(f"{DATASET_ID}: stale, missing or extra profile data files")
    for name, payload in expected.items():
        path = root / name
        if not path.is_file() or path.read_bytes() != payload:
            errors.append(f"{DATASET_ID}/{name}: differs from the pinned native CFD export")
    stale = Path(truth_root) / f"datasets/{DATASET_ID}"
    extra = [p for p in stale.rglob("*.json") if root not in p.parents]
    if extra:
        errors.append(f"{DATASET_ID}: files outside {BUNDLE} remain: {sorted(map(str, extra))[:3]}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission-root", type=Path, required=True)
    parser.add_argument("--support-root", type=Path)
    parser.add_argument("--truth-root", type=Path, default=TRUTH_ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.truth_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if args.check:
        dataset = next(d for d in manifest["datasets"] if d["id"] == DATASET_ID)
        errors = bundle_errors(args.truth_root, dataset, args.submission_root, args.support_root)
        if errors:
            raise SystemExit("\n".join(errors[:50]))
    else:
        if args.support_root is None:
            parser.error("export mode needs --support-root")
        files, dataset = export(args.submission_root, args.support_root)
        root = args.truth_root / BUNDLE
        for name, payload in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
        # Delete only Ground-Wing JSON files absent from the reproducible export.
        for path in (args.truth_root / f"datasets/{DATASET_ID}").rglob("*.json"):
            if root not in path.parents or str(path.relative_to(root)) not in files:
                path.unlink()
        manifest["datasets"] = [
            dataset if d["id"] == DATASET_ID else d for d in manifest["datasets"]
        ]
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print(
        f"Ground-Wing: {len(SPLITS)} splits, {CASE_COUNT} native CFD cases, "
        f"{SERIES_PER_CASE} series per case verified"
    )


if __name__ == "__main__":
    main()
