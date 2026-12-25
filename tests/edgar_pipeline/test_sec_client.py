"""Unit tests for SEC EDGAR client, rate limiter, backoff, caching, and SHA-256 pinning."""

from __future__ import annotations

import json
import os
from pathlib import Path

import httpx
import pytest

from edgar_pipeline.sec_client import (
    FilingNotFoundError,
    IntegrityError,
    SecComplianceError,
    SecEdgarClient,
    TokenBucketRateLimiter,
    sha256_bytes,
    validate_user_agent,
)
from conftest import (
    SAMPLE_10K_HTML,
    SAMPLE_ACCESSION,
    SAMPLE_CIK,
    SAMPLE_PRIMARY_DOC,
    build_sample_companyfacts,
    build_sample_submissions,
)


def test_user_agent_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SEC_EDGAR_USER_AGENT", raising=False)
    with pytest.raises(SecComplianceError):
        validate_user_agent(None)
    with pytest.raises(SecComplianceError):
        validate_user_agent("python-requests")
    with pytest.raises(SecComplianceError):
        validate_user_agent("FinAudit-BenchmarkNoContact")

    ua = validate_user_agent("FinAudit-Benchmark/1.0 (robert@finaudit.org)")
    assert ua == "FinAudit-Benchmark/1.0 (robert@finaudit.org)"

    monkeypatch.setenv("SEC_EDGAR_USER_AGENT", "FinAudit-Benchmark/1.0 (env@finaudit.org)")
    with SecEdgarClient() as client:
        assert client.user_agent == "FinAudit-Benchmark/1.0 (env@finaudit.org)"


def test_token_bucket_rate_limiter_enforces_sec_limit() -> None:
    # Must reject rates > 8 req/sec or <= 0.
    with pytest.raises(SecComplianceError):
        TokenBucketRateLimiter(rate=9.0)
    with pytest.raises(SecComplianceError):
        TokenBucketRateLimiter(rate=0.0)
    with pytest.raises(SecComplianceError):
        TokenBucketRateLimiter(rate=8.0, capacity=12.0)

    # Virtual clock deterministic throttling test at 8 req/sec, capacity 4.
    now = [100.0]
    sleeps: list[float] = []

    def fake_clock() -> float:
        return now[0]

    def fake_sleep(dt: float) -> None:
        sleeps.append(dt)
        now[0] += dt

    limiter = TokenBucketRateLimiter(rate=8.0, capacity=4.0, clock=fake_clock, sleeper=fake_sleep)
    # First 4 tokens come out immediately with 0 wait.
    for _ in range(4):
        assert limiter.acquire(1.0) == 0.0
    assert sleeps == []

    # Next 8 requests must wait 0.125s each (1 / 8.0 req/sec).
    for _ in range(8):
        waited = limiter.acquire(1.0)
        assert waited == pytest.approx(0.125, abs=1e-9)

    total_elapsed = now[0] - 100.0
    assert total_elapsed == pytest.approx(1.0, abs=1e-9)
    # 12 requests with burst 4 took 1.0s after burst -> steady state == 8.0 req/sec.
    assert len(sleeps) == 8


def test_sec_client_retries_429_and_503_with_backoff(tmp_path: Path) -> None:
    calls = {"count": 0}
    sleeps: list[float] = []
    submissions_bytes = json.dumps(build_sample_submissions()).encode("utf-8")

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        assert "FinAudit-Benchmark/1.0" in request.headers["User-Agent"]
        if calls["count"] == 1:
            return httpx.Response(429, headers={"Retry-After": "0.25"})
        if calls["count"] == 2:
            return httpx.Response(503)
        return httpx.Response(200, content=submissions_bytes)

    transport = httpx.MockTransport(handler)
    limiter = TokenBucketRateLimiter(
        rate=8.0, capacity=8.0, clock=lambda: 0.0, sleeper=lambda _: None
    )
    with SecEdgarClient(
        user_agent="FinAudit-Benchmark/1.0 (test@finaudit.org)",
        data_dir=tmp_path / "filings",
        rate_limiter=limiter,
        transport=transport,
        sleeper=sleeps.append,
        backoff_base=0.1,
    ) as client:
        data = client.fetch_submissions(SAMPLE_CIK)

    assert data["name"] == "ACME INDUSTRIAL HOLDINGS, INC."
    assert calls["count"] == 3
    assert len(sleeps) == 2
    assert sleeps[0] == pytest.approx(0.25, abs=1e-6)
    assert sleeps[1] >= 0.2  # 0.1 * 2^1 + jitter


