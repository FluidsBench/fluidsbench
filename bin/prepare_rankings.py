#!/usr/bin/env python3
"""Reproduce compact rankings and their page index from the pinned public release."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "_data/ranking_index.json"
IDENTITY = ("dataset_id", "split_id", "submission_id")


def verified(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch for {path}")
    return json.loads(raw)


def prepare(root, status):
    manifest = verified(root / "leaderboard/manifest.json", status["manifest_sha256"])
    release = manifest["data_release"]
    if release["status"] != "official" or any(release[k] != v for k, v in status["release"].items()):
        raise ValueError("Expected the selected official release")
    rows = verified(root / manifest["all_file"], release["feed_sha256"])
    claims = release["claims"]
    index = verified(root / claims["index_file"], claims["index_sha256"])
    if index["release_id"] != release["id"] or index["feed_sha256"] != release["feed_sha256"]:
        raise ValueError("Claim index belongs to a different release")
    records = {record["claim_id"]: record for record in index["records"]}
    if len(records) != len(index["records"]) or len(records) != claims["record_count"]:
        raise ValueError("Duplicate or missing claim records")

    base = release["asset_base_url"]
    results = []
    for position, row in enumerate(rows):
        identity = "/".join(row[k] for k in IDENTITY)
        record = records.pop(f"{release['id']}/{identity}")
        filename = f"leaderboard/claims/{identity}.json"
        if record["file"] != filename or any(record[k] != row[k] for k in IDENTITY):
            raise ValueError(f"Wrong claim reference for {identity}")
        claim = verified(root / filename, record["sha256"])
        ranking = row["ranking"]
        result_url = (f"{release['release_view_url']}?view=result&dataset={row['dataset_id']}"
                      f"&split={row['split_id']}&result={row['submission_id']}")
        if (claim["release"]["id"] != release["id"] or claim["claim_id"] != record["claim_id"]
                or any(claim["result"][k] != row[k] for k in (*IDENTITY, "model"))
                or claim["ranking"] != ranking or claim["claim_record_url"] != base + filename
                or claim["result_permalink"] != result_url
                or claim["bindings"]["result"]["row_index"] != position
                or claim["bindings"]["result"]["feed_sha256"] != release["feed_sha256"]):
            raise ValueError(f"Claim disagrees with the published result for {identity}")
        # Never derive a rank from the unrounded metric, including for ties.
        results.append({
            **{k: row.get(k) for k in (*IDENTITY, "model", "institution", "parameter_count_millions")},
            "ranking_metric": ranking["metric_id"], "value": ranking["value"],
            "display_value": ranking["display_value"], "rank": ranking["rank"],
            "result_url": result_url, "claim_record_url": claim["claim_record_url"],
        })
    if records:
        raise ValueError("Claim index contains unknown results")
    results.sort(key=lambda r: (r["dataset_id"], r["split_id"], r["rank"], r["submission_id"]))
    compact = {
        "schema_version": "1.0", "release_id": release["id"], "release_status": release["status"],
        "source_manifest_url": base + "leaderboard/manifest.json", "source_feed_sha256": release["feed_sha256"],
        "results": results,
    }
    # Split labels come from the release, independent of later changes to submission guidance.
    metadata = {
        "manifest_sha256": status["manifest_sha256"], "published_at": release["generated_at"],
        "datasets": {
            d["slug"]: {"name": d["name"], "splits": {s["id"]: s["name"] for s in d["splits"]}}
            for d in manifest["datasets"]
        },
    }
    return compact, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-root", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    status = json.loads((ROOT / "_data/submission_status.json").read_bytes())
    compact, metadata = prepare(args.release_root, status)
    output = ROOT / "assets/data/leaderboard" / compact["release_id"] / "rankings.json"
    if not args.check and not output.exists():
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(compact, indent=2, ensure_ascii=False) + "\n")
    if json.loads(output.read_bytes()) != compact:
        raise ValueError(f"{output} differs from the official release")
    metadata["rankings_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
    if args.check:
        if json.loads(INDEX.read_bytes()) != metadata:
            raise ValueError("Regenerate the current ranking index with bin/prepare_rankings.py")
    else:
        INDEX.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n")
    print(f"Verified {len(compact['results'])} rankings and claim records for {compact['release_id']}.")


if __name__ == "__main__":
    main()
