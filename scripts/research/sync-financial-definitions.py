#!/usr/bin/env python3
"""Synchronize 184 research metric expressions from their versioned register.

Only formula payloads under recognized metric headings and the taxonomy formula
column are replaced. Page prose, examples, tables, and product API files are not
rewritten. --check validates both catalog coverage and exact expression equality.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
REGISTER = Path('data/research-calculation-versions.json')
SPEC = Path('research/resources/metric-specifications.mdx')
TAXONOMY = Path('research/resources/metric-taxonomy.mdx')
PAPERS = {
    Path('whitepapers/01-transaction-reconciliation.mdx'): 79,
    Path('whitepapers/02-financial-event-credit.mdx'): 19,
    Path('whitepapers/03-entity-network-risk.mdx'): 14,
    Path('whitepapers/04-lending-capacity.mdx'): 58,
    Path('whitepapers/05-monitoring-investigation.mdx'): 14,
}
HEADING = re.compile(r'^\*\*`([a-z0-9_]+)`\*\*$', re.M)
FORMULA = re.compile(r'<code>\{(?P<json>".*?")\}</code>|```text\n(?P<text>.*?)\n```', re.S)
ROWS = re.compile(r'rows=\{(\[.*?\])\} formulaColumn=\{5\}', re.S)


def load_register(root):
    register = json.loads((root / REGISTER).read_text())
    records = register['metrics']
    if register['calculation_version'] != 'research-financial-v2':
        raise ValueError('Unexpected research calculation version')
    counts = Counter(r['key'] for r in records)
    if len(records) != 184 or len(counts) != 184 or any(v != 1 for v in counts.values()):
        raise ValueError('Register must contain exactly 184 unique metrics')
    if Counter(r['scope'] for r in records) != {'business': 117, 'business, person': 51, 'person': 16}:
        raise ValueError('Metric scope allocation changed')
    return {r['key']: r for r in records}


def metric_payloads(source):
    """Locate the single formula payload inside every standalone metric section."""
    headings = list(HEADING.finditer(source))
    result = []
    for index, heading in enumerate(headings):
        end = headings[index+1].start() if index+1 < len(headings) else len(source)
        matches = list(FORMULA.finditer(source, heading.end(), end))
        if len(matches) != 1:
            raise ValueError(f'{heading[1]} has {len(matches)} formula payloads, expected one')
        match = matches[0]
        group = 'json' if match.group('json') is not None else 'text'
        value = json.loads(match[group]) if group == 'json' else match[group]
        result.append((heading[1], match.start(group), match.end(group), group, value))
    return result


def render_paper(source, metrics, expected_count):
    found = metric_payloads(source)
    keys = [r[0] for r in found]
    if len(keys) != expected_count or len(set(keys)) != expected_count:
        raise ValueError(f'Expected {expected_count} unique formula sections, found {len(keys)}')
    unknown = set(keys)-metrics.keys()
    if unknown:
        raise ValueError(f'Unknown metric headings: {sorted(unknown)}')
    changes = []
    for key, start, end, kind, expression in reversed(found):
        canonical = metrics[key]['expression']
        if expression != canonical:
            replacement = json.dumps(canonical, ensure_ascii=False) if kind == 'json' else canonical
            source = source[:start]+replacement+source[end:]
            changes.append(key)
    return source, keys, list(reversed(changes))


def render_taxonomy(source, metrics):
    matches = list(ROWS.finditer(source))
    if len(matches) != 1:
        raise ValueError('Expected one taxonomy metric row array')
    match = matches[0]
    rows = json.loads(match[1])
    keys = [r['values'][1] for r in rows]
    if len(keys) != 184 or set(keys) != metrics.keys():
        raise ValueError('Taxonomy must contain every metric exactly once')
    changes = []
    for row in rows:
        values = row['values']
        metric = metrics[values[1]]
        if values[3] != metric['scope'] or values[4] != metric['unit']:
            raise ValueError(f'Scope/unit mismatch for {metric["key"]}; repair explicitly')
        if values[5] != metric['expression']:
            values[5] = metric['expression']
            changes.append(metric['key'])
    if changes:
        source = source[:match.start(1)] + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + source[match.end(1):]
    return source, changes


def synchronize(root=ROOT, check=False):
    metrics = load_register(root)
    outputs = {}
    updates = {}
    all_paper_keys = []
    for relative, count in PAPERS.items():
        original = (root / relative).read_text()
        rendered, keys, changes = render_paper(original, metrics, count)
        all_paper_keys.extend(keys)
        if changes:
            outputs[relative] = rendered
            updates[str(relative)] = changes
    if len(all_paper_keys) != 184 or set(all_paper_keys) != metrics.keys():
        raise ValueError('Whitepapers 01-05 must partition all 184 metric keys exactly once')
    rendered, keys, changes = render_paper((root / SPEC).read_text(), metrics, 184)
    if set(keys) != metrics.keys():
        raise ValueError('Specification has different metric membership')
    if changes:
        outputs[SPEC] = rendered
        updates[str(SPEC)] = changes
    rendered, changes = render_taxonomy((root / TAXONOMY).read_text(), metrics)
    if changes:
        outputs[TAXONOMY] = rendered
        updates[str(TAXONOMY)] = changes
    # Validate every source before making any writes.
    if not check:
        for relative, rendered in outputs.items():
            (root / relative).write_text(rendered)
    return updates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if any formula copy is stale; write nothing')
    args = parser.parse_args()
    updates = synchronize(check=args.check)
    if args.check and updates:
        for path, keys in updates.items():
            print(f'{path}: {", ".join(keys)}')
        raise SystemExit('Research metric copies are stale; run sync-financial-definitions.py')
    count = sum(len(keys) for keys in updates.values())
    print(f'{"Checked" if args.check else "Synchronized"} 184 metrics across five papers and two complete dictionaries ({count} expression updates).')


if __name__ == '__main__':
    main()
