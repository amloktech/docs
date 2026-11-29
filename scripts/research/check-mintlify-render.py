#!/usr/bin/env python3
"""Request every Research/Whitepapers route from a running Mintlify preview."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import html
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def routes(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from routes(item)
    elif isinstance(value, dict):
        for key in ('groups', 'pages'):
            yield from routes(value.get(key, []))


def plain(value):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', '', value)).split())


def check(base, route):
    source = (ROOT / (route + '.mdx')).read_text()
    match = re.search(r'^title:\s*["\'](.+?)["\']\s*$', source, re.M)
    if not match:
        return {'route': route, 'passed': False, 'error': 'Missing quoted title'}
    expected = plain(match[1])
    try:
        with urllib.request.urlopen(base.rstrip('/') + '/' + route, timeout=60) as response:
            body = response.read().decode('utf-8')
            status = response.status
        headings = [plain(value) for value in re.findall(r'<h1\b[^>]*>(.*?)</h1>', body, re.S)]
        titles = [plain(value) for value in re.findall(r'<title>(.*?)</title>', body, re.S)]
        errors = [marker for marker in ('Application error', 'data-nextjs-error',
                                        'NEXT_HTTP_ERROR_FALLBACK', 'katex-error') if marker in body]
        passed = status == 200 and expected in headings and not errors
        return {'route': route, 'status': status, 'passed': passed, 'title': titles,
                'expected_heading': expected, 'headings': headings, 'bytes': len(body.encode()),
                'rendered_math_expressions': body.count('katex-mathml'), 'error_markers': errors}
    except Exception as exc:
        return {'route': route, 'passed': False, 'error': str(exc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://localhost:3000')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    config = json.loads((ROOT / 'docs.json').read_text())
    pages = sorted({route for tab in config['navigation']['tabs']
                    if tab.get('tab') in ('Research', 'Whitepapers') for route in routes(tab)})
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda route: check(args.base_url, route), pages))
    failures = [result for result in results if not result['passed']]
    report = {'base_url': args.base_url, 'pages': len(results), 'passed': not failures,
              'checks': 'HTTP 200, expected rendered H1, no server or KaTeX error markers',
              'results': results}
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'pages': len(results), 'passed': not failures, 'failures': failures}, indent=2))
    raise SystemExit(bool(failures))


if __name__ == '__main__':
    main()
