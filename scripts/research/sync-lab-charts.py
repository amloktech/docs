#!/usr/bin/env python3
"""Validate research chart data and embed it in the Mintlify component.

Normal use: python scripts/research/sync-lab-charts.py
Check generated output: python scripts/research/sync-lab-charts.py --check
Optional source audit: add --source-dir PATH --paper-text PATH, pointing to the
read-only workbook JSON extractions and the whitepaper text snapshot.
"""

import argparse
from resource_links import web_url
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/research-chart-catalog.json"
COMPONENT = ROOT / "snippets/research-lab-charts.jsx"
START = "  // LAB_CHART_DATA_START\n"
END = "  // LAB_CHART_DATA_END"


def validate(data):
    assert data["schemaVersion"] == 1
    assert data["charts"], "No chart data"
    checked = 0
    for chart_id, chart in data["charts"].items():
        assert chart["visibility"] in {"public", "internal"}, chart_id
        assert chart["condition"] and chart["evidence"] and chart["sources"], chart_id
        metric_ids = [metric["id"] for metric in chart["metrics"]]
        assert len(metric_ids) == len(set(metric_ids)), chart_id
        assert chart["defaultMetric"] in metric_ids, chart_id
        assert len({row["label"] for row in chart["rows"]}) == len(chart["rows"]), chart_id
        if "groups" in chart:
            assert chart["groups"][0] == "All", chart_id
            assert all(row["group"] in chart["groups"] for row in chart["rows"]), chart_id
        for source in chart["sources"]:
            assert source["url"].startswith(("https://docs.google.com/", "https://drive.google.com/file/d/")), source
        for metric in chart["metrics"]:
            assert metric.get("sourceLocations"), (chart_id, metric["id"], "Missing result location")
            for location in metric["sourceLocations"]:
                assert location["source"] in {source["id"] for source in chart["sources"]}, (chart_id, location)
                assert location.get("range") or location.get("section") or location.get("figure"), (chart_id, location)
            assert metric["unit"] in {"score", "fraction", "count", "hours"}, metric
            assert metric["direction"] in {"higher", "lower", "neutral"}, metric
            lo, hi = metric["domain"]
            assert lo == 0 and hi > lo, (chart_id, "Bar charts require a zero baseline")
            for row in chart["rows"]:
                for series in metric["series"]:
                    value = row["values"][series["key"]]
                    assert isinstance(value, (int, float)) and math.isfinite(value), (chart_id, row)
                    assert lo <= value <= hi, (chart_id, row, metric)
                    scale = 100 if metric["unit"] == "fraction" else 1
                    assert math.isclose(round(value * scale, metric["decimals"]), value * scale, abs_tol=1e-10), (chart_id, "Formatting loses source precision", row)
                    checked += 1
    return checked


def audit_sources(data, directory, paper_text):
    checked = 0
    for chart_id, chart in data["charts"].items():
        sources = {source["id"]: source for source in chart["sources"]}
        for row in chart["rows"]:
            for key, ref in row.get("sourceCells", {}).items():
                source = sources[ref["source"]]
                sheets = json.loads((directory / (source["file"] + ".json")).read_text())
                sheet = next(sheet for sheet in sheets if sheet["sheet"] == source["sheet"])
                match = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", ref["cell"])
                column = 0
                for char in match[1]:
                    column = column * 26 + ord(char) - 64
                value = sheet["values"][int(match[2]) - 1][column - 1]
                assert value == row["values"][key], (chart_id, ref, value, row["values"][key])
                checked += 1
    if paper_text:
        papers = json.loads(paper_text.read_text())
        text = next(paper["content"] for paper in papers if "WP01_" in paper["title"])
        table = text.split("Model / Pipeline\n", 1)[1]
        for row in data["charts"]["reconciliation"]["rows"]:
            cells = table.split(row["sourceLabel"] + "\n", 1)[1].splitlines()
            for key, index in [("leaf_f1", 1), ("french_f1", 2), ("nsf_f1", 3)]:
                assert float(cells[index]) == row["values"][key], (row["label"], key)
                checked += 1
            assert math.isclose(float(cells[4].removesuffix("%")) / 100, row["values"]["revenue_error"]), row
            checked += 1
    return checked


def public_catalog(data):
    """Embed only presentation fields; keep source audit metadata internal."""
    def fields(record, names):
        return {key: record[key] for key in names if key in record}

    charts = {}
    for chart_id, chart in data["charts"].items():
        if chart["visibility"] != "public":
            continue
        public = fields(chart, ("title", "description", "evidence", "condition"))
        public["metrics"] = []
        for metric in chart["metrics"]:
            item = fields(metric, ("id", "label", "unit", "direction", "domain", "description", "decimals"))
            item["series"] = [fields(series, ("key", "label")) for series in metric["series"]]
            item["sourceLocations"] = [fields(location, ("source", "sheet", "range", "section", "column", "figure", "measure")) for location in metric["sourceLocations"]]
            public["metrics"].append(item)
        public["rows"] = [fields(row, ("label", "values")) for row in chart["rows"]]
        public["sources"] = [fields(source, ("id", "label", "url", "sheet", "range")) for source in chart["sources"]]
        for source in public["sources"]:
            source["url"] = web_url(source["url"])
        charts[chart_id] = public
    return {"charts": charts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--source-dir", type=Path)
    parser.add_argument("--paper-text", type=Path)
    args = parser.parse_args()
    data = json.loads(DATA.read_text())
    count = validate(data)
    if args.source_dir:
        audited = audit_sources(data, args.source_dir, args.paper_text)
        print(f"Matched {audited} numeric values to source workbook cells and paper rows.")
    current = COMPONENT.read_text()
    before, tail = current.split(START, 1)
    _, after = tail.split(END, 1)
    serialized = json.dumps(public_catalog(data), ensure_ascii=False, separators=(",", ":"))
    generated = before + START + "  const catalog = " + serialized + ";\n" + END + after
    if args.check:
        assert generated == current, "Chart data changed: run scripts/research/sync-lab-charts.py"
    else:
        COMPONENT.write_text(generated)
    print(f"Validated {len(data['charts'])} charts and {count} plotted values; component is synchronized.")


if __name__ == "__main__":
    main()
