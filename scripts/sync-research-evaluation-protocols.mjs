#!/usr/bin/env node
/**
 * Generate agent-visible MDX tables from the same immutable protocol data used by JSX.
 * No dependencies. Run from any directory:
 *   node scripts/sync-research-evaluation-protocols.mjs
 *   node scripts/sync-research-evaluation-protocols.mjs --check
 *   node scripts/sync-research-evaluation-protocols.mjs --self-test
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const canonicalPath = path.join(root, 'snippets/research-evaluation-protocols.jsx');
const expectedKinds = ['adaptive', 'agents', 'applicant', 'causal', 'investigation', 'monitoring', 'transfer'];
const invocationPattern = /<EvaluationProtocol\b([^<>]*?)\/>/g;
const snapshotPattern = /(?:\r?\n){2}\{\/\* BEGIN EVALUATION PROTOCOL SNAPSHOT ([a-z]+) \*\/\}\r?\n<Visibility for="agents">[\s\S]*?\r?\n<\/Visibility>\r?\n\{\/\* END EVALUATION PROTOCOL SNAPSHOT \1 \*\/\}/g;

function deepFreeze(value) {
  if (value && typeof value === 'object') {
    Object.values(value).forEach(deepFreeze);
    Object.freeze(value);
  }
  return value;
}

function canonicalProtocols(source) {
  const boundary = source.indexOf('export function EvaluationProtocol');
  if (boundary < 0) throw new Error('Canonical JSX export boundary is missing');
  const declaration = source.slice(0, boundary).trim();
  if (!/^const protocols = \{[\s\S]*\};$/.test(declaration)) {
    throw new Error('Expected a standalone const protocols object before the JSX export');
  }
  // Evaluate only the repository-owned static object, not JSX or imported modules.
  // JSON transport removes the VM realm/prototypes before validation and freezing.
  const serialized = vm.runInNewContext(`${declaration}\nJSON.stringify(protocols)`, Object.create(null), {
    timeout: 1000,
    filename: canonicalPath,
  });
  const protocols = JSON.parse(serialized);
  assert.deepEqual(Object.keys(protocols).sort(), expectedKinds);
  for (const [kind, protocol] of Object.entries(protocols)) {
    assert.deepEqual(Object.keys(protocol).sort(), ['intro', 'rows', 'title'], kind);
    assert.equal(typeof protocol.title, 'string', kind);
    assert.equal(typeof protocol.intro, 'string', kind);
    assert.ok(Array.isArray(protocol.rows) && protocol.rows.length, kind);
    for (const row of protocol.rows) {
      assert.ok(Array.isArray(row) && row.length === 2 && row.every(cell => typeof cell === 'string'), kind);
    }
  }
  return deepFreeze(protocols);
}

function mdxText(text) {
  return text.replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;').replaceAll('>', '&gt;')
    .replaceAll('{', '&#123;').replaceAll('}', '&#125;')
    .replaceAll('|', '&#124;').replace(/\r?\n/g, ' ');
}

function snapshot(kind, protocol) {
  const rows = protocol.rows.map(([label, definition]) => `| ${mdxText(label)} | ${mdxText(definition)} |`);
  return [
    `{/* BEGIN EVALUATION PROTOCOL SNAPSHOT ${kind} */}`,
    '<Visibility for="agents">',
    '',
    `### ${mdxText(protocol.title)}`,
    '',
    mdxText(protocol.intro),
    '',
    '| Element | Normative definition |',
    '| --- | --- |',
    ...rows,
    '',
    '</Visibility>',
    `{/* END EVALUATION PROTOCOL SNAPSHOT ${kind} */}`,
  ].join('\n');
}

