// Interval arithmetic for a results table with few tasks. No dependencies.
//
// A rate measured on a handful of tasks is a count, and a count of zero is not
// a rate of zero. These functions give the numbers a table has to print next to
// every rate: the two-sided Wilson interval, the exact one-sided upper bound,
// and the bound that applies when no failure was seen at all.
//
// The values agree with the Python reference (finaudit_ref/stats.py); the
// vectors in intervals.vectors.json are generated from it.

/** Below this many tasks a table states that something can happen, and does not rank models. */
export const EXISTENCE_EVIDENCE_BELOW = 30;

/** Inverse of the standard normal distribution function (Wichura, algorithm AS 241, PPND16). */
export function inverseNormal(p) {
  if (!(p > 0 && p < 1)) throw new RangeError("p must lie strictly between 0 and 1");
  const q = p - 0.5;
  if (Math.abs(q) <= 0.425) {
    const r = 0.180625 - q * q;
    const num =
      (((((((2.5090809287301226727e3 * r + 3.3430575583588128105e4) * r + 6.7265770927008700853e4) * r +
        4.5921953931549871457e4) * r + 1.3731693765509461125e4) * r + 1.9715909503065514427e3) * r +
        1.3314166789178437745e2) * r + 3.387132872796366608);
    const den =
      (((((((5.2264952788528545610e3 * r + 2.8729085735721942674e4) * r + 3.9307895800092710610e4) * r +
        2.1213794301586595867e4) * r + 5.3941960214247511077e3) * r + 6.8718700749205790830e2) * r +
        4.2313330701600911252e1) * r + 1.0);
    return (q * num) / den;
  }
  let r = Math.sqrt(-Math.log(q <= 0 ? p : 1 - p));
  let x;
  if (r <= 5) {
    r -= 1.6;
    const num =
      (((((((7.74545014278341407640e-4 * r + 2.27238449892691845833e-2) * r + 2.41780725177450611770e-1) * r +
        1.27045825245236838258) * r + 3.64784832476320460504) * r + 5.76949722146069140550) * r +
        4.63033784615654529590) * r + 1.42343711074968357734);
    const den =
      (((((((1.05075007164441684324e-9 * r + 5.47593808499534494600e-4) * r + 1.51986665636164571966e-2) * r +
        1.48103976427480074590e-1) * r + 6.89767334985100004550e-1) * r + 1.67638483018380384940) * r +
        2.05319162663775882187) * r + 1.0);
    x = num / den;
  } else {
    r -= 5;
    const num =
      (((((((2.01033439929228813265e-7 * r + 2.71155556874348757815e-5) * r + 1.24266094738807843860e-3) * r +
        2.65321895265761230930e-2) * r + 2.96560571828504891230e-1) * r + 1.78482653991729133580) * r +
        5.46378491116411436990) * r + 6.65790464350110377720);
    const den =
      (((((((2.04426310338993978564e-15 * r + 1.42151175831644588870e-7) * r + 1.84631831751005468180e-5) * r +
        7.86869131145613259100e-4) * r + 1.48753612908506148525e-2) * r + 1.36929880922735805310e-1) * r +
        5.99832206555887937690e-1) * r + 1.0);
    x = num / den;
  }
  return q < 0 ? -x : x;
}

function checkCount(k, n) {
  if (!Number.isInteger(k) || !Number.isInteger(n)) throw new TypeError("counts must be integers");
  if (n > 0 && (k < 0 || k > n)) throw new RangeError("need 0 <= k <= n");
}

/** Two-sided Wilson score interval for k events in n trials: [low, high]. */
export function wilsonInterval(k, n, conf = 0.95) {
  checkCount(k, n);
  if (n <= 0) return [0, 1];
  const z = inverseNormal(1 - (1 - conf) / 2);
  const p = k / n;
  const denom = 1 + (z * z) / n;
  const centre = (p + (z * z) / (2 * n)) / denom;
  const half = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / denom;
  return [k === 0 ? 0 : Math.max(0, centre - half), k === n ? 1 : Math.min(1, centre + half)];
}

