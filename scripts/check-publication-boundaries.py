#!/usr/bin/env python3
"""Check public documentation boundaries without classifying domain-model prose.

Reads tracked files (their working-tree contents), Mintlify exclusions, rendered
Research/Whitepaper source and imported snippets, and public ZIP members. Binary
assets receive byte-marker checks; this is not OCR or a PDF rendering audit.
Website exclusion does not make a tracked file private on GitHub.
"""
from __future__ import annotations

import argparse
from collections import Counter
import fnmatch
import html
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import unittest
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_PREFIXES = (
    'implementation/research-cohort-evaluations/',
    'implementation/research-institutional-due-diligence-2026-11-29/',
)
PRIVATE_SOURCE = 'AMLOK_Audit_02_OOT_CohortC_Predictions_41250.csv'
AUTO_IGNORED = {'.git', '.github', '.claude', '.agents', '.idea', 'node_modules'}
AUTO_IGNORED_FILES = {'README.md', 'LICENSE.md', 'CHANGELOG.md', 'CONTRIBUTING.md'}
COHORT_ID = re.compile(rb'\b(?:ASM_C_|ENT_C_)\d{3,}\b')
IMPORT = re.compile(r'\bfrom\s*["\']([^"\']+)["\']')
LINKS = re.compile(
    r'!?\[[^\]]*\]\(\s*<?([^\s)>]+)'
    r'|\b(?:href|src|url|link)\s*["\']?\s*(?:=|:)\s*\{?\s*["\']([^"\']+)'
    r'|https?://[^\s"\'<>)}\]]+'
)
# Exact editorial phrases apply to every public page and snippet. The broader
# generated-record terms apply only to study content, since APIs may legitimately
# describe generated records or inputs.
GLOBAL_AUTHORING = re.compile(
    r'\bgenerated case records\b'
    r'|\bassumed (?:activity durations|review times)\b'
    r'|\binternal planning estimates\b'
    r'|\binternal scenario estimates?\b'
    r'|\bfictional company\b'
    r'|\binternal[- ]team exercise\b', re.I
)
# These are specific authoring statements, not a ban on modeling, simulation,
# assumed financial parameters, bootstrap assumptions, or synthetic examples.
AUTHORING = re.compile(
    r'\bgenerated[ -](?:case[ -])?(?:records|inputs|histories)\b'
    r'|\bassumed (?:activity durations|review times)\b'
    r'|\bhistories (?:are )?generated conditional\b'
    r'|\bcompleted_modeled_evaluation\b'
    r'|\b(?:fictional company|fictional research program|in-universe research|'
    r'internal[- ]team (?:simulation|exercise))\b'
    r'|\b(?:human_review_measured|product_runtime_executed|time_model_seconds|'
    r'generated_review_detection_probability)\b', re.I
)
MAX_ARCHIVE_MEMBER = 32 * 1024 * 1024
MAX_ARCHIVE_TOTAL = 128 * 1024 * 1024


def private_path(name: str) -> bool:
    path = name.replace('\\', '/').lstrip('/')
    return path.startswith(PRIVATE_PREFIXES) or PurePosixPath(path).name == PRIVATE_SOURCE


def excluded(name: str, patterns: list[str]) -> bool:
    """Handle the project's directory/glob rules, including ordered negations."""
    parts = PurePosixPath(name).parts
    if any(p in AUTO_IGNORED or p.startswith('.') for p in parts):
        return True
    if PurePosixPath(name).name in AUTO_IGNORED_FILES:
        return True
    ignored = False
    for raw in patterns:
        if not raw or raw.startswith('#'):
            continue
        negate = raw.startswith('!')
        pattern = raw[1:] if negate else raw
        anchored = pattern.startswith('/')
        pattern = pattern.lstrip('/')
        if pattern.endswith('/'):
            directory = pattern.rstrip('/')
            match = name == directory or name.startswith(directory + '/')
            if not anchored:
                match = match or ('/' + directory + '/') in ('/' + name)
        else:
            match = fnmatch.fnmatchcase(name, pattern)
            if '/' not in pattern and not anchored:
                match = match or fnmatch.fnmatchcase(PurePosixPath(name).name, pattern)
        if match:
            ignored = not negate
    return ignored


def private_link(target: str, source: str) -> bool:
    target = html.unescape(unquote(unquote(target))).replace('\\', '/')
    url = urlsplit(target)
    if url.scheme or url.netloc:
        host = url.hostname or ''
        if host in ('github.com', 'raw.githubusercontent.com'):
            if not url.path.startswith('/amloktech/docs/'):
                return False
        elif host != 'docs.amlok.io':
            return False
        path = url.path
    else:
        path = url.path
        if not path.startswith('/'):
            path = str(PurePosixPath(source).parent / path)
    return bool(re.search(r'(?:^|/)(?:implementation|artifacts)(?:/|$)', path))


