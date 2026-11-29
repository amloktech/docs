#!/usr/bin/env python3
"""Check static root-relative links in the Research/Whitepapers tabs and imports.

Reads navigation, page headings, explicit IDs, Markdown links, JSX link/source
attributes, source URL properties, and recursively imported snippet files.
It does not fetch external URLs or evaluate dynamically constructed links.
"""
import html
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]


def pages(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from pages(item)
    elif isinstance(value, dict):
        for key in ('groups', 'pages'):
            yield from pages(value.get(key, []))


def visible_source(source):
    # Preserve line numbers while excluding fenced examples and frontmatter.
    def blank(match):
        return '\n' * match.group(0).count('\n')
    source = re.sub(r'^---\r?\n.*?\r?\n---\r?\n', blank, source, count=1, flags=re.S)
    return re.sub(r'^(`{3,}|~{3,})[^\n]*\n.*?^\1[^\n]*(?:\n|$)', blank, source, flags=re.M | re.S)


def heading_text(text):
    text = re.sub(r'!?(?:\[([^\]]+)\])\([^)]*\)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'[`*_~]', '', text)
    return html.unescape(text).strip()


def slug(text):
    # GitHub-style heading IDs: retain letters/numbers/marks, spaces, '-' and '_'.
    return ''.join(c for c in text.lower()
                   if c in ' -_' or unicodedata.category(c)[0] in 'LNM').replace(' ', '-')


def anchors(path):
    source = visible_source(path.read_text())
    found = set(re.findall(r'\bid\s*=\s*[\{]?\s*["\']([^"\']+)["\']', source))
    counts = {}
    for match in re.finditer(r'^#{1,6}\s+(.+?)\s*#*\s*$', source, re.M):
        base = slug(heading_text(match.group(1)))
        index = counts.get(base, 0)
        value = base if index == 0 else f'{base}-{index}'
        while value in found:
            index += 1
            value = f'{base}-{index}'
        found.add(value)
        counts[base] = index + 1
    return found


def targets(source):
    expressions = [
        r'!?\[[^\]]*\]\((/[^\s)]+)',
        r'\b(?:href|url|src|link)\s*["\']?\s*(?:=|:)\s*\{?\s*["\'](/[^"\'\s]+)["\']',
        r'\bfrom\s*["\'](/snippets/[^"\']+)["\']',
    ]
    found = set()
    for expression in expressions:
        for match in re.finditer(expression, source):
            value = html.unescape(match.group(1))
            if value.startswith('//') or '${' in value:
                continue
            line = source.count('\n', 0, match.start()) + 1
            if (line, value) not in found:
                found.add((line, value))
                yield line, value


def main():
    config = json.loads((ROOT / 'docs.json').read_text())
    routes = sorted({route for tab in config['navigation']['tabs']
                     if tab.get('tab') in ('Research', 'Whitepapers') for route in pages(tab)})
    scope = {ROOT / f'{route}.mdx' for route in routes}
    queue = list(scope)
    while queue:
        file = queue.pop()
        for match in re.finditer(r'\bfrom\s*["\'](/snippets/[^"\']+)["\']', file.read_text()):
            target = ROOT / match.group(1).lstrip('/')
            if target not in scope and target.exists():
                scope.add(target)
                queue.append(target)
    errors, checked, anchored = [], 0, 0
    cache = {}
    for source in sorted(scope):
        for line, url in targets(visible_source(source.read_text())):
            parsed = urlsplit(url)
            raw = ROOT / unquote(parsed.path).lstrip('/')
            candidates = [raw, raw.with_suffix('.mdx'), raw / 'index.mdx'] if not raw.suffix else [raw]
            target = next((p for p in candidates if p.is_file()), None)
            checked += 1
            error = {'file': str(source.relative_to(ROOT)), 'line': line, 'target': url}
            if target is None:
                errors.append({**error, 'problem': 'missing target'})
            elif parsed.fragment and target.suffix == '.mdx':
                anchored += 1
                if target not in cache:
                    cache[target] = anchors(target)
                fragment = unquote(parsed.fragment)
                if fragment not in cache[target]:
                    errors.append({**error, 'problem': 'missing heading or explicit ID',
                                   'available_anchors': sorted(cache[target])})
    print(json.dumps({'pages': len(routes), 'snippets': len(scope)-len(routes),
                      'static_root_relative_links': checked, 'anchor_links': anchored,
                      'errors': errors}, indent=2))
    raise SystemExit(bool(errors))


if __name__ == '__main__':
    main()
