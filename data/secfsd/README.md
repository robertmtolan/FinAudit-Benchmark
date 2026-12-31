# Pinned SEC Financial Statement Data Set subset

These files are the filing-level rows behind `text_plus_secfsd` and `secfsd_only`. They are not model results.

The rows come from the [SEC Financial Statement Data Sets](https://www.sec.gov/dera/data/financial-statement-data-sets.html), read with [secfsdstools](https://github.com/HansjoergW/sec-fincancial-statement-data-set) 2.4.3 by Hansjoerg Wingeier (Apache-2.0). The library keeps the link among `num.txt`, `pre.txt` and `sub.txt` for one accession, including the `segments` column and company-specific tags. CompanyFacts drops that link. These data sets are the face financial statements. They are not the Financial Statement and Notes Data Sets.

## Why a subset

A full `secfsdstools` update downloads every quarter back to 2009, several gigabytes. The nine quarters that can cover this corpus are about 800 MB of zip files. The benchmark only needs the 91 accessions in `tasks/twin_pairs/admitted_v1_100.json`, so the committed pin is those rows: `facts.jsonl.gz` (42,168 facts) and `submissions.jsonl` (69 filings). The query tool is pure Python over that pin. CI does not install secfsdstools.

`manifest.json` records each source zip's URL, byte length, SHA-256, HTTP `Last-Modified` date and the time this subset was built (`built_at`). The subset's own SHA-256 is in the same file. Cached zips stay under `.cache/secfsd/zips/` and are gitignored.

## What is missing

69 of 91 accessions are in the pin. 22 are not.

- 16 are dated in 2026 Q4. The SEC page used for this pin lists quarters through 2026 Q3 (last reviewed September 30, 2026), so there is no `2026q4.zip`.
- 6 earlier filings, all Form 10-K/A, do not appear in `sub.txt` of the quarters that were searched, including the following quarter where one is published. Their accessions were not replaced.

`2025q1` was downloaded and searched and contributed no rows. It stays in the manifest so the search is reproducible.

## Rebuild

```bash
pip install -e ".[secfsd]"
python tools/build_secfsd_subset.py
python tools/audit_secfsd_coverage.py
```

The build extra is optional. `secfsdstools` 2.4.3 declares `numpy<2`; the zip reader used here also imported on NumPy 2.6. The runtime tool does not import the library.
