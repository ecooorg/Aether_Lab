#!/usr/bin/env node
/**
 * Checks that AGENTS.md and every other file published from ecooorg/Aether match AETHER_SYNC_LOCK.json.
 * Dependency-free; published unchanged to every mirror. Do not edit a mirror copy.
 */
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';

const file = process.argv[2] || 'AGENTS.md';
const root = dirname(file);
const problems = [];
const sha256 = (value) => createHash('sha256').update(value).digest('hex');
const text = readFileSync(file, 'utf8').replace(/\r\n/g, '\n');

let lock = null;
try {
  lock = JSON.parse(readFileSync(join(root, 'AETHER_SYNC_LOCK.json'), 'utf8'));
} catch (error) {
  problems.push(`AETHER_SYNC_LOCK.json is missing or invalid: ${error.message}`);
}

if (lock) {
  if (lock.schema !== 'aether.sync-lock/1' || !lock.files?.['AGENTS.md']) problems.push('unsupported or incomplete lock');
  for (const [path, digest] of Object.entries(lock.files || {})) {
    const target = join(root, path);
    if (!existsSync(target)) problems.push(`${path}: published file is missing`);
    else if (sha256(readFileSync(target, 'utf8').replace(/\r\n/g, '\n')) !== digest) problems.push(`${path}: differs from the published canon`);
  }
  const { version, sha256: coreDigest } = lock.shared_core || {};
  const begin = `<!-- BEGIN SHARED CORE ${version} -->`;
  const end = `<!-- END SHARED CORE ${version} -->`;
  const b = text.indexOf(begin);
  const e = text.indexOf(end);
  if (b < 0 || e < b) problems.push(`missing or misordered markers ${begin} ... ${end}`);
  else {
    if (sha256(`${text.slice(b, e + end.length)}\n`) !== coreDigest) problems.push(`Shared Core differs from canonical ${version}`);
    if (text.split(begin).length !== 2) problems.push('Shared Core appears more than once');
    if (!/^## Project rules\b/m.test(text.slice(e))) problems.push('"## Project rules" section must follow the Shared Core');
    if (!/^\*\*Start here\.\*\*/m.test(text.slice(0, b))) problems.push('"Start here" paragraph must precede the Shared Core');
  }
}

const aiStart = text.indexOf('## AI-only development and documentation contract');
const aiEnd = text.indexOf('\n## Project rules', aiStart);
if (aiStart < 0 || aiEnd <= aiStart) problems.push('AI-only contract is missing or misplaced');
else if (lock && sha256(`${text.slice(aiStart, aiEnd).trimEnd()}\n`) !== lock.ai_only_contract?.sha256) problems.push('AI-only contract differs from canon');

if (!/^# AGENTS\.md — /.test(text.split('\n')[0] || '')) problems.push('first line must be "# AGENTS.md — <repository>"');
if (!/Rule 0 \(binding\)/.test(text)) problems.push('Rule 0 header is missing');
if (text.split('## AI-only development and documentation contract').length !== 2) problems.push('AI-only contract must appear exactly once');

if (problems.length) {
  console.error(`${file}: ${problems.length} problem(s)`);
  for (const problem of problems) console.error(` - ${problem}`);
  process.exit(1);
}
console.log(`${file}: ${Object.keys(lock.files).length} published files match Aether ${lock.canonical_revision.slice(0, 12)}`);