def test_pin_filing_immutable_cache_and_tamper_detection(tmp_path: Path) -> None:
    submissions_bytes = json.dumps(build_sample_submissions()).encode("utf-8")
    cf_bytes = json.dumps(build_sample_companyfacts()).encode("utf-8")
    html_bytes = SAMPLE_10K_HTML.encode("utf-8")
    request_log: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        request_log.append(url)
        if url.endswith(f"/submissions/CIK{SAMPLE_CIK}.json"):
            return httpx.Response(200, content=submissions_bytes)
        if url.endswith(f"/api/xbrl/companyfacts/CIK{SAMPLE_CIK}.json"):
            return httpx.Response(200, content=cf_bytes)
        if url.endswith(f"/{SAMPLE_PRIMARY_DOC}"):
            return httpx.Response(200, content=html_bytes)
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with SecEdgarClient(
        user_agent="FinAudit-Benchmark/1.0 (test@finaudit.org)",
        data_dir=tmp_path / "filings",
        transport=transport,
        sleeper=lambda _: None,
    ) as client:
        manifest = client.pin_filing(
            cik=int(SAMPLE_CIK),
            form_type="10-K",
            year_min=2025,
            year_max=2026,
            include_companyfacts=True,
        )
        assert manifest.cik == SAMPLE_CIK
        assert manifest.ticker == "ACME"
        assert manifest.accession_number == SAMPLE_ACCESSION
        assert manifest.sha256 == sha256_bytes(html_bytes)
        assert manifest.companyfacts_sha256 == sha256_bytes(cf_bytes)
        assert manifest.byte_length == len(html_bytes)

        fdir = client.filing_dir(SAMPLE_CIK, SAMPLE_ACCESSION)
        assert (fdir / "manifest.json").exists()
        assert (fdir / SAMPLE_PRIMARY_DOC).read_bytes() == html_bytes
        assert (fdir / "companyfacts.json").read_bytes() == cf_bytes

        # Second call hits immutable cache without re-fetching primary document.
        reqs_before = len(request_log)
        manifest_cached = client.pin_filing(cik=SAMPLE_CIK, accession_number=SAMPLE_ACCESSION)
        assert manifest_cached.sha256 == manifest.sha256
        assert len(request_log) == reqs_before

        # Tampering with pinned document must trigger IntegrityError.
        (fdir / SAMPLE_PRIMARY_DOC).write_bytes(html_bytes + b"TAMPERED")
        with pytest.raises(IntegrityError, match="SHA-256 mismatch"):
            client.verify_manifest(fdir)

        # Missing accession must raise FilingNotFoundError.
        with pytest.raises(FilingNotFoundError):
            client.find_filing_metadata(cik=SAMPLE_CIK, accession_number="0001999999-26-999999")


def test_disk_cache_shared_across_clients_and_history(tmp_path: Path) -> None:
    submissions = build_sample_submissions()
    history = submissions["filings"].pop("recent")
    submissions["filings"]["files"] = [{"name": "old-filings.json"}]
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        return httpx.Response(200, json=history if request.url.path.endswith("old-filings.json") else submissions)

    for index in range(2):
        with SecEdgarClient(
            "FinAudit-Benchmark test@example.org", data_dir=tmp_path / str(index), cache_dir=tmp_path / "shared",
            transport=httpx.MockTransport(handler), cache_ttl_seconds=None,
        ) as client:
            assert client.find_filing_metadata(int(SAMPLE_CIK))["accessionNumber"] == SAMPLE_ACCESSION
            assert len(requests) == 2
            if index:
                client.find_filing_metadata(SAMPLE_CIK, use_cache=False)
                assert requests[2:] == requests[:2]
    assert len(list((tmp_path / "shared" / SAMPLE_CIK).glob("history-*.json"))) == 1


def test_cache_expiry_corruption_and_failed_refresh(tmp_path: Path) -> None:
    responses = iter([b'{"revision":1}', b'{"revision":2}', b'{"revision":3}', b'bad'])
    transport = httpx.MockTransport(lambda _: httpx.Response(200, content=next(responses)))
    with SecEdgarClient(
        "FinAudit-Benchmark test@example.org", cache_dir=tmp_path, cache_ttl_seconds=60, transport=transport,
    ) as client:
        path = tmp_path / SAMPLE_CIK / "submissions.json"
        assert client.fetch_submissions(SAMPLE_CIK)["revision"] == 1
        assert client.fetch_submissions(int(SAMPLE_CIK))["revision"] == 1
        os.utime(path, (1, 1))
        assert client.fetch_submissions(SAMPLE_CIK)["revision"] == 2
        path.write_bytes(b"{")
        assert client.fetch_submissions(SAMPLE_CIK)["revision"] == 3
        with pytest.raises(json.JSONDecodeError):
            client.fetch_submissions(SAMPLE_CIK, use_cache=False)
        assert client.fetch_submissions(SAMPLE_CIK)["revision"] == 3
        assert list(path.parent.iterdir()) == [path]


def test_exact_pin_survives_index_eviction_but_rechecks_bytes(tmp_path: Path) -> None:
    raw = json.dumps(build_sample_submissions()).encode()
    bodies = iter([raw, SAMPLE_10K_HTML.encode(), json.dumps(build_sample_companyfacts()).encode()])
    with SecEdgarClient(
        "FinAudit-Benchmark test@example.org", data_dir=tmp_path / "pins", cache_dir=tmp_path / "cache",
        cache_ttl_seconds=0, transport=httpx.MockTransport(lambda _: httpx.Response(200, content=next(bodies))),
    ) as client:
        manifest = client.pin_filing(SAMPLE_CIK)
        assert manifest.submissions_sha256 == sha256_bytes(raw)
        (client.cache_dir / SAMPLE_CIK / "submissions.json").unlink()
        assert client.pin_filing(SAMPLE_CIK, SAMPLE_ACCESSION) == manifest
        (client.filing_dir(SAMPLE_CIK, SAMPLE_ACCESSION) / SAMPLE_PRIMARY_DOC).write_bytes(b"changed")
        with pytest.raises(IntegrityError):
            client.pin_filing(SAMPLE_CIK, SAMPLE_ACCESSION)
