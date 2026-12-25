# FinAudit-Benchmark weekly release desk

Post-launch operating specification, not an enabled scheduler. Robert Tolan is
the sole approver. Output is a release metrics ledger and at most one draft
packet per week. No automated posting, outreach, PR creation or paid inference.

## Schedule, budget and recovery

- Every Monday at 16:00 UTC (`0 16 * * 1`), one worker, 15-minute timeout.
  Key the job by ISO week and repository revision. Lock by week; a retry resumes
  the same packet. Manual recovery is allowed, not a second weekly campaign.
- Start at the last successful per-source UTC cursor minus 24 hours, ending at
  scheduled time. Initially look back seven days. Use conditional requests,
  pagination, cached responses and canonical IDs. Advance a cursor only after
  all pages and evidence are stored. Duplicates in the overlap are expected.
- Default: local scripts, free public APIs, at most 100 HTTP requests total,
  one request per second per host or slower if required. Identify the SEC client
  with name and contact. Respect terms, quotas and `Retry-After`; retry transient
  errors twice within budget. Stop on access denial. Mark unavailable sources
  `unknown` and preserve their previous observations, never substitute zero.
- No paid services or inference by default. A separate signed-off run request
  must specify model revisions, task IDs, route, maximum tokens, rate source,
  total USD ceiling and expiration. Reject unknown rates or estimates above
  that ceiling. Include extraction, retries and fallback in the bound.

## Weekly inputs and decisions

1. **Frontier launch watch.** Read a maintained allowlist of official provider
   release notes, model catalogs and pricing pages. Diff stable IDs, revisions,
   access and billing against the last snapshot. Save the dated primary link
   and exact claim. Exclude rumors, alias-only changes and inaccessible previews.
   Queue at most one reproducible new revision for a human budget decision.
2. **Filing hooks.** Resolve the watchlist from verified pilot CIKs plus any
   explicitly approved issuers. Query `https://data.sec.gov/submissions/CIK<10-digit-CIK>.json`.
   Join recent-array fields by row index. Flag 10-K, 10-K/A, 10-Q/A and 8-K
   Item 4.02. Match prior periods by CIK and report date, not filing date.
   An amendment is not proof of restatement. Require explicit issuer disclosure
   or documented comparative changes and human review before using that word.
   Link the accession, exact note and prior document. Rank non-reliance notices
   first, then changed comparatives, then new annual reports. Propose at most one
   new pin; never overwrite a prior task or digest. A filing is not a model result.
3. **Evidence refresh.** Collect the signals below into the private store, then
   nominate one independently verifiable development. Prefer a replicated result
   over an adoption event, and either over a launch without a measured run.
4. **Draft decision.** If there is no new substantiated fact, store `no_change`
   and stop. Otherwise run local asset generation on the reviewed revision.
   Require `npm run verify` and `npm run build:prod` in `site/` before making a
   result card approvable. On missing runs retain `[PENDING_VERIFIED_RUN]` in
   internal fields only; the public draft says “Pending first verified live model
   runs”. A failed gate blocks result release. Never backfill a score.

## Release metrics ledger: collection is not certification

Use a private, backed-up SQLite database with append-only observations and
content-addressed evidence files. Store only public, necessary material permitted
by the source. Do not place private evidence or personal details in site artifacts.

| Source | Automatic observation | Verification and interpretation |
| --- | --- | --- |
| GitHub | `gh api repos/robertmtolan/FinAudit-Benchmark` for `stargazers_count` and `forks_count`; page through `/forks` for identities | Save timestamped snapshots. Compute changes only between successful observations. Stars are interest; a fork alone is not use. |
| Hugging Face | Dataset API `/api/datasets/robertmtolan/FinAudit-Benchmark`: `downloads`, revision and retrieval date | Preserve the reported rolling window. Never sum weekly snapshots or imply unique researchers. |
| arXiv / SSRN | Once published, resolve versioned IDs, DOI and title to an OpenAlex work; query `works?filter=cites:<work-id>` and check Semantic Scholar citation edges when indexed | Verify the actual bibliography or in-text reference. Deduplicate preprint, journal and repository versions by DOI, then title and authors. Unindexed work is unknown. |
| Press and newsletters | Query approved public RSS/search feeds for the exact benchmark title, paper title, canonical domain and repository URL | Capture canonical article, outlet, author, publication date and relevant quotation. Group syndication; separate author posts from independent coverage. |
| Lab and registry PRs | Use `gh search prs` with exact title or repository URL against an approved list of lab and registry repositories. Fetch matching PR metadata and changed files with `gh pr view` | Record external author/organization, review, merge URL, revision and the lines showing use. Distinguish proposed, listed, integrated and independently reproduced. |

Each observation records `week`, `observed_at_utc`, `source`, `source_id`,
`canonical_url`, `published_at`, `kind`, `work_id`, `author_or_org`, `relation`,
`value`, `unit`, `window`, `excerpt`, `evidence_sha256`, `snapshot_path`,
`review_state`, `reviewer`, `reviewed_at`, `supersedes` and `notes`. Enforce
uniqueness on `(week, source, source_id, kind, evidence_sha256)`. Store corrections
as new observations. Keep raw counters separate from deduplicated events.
Group mirrored evidence under one `work_id`. Mark self-authored, affiliated,
independent or unknown; only human-confirmed independent events qualify for
the third-party export. Export a dated CSV index plus linked evidence and hash
manifest. This documents provenance, not eligibility or a legal conclusion.

## One-click approval, manual delivery

Render a private card showing the exact X thread, LinkedIn text, Show HN title,
URL and comment, PNG preview, source links, source revision, evidence checksums,
run IDs, sample counts, caveats, cost and gate status. Flag stale inputs and
show a diff from the last approved packet. Give Robert three controls:

- **Approve draft**: one authenticated click records the approver, UTC time and
  SHA-256 of the exact text, image, revision and evidence list. Enable local
  copy/download only. No publish endpoint, outbound webhook or social credentials.
- **Edit**: create a new draft, clear prior approval, rerun checks and show the diff.
- **Reject**: archive with reason. No reminders or retries that send messages.

Expire unreviewed cards after seven days. Invalidate approval on any content,
source or gate change. The author must separately open the destination and
post manually, check each platform's rules and avoid repeat launch submissions.
Only a manually supplied public permalink changes `approved` to `published`.
Keep the permalink as first-party evidence, never as independent coverage.
