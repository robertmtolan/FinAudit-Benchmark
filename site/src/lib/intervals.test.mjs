// Run with: node --test intervals.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  EXISTENCE_EVIDENCE_BELOW,
  binomialCdf,
  describeRate,
  exactUpperBound,
  existenceStatement,
  inverseNormal,
  isExistenceEvidence,
  requiredTrialsForZeroFailures,
  wilsonInterval,
  zeroFailureUpperBound,
} from "./intervals.mjs";

const vectors = JSON.parse(readFileSync(new URL("./intervals.vectors.json", import.meta.url), "utf8"));

function close(actual, expected, tolerance, label) {
  assert.ok(Math.abs(actual - expected) <= tolerance, `${label}: ${actual} differs from ${expected}`);
}

test("the inverse normal agrees with the Python reference", () => {
  for (const { p, z } of vectors.inverse_normal) close(inverseNormal(p), z, 1e-12 * Math.max(1, Math.abs(z)), `p=${p}`);
  assert.throws(() => inverseNormal(0), RangeError);
  assert.throws(() => inverseNormal(1), RangeError);
});

test("Wilson intervals and exact upper bounds agree with the Python reference", () => {
  assert.ok(vectors.rates.length >= 40);
  for (const { k, n, wilson, exact_upper: upper } of vectors.rates) {
    const [low, high] = wilsonInterval(k, n, vectors.conf);
    close(low, wilson[0], 1e-12, `wilson low ${k}/${n}`);
    close(high, wilson[1], 1e-12, `wilson high ${k}/${n}`);
    close(exactUpperBound(k, n, vectors.conf), upper, 1e-9, `exact upper ${k}/${n}`);
  }
});

test("the zero-failure bound and the trials it implies agree with the Python reference", () => {
  for (const { n, bound } of vectors.zero_failure_upper) close(zeroFailureUpperBound(n, vectors.conf), bound, 1e-15, `n=${n}`);
  for (const { p_max: pMax, n } of vectors.required_trials) assert.equal(requiredTrialsForZeroFailures(pMax, vectors.conf), n);
  assert.throws(() => requiredTrialsForZeroFailures(1), RangeError);
});

test("with no failure seen, the exact bound is the zero-failure bound", () => {
  for (const n of [1, 6, 30, 72]) close(exactUpperBound(0, n), zeroFailureUpperBound(n), 1e-12, `n=${n}`);
});

test("six clean tasks bound the rate near 39 percent, not at zero", () => {
  close(zeroFailureUpperBound(6), 0.3930, 5e-5, "0/6");
  close(zeroFailureUpperBound(30), 0.0950, 5e-5, "0/30");
  close(zeroFailureUpperBound(72), 0.0408, 5e-5, "0/72");
  const [low, high] = wilsonInterval(1, 6);
  close(low, 0.0301, 5e-5, "1/6 low");
  close(high, 0.5635, 5e-5, "1/6 high");
});

test("the binomial distribution function has the right edges", () => {
  assert.equal(binomialCdf(-1, 6, 0.2), 0);
  assert.equal(binomialCdf(6, 6, 0.2), 1);
  assert.equal(binomialCdf(2, 6, 0), 1);
  assert.equal(binomialCdf(2, 6, 1), 0);
  close(binomialCdf(0, 6, 0.5), 1 / 64, 1e-15, "P(X=0)");
  close(binomialCdf(3, 6, 0.5), 42 / 64, 1e-14, "P(X<=3)");
});

test("counts are checked", () => {
  assert.throws(() => wilsonInterval(7, 6), RangeError);
  assert.throws(() => exactUpperBound(-1, 6), RangeError);
  assert.throws(() => describeRate(0.5, 6), TypeError);
  assert.deepEqual(wilsonInterval(0, 0), [0, 1]);
  assert.equal(exactUpperBound(0, 0), 1);
});

test("a cell shows the count, and its detail never reads as a rate of zero", () => {
  const none = describeRate(0, 6);
  assert.equal(none.label, "0 / 6");
  assert.equal(none.detail, "none observed in 6; the rate could still be as high as 39.3% (95% bound)");
  assert.equal(none.rate, 0);
  close(none.upper, 0.39304, 1e-5, "upper");

  const one = describeRate(1, 6);
  assert.equal(one.label, "1 / 6");
  assert.equal(one.detail, "16.7%; 95% interval 3.0% to 56.4%");

  const empty = describeRate(0, 0);
  assert.equal(empty.label, "n/a");
  assert.equal(empty.rate, null);
});

test("fewer than thirty tasks is existence evidence, and the table says so", () => {
  assert.equal(EXISTENCE_EVIDENCE_BELOW, 30);
  assert.equal(isExistenceEvidence(29), true);
  assert.equal(isExistenceEvidence(30), false);
  assert.equal(existenceStatement(30), null);
  assert.equal(existenceStatement(72), null);
  assert.equal(
    existenceStatement(6),
    "Existence evidence only: 6 tasks. A model with no failure here could still fail on up to 39.3% of tasks of this kind (95% bound). " +
      "With fewer than 30 tasks this table does not rank models.",
  );
  assert.match(existenceStatement(1), /^Existence evidence only: 1 task\. /);
});
