#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../..');
const distDir = resolve(process.argv[2] ?? resolve(here, '../dist'));
const tool = resolve(root, 'tools/check_public_hygiene.py');

const candidates = process.platform === 'win32' ? ['python', 'python3'] : ['python3', 'python'];
let res = null;
for (const cmd of candidates) {
  const attempt = spawnSync(cmd, [tool, '--root', distDir, '--public'], { encoding: 'utf8' });
  if (!attempt.error && attempt.status !== 9009) {
    res = attempt;
    break;
  }
}
if (!res) {
  console.error('Failed to execute check_public_hygiene.py with python3 or python');
  process.exit(1);
}
if (res.stdout) process.stdout.write(res.stdout);
if (res.stderr) process.stderr.write(res.stderr);

const lines = (res.stdout || '').split(/\r?\n/).filter(Boolean);
const restricted = lines.filter((line) => line.includes('restricted term'));
if (restricted.length > 0) {
  console.error(`DEPLOY BLOCKED: ${restricted.length} restricted term finding(s) in ${distDir}`);
  process.exit(1);
}
console.log(`HYGIENE GATE OK: 0 restricted term findings in ${distDir}`);
