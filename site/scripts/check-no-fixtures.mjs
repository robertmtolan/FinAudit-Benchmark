#!/usr/bin/env node
/**
 * Strict Zero-Dummy-Data Production Deploy Guard for FinAudit-Benchmark.
 *
 * Fails non-zero if results.json or traces.json contains any fixture flags,
 * illustrative status, or fictional placeholder names so dummy data can NEVER
 * accidentally ship to https://finaudit.roberttolan.com.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const dataDir = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.resolve(__dirname, "..", "public", "data");

const resultsPath = path.join(dataDir, "results.json");
const tracesPath = path.join(dataDir, "traces.json");
const withdrawalPath = path.join(dataDir, "withdrawal.json");
let hasWithdrawal = false;
if (fs.existsSync(withdrawalPath)) { try { hasWithdrawal = JSON.parse(fs.readFileSync(withdrawalPath, "utf-8")).kind === "finaudit.withdrawal"; } catch {} }

const FORBIDDEN_PATTERNS = [
  /\bfictional\b/i,
  /\billustrative\b/i,
  /not a real model/i,
  /\bcrestline\b/i,
  /\bvellum\b/i,
  /\basterion\b/i,
  /\bfolio\b/i,
  /\bhalden ridge\b/i,
  /\bzzhr\b/i,
  /fixture-/i,
];

const errors = [];

for (const [label, filePath] of [
  ["results.json", resultsPath],
  ["traces.json", tracesPath],
]) {
  if (!fs.existsSync(filePath)) {
    errors.push(label + ": file missing at " + filePath);
    continue;
  }
  const raw = fs.readFileSync(filePath, "utf-8");
  const doc = JSON.parse(raw);

  if (doc.dataset_status !== "live") {
    errors.push(label + ': dataset_status must be "live", got "' + doc.dataset_status + '"');
  }

  if (label === "results.json") {
    if (!Array.isArray(doc.models) || (doc.models.length === 0 && !hasWithdrawal)) {
      errors.push("results.json: models array must be non-empty for live deploy");
    } else {
      for (const m of doc.models) {
        if (m.is_fixture === true) {
          errors.push('results.json: model "' + m.model_id + '" has is_fixture: true');
        }
      }
    }
  }

  if (label === "traces.json") {
    if (!Array.isArray(doc.traces) || (doc.traces.length === 0 && !hasWithdrawal)) {
      errors.push("traces.json: traces array must be non-empty for live deploy");
    } else {
      for (const t of doc.traces) {
        if (t.is_fixture === true) {
          errors.push('traces.json: trace "' + t.trace_id + '" has is_fixture: true');
        }
        if (t.filing && t.filing.is_fixture === true) {
          errors.push('traces.json: trace "' + t.trace_id + '" filing has is_fixture: true');
        }
      }
    }
  }

  for (const rx of FORBIDDEN_PATTERNS) {
    const match = raw.match(rx);
    if (match) {
      errors.push(label + ': contains forbidden fixture/placeholder token "' + match[0] + '"');
    }
  }
}

if (errors.length > 0) {
  console.error("PRODUCTION DEPLOY BLOCKED — Dummy/fixture data detected in " + dataDir + ":");
  for (const e of errors) console.error("  - " + e);
  console.error("\nReplace fixtures with genuine measured runs via finaudit run / inspect eval finaudit, before deploying.");
  process.exit(1);
}

console.log("ZERO-FIXTURE GUARD OK — All models, traces, and filings are verified live data (" + dataDir + ")");
