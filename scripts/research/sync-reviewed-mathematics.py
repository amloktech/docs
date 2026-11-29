#!/usr/bin/env python3
"""Keep the mathematical synthesis identical to its normative paper equations."""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / 'research/resources/mathematical-methods.mdx'
BLOCK = re.compile(r'<div className="lab-formula">.*?</div>', re.S)
IDENTIFIER = re.compile(r'\*\*(?:Equation )?(\d+[A-Za-z]?\.\d+[a-z]?)\s*[-–]')
ADDITIONAL = ['1.4', '1.5', '2.2', '2.3', '3B.2', '3B.4', '4.3', '7.2', '8.3a', '8.3b']
START = '{/* BEGIN REVIEWED MATHEMATICS */}'
END = '{/* END REVIEWED MATHEMATICS */}'
CONTEXT_BLOCK = re.compile(r'\{/\* BEGIN MATH CONTEXT [^\n]* \*/\}.*?\{/\* END MATH CONTEXT [^\n]* \*/\}\n*', re.S)
# Required assumptions sometimes sit immediately outside a paper's equation div.
# Keep them with the copied equation, rather than silently dropping its domain.
# Each entry is (optional source path, unique paragraph prefix). None uses the
# equation's own paper. Prefixes must resolve uniquely or generation stops.
CONTEXT = {
    '1.5': {'before': [('research/resources/metric-specifications.mdx', 'A cash-shock start requires')]},
    '2.2': {'before': [(None, 'For each completely observed interval,')]},
    '2.3': {'after': [('research/resources/metric-specifications.mdx', 'For each income stream, freeze')]},
    '2.5': {'before': [
        (None, 'The architecture study groups declared risk-oriented features'),
        (None, 'For each supported numeric feature `x_k`,'),
    ]},
    '3B.2': {'before': [
        (None, 'Connected sub-ledgers allocate intermediary payments'),
        (None, 'An opaque channel may pay a known supplier'),
    ]},
    '7.2': {'before': [(None, 'A model trained only on funded applicants')],
            'after': [(None, 'For each fixed predictor, the augmented risk')]},
    '8.1': {'before': [(None, 'The state-space model first advances the previous state')]},
    '8.2': {'after': [(None, 'For an observational interpretation, the comparison depends')]},
    '9.2': {'after': [(None, 'This bound applies to the reference mechanism above.')]},
    '10.2': {'before': [(None, "The paper combines GAM-24's piecewise monotone risk functions")]},
    '10.3': {'after': [(None, 'With equally likely capacity changes of +CAD 10,000')]},
}


def context(key, position, paper):
    paragraphs = []
    for relative, prefix in CONTEXT.get(key, {}).get(position, []):
        path = ROOT / relative if relative else paper
        matches = [paragraph for paragraph in path.read_text().split('\n\n')
                   if paragraph.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError(f'Expected one context paragraph for {key}: {prefix}')
        paragraphs.append(matches[0])
    if not paragraphs:
        return ''
    marker = f'{key} {position}'
    return (f'{{/* BEGIN MATH CONTEXT {marker} */}}\n\n'
            + '\n\n'.join(paragraphs)
            + f'\n\n{{/* END MATH CONTEXT {marker} */}}\n\n')


def with_context(key, paper, block):
    rendered = context(key, 'before', paper) + block + '\n\n' + context(key, 'after', paper).rstrip()
    # Directional references in the papers may point outside the copied excerpt.
    # Preserve the equations while linking the missing surrounding material.
    references = {
        '2.5': ('The reference scorecard above',
                'The separate reference scorecard in [Whitepaper 02]'
                '(/whitepapers/02-financial-event-credit#reference-scorecard-configuration)'),
        '8.1': ('The rounded percentages below',
                'The rounded recomputation percentages in [Whitepaper 08]'
                '(/whitepapers/08-borrower-state-agents#persistent-borrower-state)'),
    }
    if key in references:
        original, replacement = references[key]
        if rendered.count(original) != 1:
            raise ValueError(f'Expected one directional reference in equation {key}')
        rendered = rendered.replace(original, replacement)
    return rendered


def equations():
    result = {}
    for path in sorted((ROOT / 'whitepapers').glob('[0-9]*.mdx')):
        for block in BLOCK.findall(path.read_text()):
            match = IDENTIFIER.search(block)
            if match:
                key = match[1]
                if key in result:
                    raise ValueError(f'Duplicate paper equation {key}')
                result[key] = (path, block)
    return result


def render():
    source = equations()
    original = TARGET.read_text()
    if START in original:
        original = original[:original.index(START)].rstrip() + '\n'
    original = CONTEXT_BLOCK.sub('', original)
    seen = []

    def replace(match):
        identifier = IDENTIFIER.search(match[0])
        if not identifier:
            return match[0]
        key = identifier[1]
        if key not in source:
            raise ValueError(f'No normative paper for equation {key}')
        seen.append(key)
        return with_context(key, *source[key]).rstrip()

    body = BLOCK.sub(replace, original)
    additions = []
    for key in ADDITIONAL:
        if key in seen:
            continue
        path, block = source[key]
        route = '/' + str(path.relative_to(ROOT).with_suffix(''))
        additions.extend([with_context(key, path, block).rstrip(), f'Source: [Equation {key}]({route}).'])
    body = body.rstrip() + '\n\n' + START + '\n\n'
    body += '## Calculation details\n\n'
    body += ('The equations below use the same calculation versions and domain rules '
             'as their corresponding papers. Research metric identifiers follow '
             '[research-financial-v2](/research/catalog); product API calculations '
             'retain their separately declared versions.\n\n')
    body += '\n\n'.join(additions) + '\n\n' + END + '\n'
    return body, len(seen) + len(additions) // 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    body, count = render()
    if args.check:
        if TARGET.read_text() != body:
            raise SystemExit('Mathematical synthesis is stale; run sync-reviewed-mathematics.py')
    else:
        TARGET.write_text(body)
    print(f'{"Checked" if args.check else "Synchronized"} {count} paper equations.')


if __name__ == '__main__':
    main()
