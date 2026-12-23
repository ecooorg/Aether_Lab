#!/usr/bin/env node
/**
 * Checks that AGENTS.md carries the unchanged Shared Core and AI-only contract.
 * Dependency-free; the same file is used in every ecooorg mirror repository.
 * Both hashes may change only with explicit Owner approval and must be updated in every mirror in one delivery.
 */
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

const CORE_VERSION = 'v8';
const CORE_SHA256 = '2a26cd3db0203d626d01411fb70c38fec1587cde5fc4af7deb93ed9e0fd2be36';
const AI_ONLY_SHA256 = 'c0e9e00d08744df478a743ad8b00c38b90d779240decc31e253b5bb9ebcd5172';

const file = process.argv[2] || 'AGENTS.md';
const text = readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
const problems = [];

const begin = `<!-- BEGIN SHARED CORE ${CORE_VERSION} -->`;
const end = `<!-- END SHARED CORE ${CORE_VERSION} -->`;
const b = text.indexOf(begin);
const e = text.indexOf(end);
if (b < 0 || e < 0 || e < b) {
  problems.push(`missing or misordered markers ${begin} ... ${end}`);
} else {
  const block = text.slice(b, e + end.length) + '\n';
  const sha = createHash('sha256').update(block).digest('hex');
  if (sha !== CORE_SHA256) problems.push(`Shared Core differs from canonical ${CORE_VERSION} (sha256 ${sha}, expected ${CORE_SHA256})`);
  if (text.split(begin).length !== 2) problems.push('Shared Core appears more than once');
}

const aiHeading = '## AI-only development and documentation contract';
const aiStart = text.indexOf(aiHeading);
const aiEnd = text.indexOf('\n## Project rules', aiStart);
if (aiStart < 0 || aiEnd <= aiStart) {
  problems.push('AI-only development and documentation contract is missing or misplaced');
} else {
  const aiBlock = text.slice(aiStart, aiEnd).trimEnd() + '\n';
  const aiSha = createHash('sha256').update(aiBlock).digest('hex');
  if (aiSha !== AI_ONLY_SHA256) problems.push(`AI-only contract differs from canonical (sha256 ${aiSha}, expected ${AI_ONLY_SHA256})`);
  if (text.split(aiHeading).length !== 2) problems.push('AI-only contract appears more than once');
}

if (!/^# AGENTS\.md — /m.test(text.split('\n')[0] || '')) problems.push('first line must be "# AGENTS.md — <repository>"');
if (!/Rule 0 \(binding\)/.test(text)) problems.push('Rule 0 header is missing');
if (b >= 0 && !/^## Project rules\b/m.test(text.slice(e))) problems.push('"## Project rules" section must follow the Shared Core');
if (b >= 0 && !/^\*\*Start here\.\*\*/m.test(text.slice(0, b))) problems.push('"Start here" paragraph must precede the Shared Core');

if (problems.length) {
  console.error(`${file}: ${problems.length} problem(s)`);
  for (const p of problems) console.error(` - ${p}`);
  process.exit(1);
}
console.log(`${file}: Shared Core ${CORE_VERSION} and AI-only contract intact`);