def issue(file: str, rule: str, data: bytes, position: int = 0) -> dict:
    return {'file': file, 'line': data[:position].count(b'\n') + 1, 'rule': rule}


def content_issues(name: str, data: bytes, authoring: bool = False) -> list[dict]:
    findings = [issue(name, 'private-cohort-identifier', data, m.start())
                for m in COHORT_ID.finditer(data)]
    try:
        source = data.decode('utf-8')
    except UnicodeDecodeError:
        return findings
    for match in LINKS.finditer(source):
        target = match.group(1) or match.group(2) or match.group(0)
        if private_link(target, name):
            position = len(source[:match.start()].encode())
            findings.append(issue(name, 'link-to-private-working-files', data, position))
    member_name = name.rsplit('!', 1)[-1]
    page_or_snippet = member_name.endswith('.mdx') or member_name.startswith('snippets/')
    authoring_matches = {}
    for pattern, enabled in ((GLOBAL_AUTHORING, page_or_snippet), (AUTHORING, authoring)):
        if not enabled:
            continue
        for match in pattern.finditer(source):
            authoring_matches[(match.start(), match.end())] = match
    for match in authoring_matches.values():
        position = len(source[:match.start()].encode())
        findings.append(issue(name, 'internal-authoring-context', data, position))
    return findings


def archive_issues(name: str, data: bytes) -> tuple[list[dict], int]:
    findings, count = [], 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = [m for m in archive.infolist() if not m.is_dir()]
        if sum(m.file_size for m in members) > MAX_ARCHIVE_TOTAL:
            return [issue(name, 'archive-exceeds-inspection-limit', data)], 0
        for member in members:
            member_name = member.filename.replace('\\', '/')
            label = name + '!' + member_name
            if private_path(member_name):
                findings.append(issue(label, 'private-record-in-public-archive', b''))
            if member.file_size > MAX_ARCHIVE_MEMBER:
                findings.append(issue(label, 'archive-member-exceeds-inspection-limit', b''))
                continue
            payload = archive.read(member)
            count += 1
            study_source = member_name.startswith(('research/', 'whitepapers/', 'snippets/'))
            findings.extend(content_issues(label, payload, authoring=study_source))
            if member_name.endswith('.zip'):
                findings.append(issue(label, 'nested-archive-requires-review', b''))
    return findings, count


def authoring_scope(files: set[str]) -> set[str]:
    scope = {name for name in files if name.startswith(('research/', 'whitepapers/'))
             and name.endswith('.mdx')}
    queue = list(scope)
    while queue:
        name = queue.pop()
        for match in IMPORT.finditer((ROOT / name).read_text()):
            value = match.group(1)
            if value.startswith('/'):
                target = value.lstrip('/')
            elif value.startswith('.'):
                target = str((ROOT / name).parent.joinpath(value).resolve().relative_to(ROOT))
            else:
                continue
            candidates = [target] if PurePosixPath(target).suffix else [target + s for s in ('.jsx', '.tsx', '.js', '.mdx')]
            for target in candidates:
                if target.startswith('snippets/') and target in files and target not in scope:
                    scope.add(target)
                    queue.append(target)
    return scope


def scan() -> dict:
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    tracked = {name for name in names if name and (ROOT / name).is_file()}
    patterns = (ROOT / '.mintignore').read_text().splitlines()
    public = {name for name in tracked if not excluded(name, patterns)}
    scope = authoring_scope(public)
    findings = [issue(name, 'private-record-tracked-in-public-repository', b'')
                for name in sorted(tracked) if private_path(name)]
    archive_members = 0
    for name in sorted(public):
        data = (ROOT / name).read_bytes()
        findings.extend(content_issues(name, data, name in scope))
        if name.endswith('.zip'):
            try:
                extra, count = archive_issues(name, data)
                findings.extend(extra)
                archive_members += count
            except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
                findings.append({'file': name, 'line': 1, 'rule': 'unreadable-public-archive', 'error': str(exc)})
    return {'passed': not findings, 'tracked_files': len(tracked),
            'publishable_files': len(public), 'research_authoring_files': len(scope),
            'archive_members_checked': archive_members,
            'rules': dict(Counter(f['rule'] for f in findings)), 'findings': findings}