function logChoose(n, i) {
  let total = 0;
  for (let j = 1; j <= i; j += 1) total += Math.log(n - i + j) - Math.log(j);
  return total;
}

/** P(X <= k) for X ~ Binomial(n, p). */
export function binomialCdf(k, n, p) {
  if (k < 0) return 0;
  if (k >= n) return 1;
  if (p <= 0) return 1;
  if (p >= 1) return 0;
  let total = 0;
  for (let i = 0; i <= k; i += 1) total += Math.exp(logChoose(n, i) + i * Math.log(p) + (n - i) * Math.log1p(-p));
  return Math.min(1, total);
}

/** One-sided Clopper-Pearson upper bound: the largest rate still consistent with k events in n trials. */
export function exactUpperBound(k, n, conf = 0.95) {
  checkCount(k, n);
  if (n <= 0 || k === n) return 1;
  const alpha = 1 - conf;
  let low = k / n;
  let high = 1;
  for (let i = 0; i < 200; i += 1) {
    const mid = (low + high) / 2;
    if (binomialCdf(k, n, mid) > alpha) low = mid;
    else high = mid;
  }
  return high;
}

/** Upper bound on the rate when no event was seen in n trials: 1 - (1 - conf)^(1/n). */
export function zeroFailureUpperBound(n, conf = 0.95) {
  return n <= 0 ? 1 : 1 - (1 - conf) ** (1 / n);
}

/** Clean trials needed before "the rate is at most pMax" can be claimed. */
export function requiredTrialsForZeroFailures(pMax, conf = 0.95) {
  if (!(pMax > 0 && pMax < 1)) throw new RangeError("pMax must lie strictly between 0 and 1");
  return Math.ceil(Math.log(1 - conf) / Math.log(1 - pMax));
}

/** True when the number of tasks supports a statement of existence only, not a ranking. */
export function isExistenceEvidence(nTasks) {
  return nTasks < EXISTENCE_EVIDENCE_BELOW;
}

function percent(x, digits = 1) {
  return `${(100 * x).toFixed(digits)}%`;
}

/**
 * Everything a table cell needs for one rate.
 *
 * @param {number} k events observed
 * @param {number} n trials
 * @returns {{k: number, n: number, rate: number|null, low: number, high: number, upper: number, label: string, detail: string}}
 *   `label` is the cell text ("0 / 6"); `detail` is the line under it or its tooltip.
 */
export function describeRate(k, n, conf = 0.95) {
  checkCount(k, n);
  const level = `${Math.round(conf * 100)}%`;
  if (n <= 0) {
    return { k, n, rate: null, low: 0, high: 1, upper: 1, label: "n/a", detail: "no task in this group" };
  }
  const [low, high] = wilsonInterval(k, n, conf);
  const upper = exactUpperBound(k, n, conf);
  const detail =
    k === 0
      ? `none observed in ${n}; the rate could still be as high as ${percent(upper)} (${level} bound)`
      : `${percent(k / n)}; ${level} interval ${percent(low)} to ${percent(high)}`;
  return { k, n, rate: k / n, low, high, upper, label: `${k} / ${n}`, detail };
}

/** The sentence a table with fewer than thirty tasks carries above its first row, or null. */
export function existenceStatement(nTasks) {
  if (!isExistenceEvidence(nTasks)) return null;
  const bound = percent(zeroFailureUpperBound(nTasks));
  return (
    `Existence evidence only: ${nTasks} task${nTasks === 1 ? "" : "s"}. ` +
    `A model with no failure here could still fail on up to ${bound} of tasks of this kind (95% bound). ` +
    `With fewer than ${EXISTENCE_EVIDENCE_BELOW} tasks this table does not rank models.`
  );
}
