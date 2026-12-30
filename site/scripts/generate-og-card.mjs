import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { deflateSync, inflateSync } from 'node:zlib';
import { publicDir, releaseData } from './release-data.mjs';

// Fails on draft or inconsistent release data before anything is written.
releaseData();
const step2 = JSON.parse(readFileSync(resolve(publicDir, 'data/step2_twin_pairs.json'), 'utf8'));
assert.equal(step2.kind, 'finaudit.step2_twin_pairs');
const { corpus, xbrl_availability_audit: audit } = step2;
assert(corpus && audit, 'step2_twin_pairs.json needs corpus and xbrl_availability_audit');
const pairs = corpus.n_pairs;
const models = step2.models.filter((m) => m.is_fixture === false).length;
const inCompanyFacts = audit.in_companyfacts;
const width = 1200;
const height = 630;
const summary = `${pairs} SEC twin pairs from ${corpus.n_unique_ciks} issuers. ${models} models ranked. ${inCompanyFacts} of ${audit.n_answerable} answers in SEC CompanyFacts.`;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <title>FinAudit-Benchmark by Robert Tolan</title>
  <desc>${summary}</desc>
  <rect width="1200" height="630" fill="#FFFFFF"/>
  <path d="M58 165H1142M58 169H1142M58 456H1142M58 535H1142" stroke="#111" stroke-width="2"/>
  <g text-anchor="middle" fill="#111" font-family="Georgia,serif" font-weight="bold">
    <text x="600" y="118" font-size="88">FinAudit-Benchmark</text>
    <text x="600" y="284" font-size="90">How often does AI</text>
    <text x="600" y="382" font-size="88"><tspan fill="#B11A2B" font-style="italic">fail silently</tspan> on filings?</text>
  </g>
  <path d="M381 480V510M731 480V510" stroke="#aaa" stroke-width="2"/>
  <g text-anchor="middle" fill="#111" font-family="monospace" font-size="24" font-weight="bold">
    <text x="219" y="504">${pairs} SEC TWIN PAIRS</text>
    <text x="555" y="504">${models} MODELS RANKED</text>
    <text x="936" y="504" fill="#B11A2B">${inCompanyFacts} ANSWERS IN COMPANYFACTS</text>
  </g>
  <g font-family="Arial,sans-serif" font-size="29" fill="#111">
    <text x="58" y="592">By <tspan font-weight="bold">Robert Tolan</tspan></text>
    <text x="1142" y="592" text-anchor="end" fill="#155582">finaudit.roberttolan.com</text>
  </g>
</svg>
`;

// The original typeset artwork is bundled as unfiltered RGB8 scanlines with
// one IDAT. Its last 40px hold black digits (x = d * 20) and red digits (x = 200 + d * 20),
// never exported. The band labels are baked into the artwork; numbers are stamped.
// No OS fonts, browser, image libraries or network access are needed.
const art = readFileSync(new URL('./og-artwork.png', import.meta.url));
const stride = 1 + width * 3;
assert.equal(art.toString('ascii', 37, 41), 'IDAT');
const rows = inflateSync(art.subarray(41, 41 + art.readUInt32BE(33)));
assert.equal(rows.length, stride * (height + 40));
for (let i = 0; i < rows.length; i += stride) assert.equal(rows[i], 0);

function stamp(sourceX, x, w) {
  for (let i = 0; i < 40; i++) {
    const src = (height + i) * stride + 1 + sourceX * 3;
    rows.copy(rows, (475 + i) * stride + 1 + x * 3, src, src + w * 3);
  }
}

function number(value, right, maxDigits, sprite = 0) {
  const digits = String(value);
  assert(Number.isInteger(value) && value >= 0, 'Card counts must be non-negative integers');
  assert(digits.length <= maxDigits, 'Widen the card count column before publishing');
  for (const [i, digit] of [...digits].entries()) {
    stamp(sprite + Number(digit) * 20, right - (digits.length - i) * 18, 20);
  }
}
number(pairs, 129, 3);
number(models, 463, 3);
number(inCompanyFacts, 772, 2, 200);

function chunk(name, data) {
  const out = Buffer.alloc(12 + data.length);
  out.writeUInt32BE(data.length);
  out.write(name, 4, 'ascii');
  data.copy(out, 8);
  // Node 20 lacks zlib.crc32. PNG checksums cover the chunk type and payload.
  let crc = 0xffffffff;
  for (const byte of out.subarray(4, -4)) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  out.writeUInt32BE(~crc >>> 0, out.length - 4);
  return out;
}

const header = Buffer.alloc(13);
header.writeUInt32BE(width);
header.writeUInt32BE(height, 4);
header[8] = 8;
header[9] = 2;
const png = Buffer.concat([
  Buffer.from('89504e470d0a1a0a', 'hex'),
  chunk('IHDR', header),
  chunk('IDAT', deflateSync(rows.subarray(0, height * stride), { level: 9 })),
  chunk('IEND', Buffer.alloc(0)),
]);
writeFileSync(resolve(publicDir, 'og-card.svg'), svg);
writeFileSync(resolve(publicDir, 'og-card.png'), png);
console.log(`OG card ${width}x${height}: ${summary}`);
