"""Compliant SEC EDGAR HTTP client, token-bucket rate limiter, immutable cache, and pinner."""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx

from edgar_pipeline.models import (
    FilingManifest,
    accession_nodash,
    normalize_accession,
    normalize_cik,
)

SEC_DATA_BASE = "https://data.sec.gov"
SEC_ARCHIVES_BASE = "https://www.sec.gov/Archives/edgar/data"
SEC_MAX_ALLOWED_RPS = 8.0
RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})

_CONTACT_RE = re.compile(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|https?://\S+|\S+\.\S+)")
_GENERIC_AGENTS = frozenset(
    {"python", "python-requests", "httpx", "urllib", "curl", "wget", "mozilla/5.0"}
)


class SecComplianceError(ValueError):
    """Raised when SEC EDGAR compliance rules (User-Agent or rate ceiling) are violated."""


class IntegrityError(RuntimeError):
    """Raised when a pinned filing's SHA-256 hash does not match its manifest.json."""


class FilingNotFoundError(LookupError):
    """Raised when a requested SEC filing cannot be located in company submissions."""


def sha256_bytes(data: bytes) -> str:
    """Return lowercase hexadecimal SHA-256 digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Stream-compute SHA-256 digest of a file on disk."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk_size)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def validate_user_agent(user_agent: str | None) -> str:
    """Validate SEC-compliant User-Agent header ('OrganizationName contact@domain.com')."""
    if not user_agent or not user_agent.strip():
        raise SecComplianceError(
            "SEC EDGAR requires a descriptive User-Agent header with contact info. "
            "Set SEC_EDGAR_USER_AGENT='FinAudit-Benchmark your@email.com' "
            "or pass user_agent explicitly."
        )
    cleaned = user_agent.strip()
    if cleaned.lower() in _GENERIC_AGENTS:
        raise SecComplianceError(
            f"Generic User-Agent {cleaned!r} is rejected by SEC EDGAR. "
            "Include application name and contact email/domain."
        )
    if not _CONTACT_RE.search(cleaned):
        raise SecComplianceError(
            f"User-Agent {cleaned!r} must include contact info (email or domain) "
            "per SEC EDGAR fair access policy."
        )
    return cleaned


class TokenBucketRateLimiter:
    """Thread-safe token bucket enforcing SEC EDGAR's <= 8 requests/second limit."""

    def __init__(
        self,
        rate: float = SEC_MAX_ALLOWED_RPS,
        capacity: float | None = None,
        clock: Callable[[], float] | None = None,
        sleeper: Callable[[float], None] | None = None,
    ) -> None:
        if rate <= 0 or rate > SEC_MAX_ALLOWED_RPS:
            raise SecComplianceError(
                f"Rate must be in (0, {SEC_MAX_ALLOWED_RPS}] req/sec; got {rate}."
            )
        self.rate = float(rate)
        self.capacity = float(capacity if capacity is not None else min(rate, SEC_MAX_ALLOWED_RPS))
        if self.capacity <= 0 or self.capacity > SEC_MAX_ALLOWED_RPS:
            raise SecComplianceError(
                f"Bucket capacity must be in (0, {SEC_MAX_ALLOWED_RPS}]; got {self.capacity}."
            )
        self._clock = clock or time.monotonic
        self._sleeper = sleeper or time.sleep
        self._lock = threading.Lock()
        self._tokens = self.capacity
        self._last_refill = self._clock()

    def _refill_locked(self, now: float) -> None:
        elapsed = max(0.0, now - self._last_refill)
        if elapsed > 0:
            self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
            self._last_refill = now

    def acquire(self, tokens: float = 1.0) -> float:
        """Consume `tokens`, blocking if necessary. Returns total seconds waited."""
        if tokens <= 0 or tokens > self.capacity:
            raise ValueError(f"Requested tokens ({tokens}) must be in (0, {self.capacity}].")

        total_waited = 0.0
        while True:
            with self._lock:
                now = self._clock()
                self._refill_locked(now)
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return total_waited
                deficit = tokens - self._tokens
                wait_time = deficit / self.rate
            self._sleeper(wait_time)
            total_waited += wait_time


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    """Atomically write bytes via a sibling temporary file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}.{threading.get_ident()}")
    try:
        tmp_path.write_bytes(data)
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _write_deterministic_json(path: Path, payload: Any) -> bytes:
    """Write canonical sorted-key UTF-8 JSON atomically and return encoded bytes."""
    encoded = (json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    _atomic_write_bytes(path, encoded)
    return encoded


class SecEdgarClient:
    """Production SEC EDGAR client with rate limiting, retries, and immutable SHA-256 pinning."""

    def __init__(
        self,
        user_agent: str | None = None,
        data_dir: str | Path = Path("data/filings"),
        rate_limit_rps: float = SEC_MAX_ALLOWED_RPS,
        max_retries: int = 5,
        backoff_base: float = 0.5,
        backoff_max: float = 30.0,
        timeout: float = 30.0,
        rate_limiter: TokenBucketRateLimiter | None = None,
        http_client: httpx.Client | None = None,
        transport: httpx.BaseTransport | None = None,
        sleeper: Callable[[float], None] | None = None,
        cache_dir: str | Path | None = None,
        cache_ttl_seconds: float | None = 86400,
    ) -> None:
        resolved_ua = user_agent or os.environ.get("SEC_EDGAR_USER_AGENT")
        self.user_agent = validate_user_agent(resolved_ua)
        self.data_dir = Path(data_dir)
        self.cache_dir = Path(cache_dir) if cache_dir is not None else self.data_dir
        if cache_ttl_seconds is not None and (not math.isfinite(cache_ttl_seconds) or cache_ttl_seconds < 0):
            raise ValueError("cache_ttl_seconds must be finite and nonnegative or None")
        self.cache_ttl_seconds = cache_ttl_seconds
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self.timeout = timeout
        self._sleeper = sleeper or time.sleep
        self.rate_limiter = rate_limiter or TokenBucketRateLimiter(
            rate=rate_limit_rps,
            capacity=min(rate_limit_rps, SEC_MAX_ALLOWED_RPS),
            sleeper=self._sleeper,
        )

        self._owns_client = http_client is None
        if http_client is not None:
            self._client = http_client
        else:
            self._client = httpx.Client(
                timeout=timeout,
                follow_redirects=True,
                transport=transport,
                headers={
                    "User-Agent": self.user_agent,
                    "Accept-Encoding": "gzip, deflate",
                },
            )

    def __enter__(self) -> "SecEdgarClient":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _compute_backoff(self, attempt: int, retry_after: str | None = None) -> float:
        if retry_after:
            try:
                parsed = float(retry_after.strip())
                if parsed >= 0:
                    return min(self.backoff_max, parsed)
            except ValueError:
                pass
        base = min(self.backoff_max, self.backoff_base * (2 ** attempt))
        jitter = random.uniform(0.0, base * 0.25)
        return base + jitter

    def _get_bytes(self, url: str, accept: str = "*/*") -> bytes:
        """Perform rate-limited HTTP GET with exponential backoff on transient/429 responses."""
        headers = {
            "User-Agent": self.user_agent,
            "Accept": accept,
            "Accept-Encoding": "gzip, deflate",
        }
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            self.rate_limiter.acquire(1.0)
            try:
                resp = self._client.get(url, headers=headers)
            except httpx.TransportError as exc:
                last_exc = exc
                if attempt >= self.max_retries:
                    raise
                self._sleeper(self._compute_backoff(attempt))
                continue

            if resp.status_code in RETRYABLE_STATUS_CODES:
                last_exc = httpx.HTTPStatusError(
                    f"SEC EDGAR returned retryable HTTP {resp.status_code} for {url}",
                    request=resp.request,
                    response=resp,
                )
                if attempt >= self.max_retries:
                    raise last_exc
                delay = self._compute_backoff(attempt, resp.headers.get("Retry-After"))
                self._sleeper(delay)
                continue

            resp.raise_for_status()
            return resp.content

        assert last_exc is not None
        raise last_exc

    def filing_dir(self, cik: str | int, accession_number: str) -> Path:
        """Return immutable cache directory: data/filings/<cik10>/<accession>/."""
        return self.data_dir / normalize_cik(cik) / normalize_accession(accession_number)

    def _cached_json(self, url: str, path: Path, use_cache: bool) -> tuple[dict[str, Any], bytes]:
        """Cache mutable indexes only. None keeps entries indefinitely; bypass refreshes them."""
        ttl = self.cache_ttl_seconds
        if use_cache and ttl != 0:
            try:
                if ttl is None or time.time() - path.stat().st_mtime < ttl:
                    raw = path.read_bytes()
                    data = json.loads(raw)
                    if isinstance(data, dict):
                        return data, raw
            except (FileNotFoundError, UnicodeDecodeError, json.JSONDecodeError):
                pass

        raw = self._get_bytes(url, accept="application/json")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError(f"Expected a JSON object from {url}")
        _atomic_write_bytes(path, raw)
        return data, raw

    def fetch_submissions(self, cik: str | int, use_cache: bool = True) -> dict[str, Any]:
        """Fetch SEC submissions JSON (`CIK{cik:010d}.json`) for a company."""
        return self._submissions(normalize_cik(cik), use_cache)[0]

    def _submissions(self, cik10: str, use_cache: bool) -> tuple[dict[str, Any], bytes]:
        return self._cached_json(
            f"{SEC_DATA_BASE}/submissions/CIK{cik10}.json",
            self.cache_dir / cik10 / "submissions.json",
            use_cache,
        )

    def _companyfacts(self, cik10: str, use_cache: bool) -> tuple[dict[str, Any], bytes]:
        return self._cached_json(
            f"{SEC_DATA_BASE}/api/xbrl/companyfacts/CIK{cik10}.json",
            self.cache_dir / cik10 / "companyfacts.json",
            use_cache,
        )

    def fetch_companyfacts(self, cik: str | int, use_cache: bool = True) -> dict[str, Any]:
        """Fetch SEC XBRL companyfacts JSON (`api/xbrl/companyfacts/CIK{cik:010d}.json`)."""
        return self._companyfacts(normalize_cik(cik), use_cache)[0]

    @staticmethod
    def _iter_submission_rows(recent: dict[str, list[Any]]) -> list[dict[str, Any]]:
        accessions = recent.get("accessionNumber", [])
        rows: list[dict[str, Any]] = []
        for idx, acc in enumerate(accessions):
            rows.append(
                {
                    "accessionNumber": acc,
                    "form": recent.get("form", [None] * len(accessions))[idx],
                    "filingDate": recent.get("filingDate", [None] * len(accessions))[idx],
                    "reportDate": recent.get("reportDate", [None] * len(accessions))[idx],
                    "primaryDocument": recent.get("primaryDocument", [None] * len(accessions))[idx],
                    "primaryDocDescription": (
                        recent.get("primaryDocDescription", [None] * len(accessions))[idx]
                        if "primaryDocDescription" in recent
                        else None
                    ),
                }
            )
        return rows

    def find_filing_metadata(
        self,
        cik: str | int,
        form_type: str | None = "10-K",
        accession_number: str | None = None,
        year_min: int | None = None,
        year_max: int | None = None,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Locate filing metadata from SEC submissions JSON by accession or latest form."""
        meta, _ = self._lookup_filing(
            normalize_cik(cik), form_type, accession_number, year_min, year_max, use_cache
        )
        return meta

    def _lookup_filing(
        self, cik10: str, form_type: str | None, accession_number: str | None,
        year_min: int | None, year_max: int | None, use_cache: bool,
    ) -> tuple[dict[str, Any], bytes]:
        # Retain the exact index bytes used for lookup, even if another client refreshes the cache.
        submissions, raw = self._submissions(cik10, use_cache)
        target_acc = normalize_accession(accession_number) if accession_number else None
        tickers = submissions.get("tickers") or []
        default_ticker = tickers[0] if tickers else None
        company_name = submissions.get("name")

        filings_block = submissions.get("filings", {})
        candidate_tables: list[dict[str, list[Any]]] = []
        if "recent" in filings_block and isinstance(filings_block["recent"], dict):
            candidate_tables.append(filings_block["recent"])

        def _search_rows(table: dict[str, list[Any]]) -> dict[str, Any] | None:
            for row in self._iter_submission_rows(table):
                row_acc_raw = row.get("accessionNumber")
                if not row_acc_raw:
                    continue
                try:
                    row_acc = normalize_accession(row_acc_raw)
                except ValueError:
                    continue
                if target_acc:
                    if row_acc == target_acc:
                        return {
                            **row,
                            "accessionNumber": row_acc,
                            "cik": cik10,
                            "ticker": default_ticker,
                            "company_name": company_name,
                        }
                    continue

                row_form = (row.get("form") or "").strip().upper()
                if form_type and row_form != form_type.strip().upper():
                    continue

                fdate = row.get("filingDate") or ""
                if (year_min is not None or year_max is not None) and len(fdate) >= 4:
                    try:
                        fyear = int(fdate[:4])
                    except ValueError:
                        continue
                    if year_min is not None and fyear < year_min:
                        continue
                    if year_max is not None and fyear > year_max:
                        continue

                if row.get("primaryDocument"):
                    return {
                        **row,
                        "accessionNumber": row_acc,
                        "cik": cik10,
                        "ticker": default_ticker,
                        "company_name": company_name,
                    }
            return None

        for table in candidate_tables:
            found = _search_rows(table)
            if found:
                return found, raw

        # Search historical filing index files if listed by SEC submissions JSON.
        for extra_file in filings_block.get("files", []):
            fname = extra_file.get("name")
            if not fname:
                continue
            extra_url = f"{SEC_DATA_BASE}/submissions/{fname}"
            key = sha256_bytes(extra_url.encode("utf-8"))
            extra_table, _ = self._cached_json(
                extra_url, self.cache_dir / cik10 / f"history-{key}.json", use_cache
            )
            found = _search_rows(extra_table)
            if found:
                return found, raw

        raise FilingNotFoundError(
            f"No filing found for CIK {cik10} "
            f"(accession={accession_number}, form={form_type}, years={year_min}-{year_max})."
        )

    def pin_filing(
        self,
        cik: str | int,
        accession_number: str | None = None,
        form_type: str | None = "10-K",
        year_min: int | None = None,
        year_max: int | None = None,
        include_companyfacts: bool = True,
        ticker: str | None = None,
        use_submissions_cache: bool = True,
    ) -> FilingManifest:
        """Fetch, cache immutably, hash (SHA-256), and pin a filing with manifest.json."""
        if accession_number and use_submissions_cache:
            pinned = self.filing_dir(cik, accession_number)
            if (pinned / "manifest.json").exists():
                return self.verify_manifest(pinned)

        meta, submissions_bytes = self._lookup_filing(
            normalize_cik(cik), form_type, accession_number, year_min, year_max, use_submissions_cache
        )
        cik10 = meta["cik"]
        acc = meta["accessionNumber"]
        primary_doc = meta["primaryDocument"]
        target_dir = self.filing_dir(cik10, acc)
        manifest_path = target_dir / "manifest.json"

        # Immutable cache hit: verify integrity and never silently overwrite.
        if manifest_path.exists():
            return self.verify_manifest(target_dir)

        target_dir.mkdir(parents=True, exist_ok=True)
        cik_int = int(cik10)
        acc_compact = accession_nodash(acc)
        source_url = f"{SEC_ARCHIVES_BASE}/{cik_int}/{acc_compact}/{primary_doc}"

        raw_doc = self._get_bytes(source_url, accept="text/html,application/xhtml+xml,text/plain,*/*")
        doc_sha = sha256_bytes(raw_doc)
        doc_path = target_dir / Path(primary_doc).name
        _atomic_write_bytes(doc_path, raw_doc)

        companyfacts_sha: str | None = None
        if include_companyfacts:
            _, cf_bytes = self._companyfacts(cik10, use_cache=True)
            companyfacts_sha = sha256_bytes(cf_bytes)
            _atomic_write_bytes(target_dir / "companyfacts.json", cf_bytes)

        fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest = FilingManifest(
            cik=cik10,
            ticker=(ticker or meta.get("ticker")),
            company_name=meta.get("company_name"),
            form_type=meta["form"],
            filing_date=meta["filingDate"],
            report_date=meta.get("reportDate") or None,
            accession_number=acc,
            primary_document=Path(primary_doc).name,
            source_url=source_url,
            sha256=doc_sha,
            byte_length=len(raw_doc),
            fetched_at_utc=fetched_at,
            companyfacts_sha256=companyfacts_sha,
            submissions_sha256=sha256_bytes(submissions_bytes),
        )
        _write_deterministic_json(manifest_path, manifest.model_dump())
        return manifest

    @staticmethod
    def verify_manifest(filing_dir: str | Path) -> FilingManifest:
        """Verify manifest.json and recompute SHA-256 of pinned raw filing artifacts."""
        fdir = Path(filing_dir)
        manifest_path = fdir / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(f"Missing manifest.json in {fdir}")

        manifest = FilingManifest.model_validate(
            json.loads(manifest_path.read_text(encoding="utf-8"))
        )
        doc_path = fdir / manifest.primary_document
        if not doc_path.exists():
            raise IntegrityError(
                f"Pinned primary document missing: {doc_path} "
                f"(expected sha256={manifest.sha256})"
            )

        actual_bytes = doc_path.read_bytes()
        actual_sha = sha256_bytes(actual_bytes)
        if actual_sha != manifest.sha256:
            raise IntegrityError(
                f"SHA-256 mismatch for {doc_path}: "
                f"expected {manifest.sha256}, computed {actual_sha}"
            )
        if len(actual_bytes) != manifest.byte_length:
            raise IntegrityError(
                f"Byte length mismatch for {doc_path}: "
                f"expected {manifest.byte_length}, got {len(actual_bytes)}"
            )

        if manifest.companyfacts_sha256 is not None:
            cf_path = fdir / "companyfacts.json"
            if not cf_path.exists():
                raise IntegrityError(
                    f"Pinned companyfacts.json missing in {fdir} "
                    f"(expected sha256={manifest.companyfacts_sha256})"
                )
            actual_cf_sha = sha256_file(cf_path)
            if actual_cf_sha != manifest.companyfacts_sha256:
                raise IntegrityError(
                    f"SHA-256 mismatch for {cf_path}: "
                    f"expected {manifest.companyfacts_sha256}, computed {actual_cf_sha}"
                )

        return manifest
