// Generates src/types/finaudit.ts from public/data/schema.json so the
// TypeScript types can never drift from the published JSON Schema.
//
// Usage: node scripts/generate-types.mjs [--check]
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { compile } from 'json-schema-to-typescript';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const schemaPath = resolve(root, 'public/data/schema.json');
const outPath = resolve(root, 'src/types/finaudit.ts');

const schema = JSON.parse(readFileSync(schemaPath, 'utf8'));
const output = await compile(schema, 'FinAuditDataFile', {
  additionalProperties: false,
  bannerComment:
    '// Generated from public/data/schema.json by scripts/generate-types.mjs.\n// Do not edit by hand: change the schema and run `npm run gen:types`.',
  style: { singleQuote: true, printWidth: 100 },
  unreachableDefinitions: true,
});

if (process.argv.includes('--check')) {
  if (readFileSync(outPath, 'utf8') !== output) {
    console.error('src/types/finaudit.ts is out of date. Run `npm run gen:types`.');
    process.exit(1);
  }
  console.log('src/types/finaudit.ts matches public/data/schema.json');
} else {
  writeFileSync(outPath, output);
  console.log('wrote src/types/finaudit.ts');
}