function updatePage(source, protocols, filename = '<test>') {
  const stripped = source.replace(snapshotPattern, '');
  if (/BEGIN EVALUATION PROTOCOL SNAPSHOT|END EVALUATION PROTOCOL SNAPSHOT/.test(stripped)) {
    throw new Error(`${filename}: malformed or mismatched generated protocol block`);
  }
  let count = 0;
  const text = stripped.replace(invocationPattern, (invocation, attributes) => {
    const match = attributes.match(/^\s+kind=(['"])([a-z]+)\1\s*$/);
    if (!match || !protocols[match[2]]) throw new Error(`${filename}: unknown protocol or unsupported attributes: ${attributes}`);
    count += 1;
    return `${invocation}\n\n${snapshot(match[2], protocols[match[2]])}`;
  });
  return { text, count };
}

function mdxFiles(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name)).flatMap(entry => {
    const target = path.join(directory, entry.name);
    if (entry.isDirectory()) return mdxFiles(target);
    return entry.isFile() && entry.name.endsWith('.mdx') ? [target] : [];
  });
}

function runSelfTests(protocols) {
  const original = '<EvaluationProtocol kind="unknown" />';
  assert.throws(() => updatePage(original, protocols), /unknown protocol/);
  assert.throws(() => updatePage('{/* BEGIN EVALUATION PROTOCOL SNAPSHOT causal */}', protocols), /malformed/);
  assert.equal(mdxText('a | b < c {d} & e'), 'a &#124; b &lt; c &#123;d&#125; &amp; e');
  const all = expectedKinds.map(kind => `<EvaluationProtocol kind="${kind}" />`).join('\n\n');
  const generated = updatePage(all, protocols);
  assert.equal(generated.count, 7);
  assert.equal((generated.text.match(/<Visibility for="agents">/g) || []).length, 7);
  assert.equal(updatePage(generated.text, protocols).text, generated.text);
  assert.ok(Object.isFrozen(protocols) && Object.isFrozen(protocols.causal.rows[0]));
  assert.match(generated.text, /subtracting each recovery\/action cost once/);
  assert.match(generated.text, /0 &lt; e_i &lt; 1/);
  console.log('Protocol snapshot self-tests passed: all seven kinds, immutability, escaping, idempotency, unknown kind, malformed block.');
}

const args = new Set(process.argv.slice(2));
for (const argument of args) {
  if (!['--check', '--self-test', '--write'].includes(argument)) throw new Error(`Unknown argument: ${argument}`);
}
if (args.has('--check') && args.has('--write')) throw new Error('Choose either --check or --write');
const canonicalSource = fs.readFileSync(canonicalPath, 'utf8');
const protocols = canonicalProtocols(canonicalSource);
if (args.has('--self-test')) {
  runSelfTests(protocols);
} else {
  const plans = [];
  let invocationCount = 0;
  let protocolPageCount = 0;
  for (const filename of ['research', 'whitepapers'].flatMap(dir => mdxFiles(path.join(root, dir)))) {
    const original = fs.readFileSync(filename, 'utf8');
    if (!original.includes('EvaluationProtocol') && !original.includes('EVALUATION PROTOCOL SNAPSHOT')) continue;
    const updated = updatePage(original, protocols, filename);
    invocationCount += updated.count;
    protocolPageCount += Number(updated.count > 0);
    if (original !== updated.text) plans.push({ filename, original, updated: updated.text });
  }
  // All snapshots in this run use one immutable version, and concurrent edits are never overwritten.
  assert.equal(fs.readFileSync(canonicalPath, 'utf8'), canonicalSource, 'Canonical protocols changed during generation');
  for (const plan of plans) {
    assert.equal(fs.readFileSync(plan.filename, 'utf8'), plan.original, `Page changed during generation: ${plan.filename}`);
  }
  if (args.has('--check')) {
    if (plans.length) {
      console.error(`Out-of-date evaluation snapshots in ${plans.length} page(s):\n${plans.map(plan => path.relative(root, plan.filename)).join('\n')}`);
      process.exitCode = 1;
    } else {
      console.log(`All ${invocationCount} evaluation snapshots across ${protocolPageCount} pages match the canonical seven protocols.`);
    }
  } else {
    for (const plan of plans) fs.writeFileSync(plan.filename, plan.updated);
    console.log(`Synchronized ${invocationCount} evaluation snapshots across ${protocolPageCount} pages; updated ${plans.length} page(s).`);
  }
}