class BoundaryTests(unittest.TestCase):
    def test_private_case_directory_is_blocked(self):
        self.assertTrue(private_path(PRIVATE_PREFIXES[0] + 'workflow/cases.jsonl'))
        self.assertTrue(private_path(PRIVATE_PREFIXES[1] + 'answers/release-manifest.json'))

    def test_original_source_is_blocked_even_if_renested(self):
        self.assertTrue(private_path('downloads/' + PRIVATE_SOURCE))
        self.assertFalse(private_path('research/resources/cohort-evaluations.mdx'))

    def test_mintlify_exclusion_does_not_override_private_git_check(self):
        name = PRIVATE_PREFIXES[0] + 'cohort.jsonl'
        self.assertTrue(excluded(name, ['/implementation/']))
        self.assertTrue(private_path(name))

    def test_directory_and_draft_exclusions(self):
        patterns = ['/data/', '/scripts/', 'artifacts/', '*.draft.mdx']
        for name in ('data/result.json', 'scripts/a.py', 'x/artifacts/a.json', 'research/a.draft.mdx'):
            self.assertTrue(excluded(name, patterns))
        self.assertFalse(excluded('research/datasets.mdx', patterns))

    def test_real_cohort_identifiers_are_blocked(self):
        for value in ('ASM_C_000123', 'ENT_C_001122'):
            self.assertEqual(content_issues('downloads/rows.json', value.encode())[0]['rule'], 'private-cohort-identifier')
        self.assertFalse(content_issues('downloads/schema.json', b'ASM_C_ and borrower_example'))

    def test_private_relative_and_repo_links_are_blocked(self):
        for target in ('/implementation/research/report.md', '../artifacts/report.json',
                       '/%69mplementation/report.json',
                       'https://raw.githubusercontent.com/amloktech/docs/main/artifacts/result.json'):
            self.assertTrue(private_link(target, 'research/index.mdx'), target)
        self.assertFalse(private_link('https://example.org/artifacts/paper.pdf', 'research/index.mdx'))

    def test_link_encodings_and_source_forms(self):
        for text in ('[report](/implementation/report.md)', 'href="/artifacts/a.json"',
                     '{"url": "/implementation/report.md"}',
                     'https://github.com/amloktech/docs/blob/main/implementation/report.md'):
            self.assertEqual(len(content_issues('research/a.mdx', text.encode())), 1)

    def test_authoring_context_is_restricted_to_study_scope(self):
        for text in ('generated case records', 'assumed activity durations',
                     'histories are generated conditional on labels', 'completed_modeled_evaluation'):
            self.assertTrue(content_issues('research/a.mdx', text.encode(), authoring=True))
        self.assertFalse(content_issues('api-reference/a.mdx', b'The API returns generated records.'))

    def test_future_console_page_and_snippet_cannot_leak_authoring_context(self):
        examples = {
            'console/demo.mdx': b'These are generated case records with assumed review times.',
            'overview/example.mdx': b'Internal planning estimates for a fictional company.',
            'snippets/demo.jsx': b'<p>Internal scenario estimates for an internal-team exercise.</p>',
        }
        for path, text in examples.items():
            with self.subTest(path=path):
                self.assertTrue(content_issues(path, text))

    def test_legitimate_customer_and_model_language_passes(self):
        text = (b'Sandbox payments are simulated. Example values are synthetic. '
                b'Synthetic identity fraud and generated adversarial attack documents. '
                b'Modeled cash flow uses assumed interest rates. '
                b'Bootstrap intervals condition on fixed assumptions. '
                b'The analyst reviews an economic simulation and financial scenarios.')
        self.assertFalse(content_issues('research/a.mdx', text, authoring=True))

    def test_private_rows_cannot_hide_inside_public_zip(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            archive.writestr('downloads/rows.jsonl', '{"id":"ENT_C_000123"}')
            archive.writestr(PRIVATE_PREFIXES[0] + 'case.json', '{}')
        findings, count = archive_issues('downloads/example.zip', stream.getvalue())
        self.assertEqual(count, 2)
        self.assertEqual({f['rule'] for f in findings},
                         {'private-cohort-identifier', 'private-record-in-public-archive'})

    def test_archived_research_prose_keeps_same_authoring_boundary(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as archive:
            archive.writestr('research/result.mdx', 'generated case records')
            archive.writestr('api-reference/example.mdx', 'Sandbox funds are simulated.')
        findings, count = archive_issues('downloads/example.zip', stream.getvalue())
        self.assertEqual(count, 2)
        self.assertEqual([f['rule'] for f in findings], ['internal-authoring-context'])

    def test_line_numbers_and_non_ascii_text(self):
        result = content_issues('research/a.mdx', 'Français\nMéthodes: generated case records'.encode(), True)
        self.assertEqual(result[0]['line'], 2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true', help='Run boundary and allowed-language counterexamples.')
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(BoundaryTests)
        result = unittest.TextTestRunner(verbosity=1).run(suite)
        return not result.wasSuccessful()
    report = scan()
    print(json.dumps(report, indent=2))
    return not report['passed']


if __name__ == '__main__':
    sys.exit(main())
