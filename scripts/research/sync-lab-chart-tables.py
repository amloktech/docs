#!/usr/bin/env python3
"""Synchronize agent-visible chart data beside Research React charts.

Mintlify custom React components do not provide their data in Markdown/LLM
output. This writes a matching Visibility block after each LabChart in the new
research directory. Only generated marker blocks are added or replaced.
Run with --check to detect stale or missing snapshots without writing files.
"""

import argparse
from resource_links import web_url
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/research-chart-catalog.json"
PAGES = ROOT / "research"
BEGIN = "{/* BEGIN LAB CHART DATA "
END = "{/* END LAB CHART DATA "
PATTERN = re.compile(
    r"(?P<tag><LabChart\b[^>]*\bchart=[\"'](?P<chart>[a-z0-9-]+)[\"'][^>]*/>)"
    r"(?P<block>\s*\{/\* BEGIN LAB CHART DATA (?P<block_chart>[a-z0-9-]+) \*/\}"
    r".*?\{/\* END LAB CHART DATA (?P=block_chart) \*/\})?",
    re.DOTALL,
)


def cell(value):
    """Escape Markdown table separators without altering numeric precision."""
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def raw_number(value):
    # JSON preserves the source decimal precision without display rounding.
    assert isinstance(value, (int, float)) and not isinstance(value, bool), value
    return json.dumps(value, allow_nan=False)


def snapshot(chart_id, chart):
    units = {"score": "score, 0-1", "fraction": "fraction, 0-1", "count": "count", "hours": "hours"}
    directions = {"higher": "Higher is better", "lower": "Lower is better", "neutral": "Interpret in context"}
    columns = []
    for metric in chart["metrics"]:
        for series in metric["series"]:
            label = f'{series["label"]}: {metric["label"]}' if len(metric["series"]) > 1 else metric["label"]
            columns.append((series["key"], f'{label} ({units[metric["unit"]]})'))
    grouped = any("group" in row for row in chart["rows"])
    headings = ["Method or cohort"] + (["Group"] if grouped else []) + [label for _, label in columns]
    value_note = "The table preserves the source numeric values."
    metric_units = {metric["unit"] for metric in chart["metrics"]}
    if "fraction" in metric_units:
        value_note += " Fractions use a 0-1 scale (for example, 0.542 means 54.2%)."
    if "score" in metric_units:
        value_note += " Scores are not percentages or accuracy rates."
    value_note += " Each measure appears in a separate graphic. This table includes all reported measures and comparison rows."
    lines = [
        BEGIN + chart_id + " */}",
        '<Visibility for="agents">',
        "",
        f'**Chart data: {chart["title"]}**',
        "",
        chart["description"],
        "",
        f'**Evidence:** {chart["evidence"]}. **Evaluation conditions:** {chart["condition"]}',
        "",
        value_note,
        "",
        "| " + " | ".join(cell(heading) for heading in headings) + " |",
        "| " + " | ".join(["---"] * (1 + int(grouped)) + ["---:"] * len(columns)) + " |",
    ]
    for row in chart["rows"]:
        values = [cell(row["label"])] + ([cell(row["group"])] if grouped else []) + [raw_number(row["values"][key]) for key, _ in columns]
        lines.append("| " + " | ".join(values) + " |")
    lines += ["", "**Measure definitions**", ""]
    for metric in chart["metrics"]:
        lines.append(f'- **{metric["label"]}:** {metric["description"]} {directions[metric["direction"]]}.')
        for location in metric.get("sourceLocations", []):
            source = next(source for source in chart["sources"] if source["id"] == location["source"])
            detail = ", ".join(part for part in [
                f'worksheet `{location["sheet"]}`' if location.get("sheet") else None,
                f'cells `{location["range"]}`' if location.get("range") else None,
                location.get("section"),
                f'column `{location["column"]}`' if location.get("column") else None,
                f'Figure {location["figure"]}' if location.get("figure") else None,
                location.get("measure"),
            ] if part)
            lines.append(f'  Source: [{source["label"]}]({web_url(source["url"])}), {detail}.')
    lines += ["", "**Sources**", ""]
    for source in chart["sources"]:
        location = f', worksheet `{source["sheet"]}`, cells `{source["range"]}`' if source.get("sheet") else ""
        lines.append(f'- [{source["label"]}]({web_url(source["url"])}){location}.')
    lines += ["", "</Visibility>", END + chart_id + " */}"]
    return "\n".join(lines)


def synchronize(text, charts, path):
    found = 0
    block_count = 0

    def replace(match):
        nonlocal found, block_count
        chart_id = match["chart"]
        assert chart_id in charts, f"Unknown chart {chart_id} in {path}"
        assert charts[chart_id]["visibility"] == "public", f"Internal chart {chart_id} referenced in {path}"
        if match["block"]:
            block_count += 1
        found += 1
        return match["tag"] + "\n\n" + snapshot(chart_id, charts[chart_id])

    updated = PATTERN.sub(replace, text)
    assert text.count(BEGIN) == text.count(END) == block_count, f"Unattached or unbalanced chart-data markers in {path}"
    assert updated.count(BEGIN) == updated.count(END) == found, path
    assert updated.count('<Visibility for="agents">') - updated.count("</Visibility>") == text.count('<Visibility for="agents">') - text.count("</Visibility>"), path
    return updated, found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    charts = json.loads(DATA.read_text())["charts"]
    stale = []
    chart_count = 0
    page_count = 0
    for path in sorted(PAGES.rglob("*.mdx")):
        original = path.read_text()
        if "<LabChart" not in original and BEGIN not in original:
            continue
        updated, count = synchronize(original, charts, path.relative_to(ROOT))
        chart_count += count
        page_count += 1
        if updated != original:
            stale.append(str(path.relative_to(ROOT)))
            if not args.check:
                path.write_text(updated)
    if args.check and stale:
        raise SystemExit("Chart data snapshots are stale. Run scripts/research/sync-lab-chart-tables.py:\n" + "\n".join(stale))
    verb = "Checked" if args.check else "Synchronized"
    print(f"{verb} {chart_count} agent-readable chart snapshots in {page_count} Research pages.")


if __name__ == "__main__":
    main()
