#!/usr/bin/env python3
"""Compare every published table, JSON feed and CSV with the checked compact release."""
import argparse
import csv
import json
from html.parser import HTMLParser
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
ORIGIN = "https://fluidsbench.org"
COLUMNS = ("dataset_id", "split_id", "submission_id", "model", "institution", "parameter_count_millions",
           "ranking_metric", "value", "display_value", "rank", "result_url", "claim_record_url")


class Table(HTMLParser):
    """Read visible cell text and links after Liquid rendering and minification."""
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "tr" and "data-submission-id" in attr:
            self.row = [attr["data-submission-id"]]
        elif self.row is not None and tag == "a":
            self.row.append(attr["href"])

    def handle_data(self, text):
        if self.row is not None and text.strip():
            self.row.append(text.strip())

    def handle_endtag(self, tag):
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def require(condition, message):
    if not condition:
        raise ValueError(message)


def csv_value(x):
    if x is None:
        return ""
    if isinstance(x, str) and x.lstrip().startswith(("=", "+", "@", "-")):
        return "'" + x
    return str(x)


def check_feeds(root, item, expected, metadata):
    scope = {key: item[key] for key in ("dataset_id", "split_id") if key in item}
    path = "api/v1/" + "/".join(scope.values())
    for ext in ("json", "csv"):
        require(item[f"{ext}_url"] == f"{ORIGIN}/{path}.{ext}", f"Wrong {ext} link for {scope}")
    payload = json.loads((root / f"{path}.json").read_bytes())
    require(item["result_count"] == len(expected) and payload == {
        **metadata, **scope, "result_count": len(expected), "results": expected
    }, f"Unexpected JSON results for {scope}")
    with (root / f"{path}.csv").open(newline="") as source:
        reader = csv.DictReader(source, strict=True)
        require(reader.fieldnames == ["release_id", *COLUMNS], f"CSV header mismatch for {scope}")
        for actual, row in zip(reader, expected, strict=True):
            for key, value in {"release_id": metadata["release_id"], **row}.items():
                if isinstance(value, float):
                    matches = float(actual[key]) == value
                else:
                    matches = actual[key] == csv_value(value)
                require(matches, f"CSV {key} mismatch for {row['submission_id']}")
            require(None not in actual, f"Extra CSV cells for {row['submission_id']}")


def check_table(root, split, rows, release, data_page, sitemap):
    path = f"/data/{split['dataset_id']}/{split['split_id']}/"
    require(split["html_url"] == ORIGIN + path and path in data_page and path in sitemap,
            f"Undiscoverable table at {path}")
    html = (root / path.lstrip("/") / "index.html").read_text()
    require(release in html, f"Missing release at {path}")
    table = Table()
    table.feed(html)
    expected = []
    for row in rows:
        cells = [row["submission_id"], str(row["rank"]), row["result_url"], row["model"]]
        if row["institution"]:
            cells.append(row["institution"])
        expected.append([*cells, row["display_value"], row["claim_record_url"], "JSON"])
    require(table.rows == expected, f"Table differs from release at {path}")


def check(root):
    api = json.loads((root / "api/v1/latest.json").read_bytes())
    status = json.loads((SOURCE / "_data/submission_status.json").read_bytes())
    index = json.loads((SOURCE / "_data/ranking_index.json").read_bytes())
    release = status["release"]["id"]
    file = f"assets/data/leaderboard/{release}/rankings.json"
    metadata = json.loads((SOURCE / file).read_bytes())
    require(api["rankings_url"] == f"{ORIGIN}/{file}" and json.loads((root / file).read_bytes()) == metadata,
            "Published compact rankings differ from release")
    rows = metadata.pop("results")
    metadata.update(source_manifest_sha256=status["manifest_sha256"], published_at=index["published_at"])
    require(all(api[k] == v for k, v in metadata.items()) and api["result_count"] == len(rows),
            "Wrong release or row count in latest.json")
    guide = (root / "llms.txt").read_text()
    data_page = (root / "data/index.html").read_text()
    sitemap = (root / "sitemap.xml").read_text()
    require(release in guide and f"{ORIGIN}/api/v1/latest.json" in guide and "/api/v1/latest.json" in data_page,
            "Missing release discovery links")
    display = json.loads((SOURCE / "_data/leaderboard_display.json").read_bytes())
    visible = [key for key in index["datasets"] if not any(display[key].get(k) for k in ("coming_soon", "hidden"))]
    require([d["dataset_id"] for d in api["datasets"]] == visible, "Wrong public dataset list")
    count = tables = 0
    for dataset in api["datasets"]:
        slug = dataset["dataset_id"]
        entries = [row for row in rows if row["dataset_id"] == slug]
        check_feeds(root, dataset, entries, metadata)
        splits = index["datasets"][slug]["splits"]
        require([s["split_id"] for s in dataset["splits"]] == list(splits), f"Wrong splits for {slug}")
        for split in dataset["splits"]:
            require(split["dataset_id"] == slug and split["name"] == splits[split["split_id"]], f"Wrong split for {slug}")
            selection = [row for row in entries if row["split_id"] == split["split_id"]]
            check_feeds(root, split, selection, metadata)
            if selection:
                check_table(root, split, selection, release, data_page, sitemap)
                tables += 1
                count += len(selection)
            else:
                require("html_url" not in split, "Empty split advertises a ranking table")
    require(count == len(rows), "Incomplete ranking coverage")
    print(f"Verified all {count} rankings across {tables} static tables and all dataset and split downloads.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    check(parser.parse_args().root)
