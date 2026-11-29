#!/usr/bin/env python3
"""Keep visible Research reference tables readable without mobile panning."""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
count = 0
stale = []


def wrap(match):
    global count
    table = match[0]
    headings = [re.sub(r"[*`]", "", cell.strip()) for cell in table.splitlines()[0].strip("|").split("|")]
    labels = {f"--lab-col-{i + 1}": json.dumps(label) for i, label in enumerate(headings)}
    count += 1
    return '<div className="lab-reference-table" style={' + json.dumps(labels) + '}>\n\n' + table.rstrip() + '\n\n</div>\n'


for path in (ROOT / "research").glob("*.mdx"):
    original = path.read_text()
    # Machine snapshots already duplicate a visible component. Keep their
    # original Markdown table representation unchanged.
    parts = re.split(r'(<Visibility for="agents">.*?</Visibility>)', original, flags=re.S)
    for i in range(0, len(parts), 2):
        text = re.sub(r'<div className="lab-reference-table" style=\{[^\n]+\}>\n\n(\|.*?\n)\n</div>\n', r'\1', parts[i], flags=re.S)
        parts[i] = re.sub(r'^\|[^\n]+\n\|[ \t:|\-]+\n(?:\|[^\n]*\n)+', wrap, text, flags=re.M)
    updated = ''.join(parts)
    if updated != original:
        stale.append(str(path.relative_to(ROOT)))
        if not args.check:
            path.write_text(updated)

if args.check and stale:
    raise SystemExit("Run scripts/research/sync-lab-reference-tables.py:\n" + '\n'.join(stale))
print(f"{'Checked' if args.check else 'Synchronized'} {count} responsive reference tables.")
