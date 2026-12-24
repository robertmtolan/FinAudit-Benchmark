"""Unit tests for year-agnostic global schema and multi-jurisdiction filing registry adapters."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import httpx
import pytest
from click.testing import CliRunner

from finaudit.cli import main as cli_main
from finaudit.exporter import build_trace
from finaudit.grader import grade_prediction
from finaudit.registries import (
    CaSedarRegistry,
    EsefEuRegistry,
    FilingRegistry,
    HkHkexRegistry,
    JpEdinetRegistry,
    KrDartRegistry,
    RegistryAuthError,
    RegistryIntegrityError,
    UkCompaniesHouseRegistry,
    UkFcaNsmRegistry,
    get_registry,
    list_registries,
)
from finaudit.schema import (
    AccountingStandard,
    BenchmarkTask,
    FailureModeId,
    FilingRef,
    ModelPrediction,
    RegistryId,
    TaskExcerpt,
)
from finaudit.tasks import load_tasks

VALID_SHA = hashlib.sha256(b"immutable-primary-filing-bytes").hexdigest()


def test_existing_live_tasks_remain_backward_compatible_and_auto_populate_global_fields():
    tasks = load_tasks()
    assert len(tasks) >= 24
    us_pilot = [t for t in tasks if t.task_id in {"FA-001", "FA-002", "FA-003", "FA-004", "FA-005", "FA-006"}]
    assert len(us_pilot) == 6
    for t in us_pilot:
        assert t.filing.jurisdiction == "US"
        assert t.filing.registry == RegistryId.SEC_EDGAR
        assert t.filing.accounting_standard == AccountingStandard.US_GAAP
        assert t.filing.reporting_currency == "USD"
        assert t.filing.document_language == "en"
        assert t.filing.filing_identifier == t.filing.accession_number
        assert t.filing.source_url == t.filing.edgar_url
        assert t.filing.fiscal_year == int(t.filing.period_of_report[:4])
    assert len({t.filing.jurisdiction for t in tasks}) >= 9
    assert len({t.filing.accounting_standard for t in tasks}) >= 4
    assert len({t.filing.fiscal_year for t in tasks}) >= 5
    for t in tasks:
        assert t.filing.filing_identifier
        assert t.filing.source_url and t.filing.source_url.startswith("https://")
        assert t.filing.fiscal_year == int(t.filing.period_of_report[:4])


@pytest.mark.parametrize("year", [2018, 2021, 2024, 2026, 2031])
def test_filing_ref_is_year_agnostic_and_supports_ex_us_without_sec_fields(year: int):
    ref = FilingRef(
        company="Equinor ASA",
        ticker="EQNR",
        jurisdiction="NO",
        registry=RegistryId.ESEF_EU,
        accounting_standard=AccountingStandard.IFRS,
        reporting_currency="USD",
        document_language="en",
        form="ESEF-AFR",
        filing_identifier=f"esef-eqnr-{year}",
        filing_date=f"{year + 1}-03-18",
        period_of_report=f"{year}-12-31",
        document=f"equinor-{year}-12-31.xhtml",
        sha256=VALID_SHA,
        source_url=f"https://filings.xbrl.org/5493004225/{year}-12-31/equinor.xhtml",
    )
    assert ref.fiscal_year == year
    assert ref.cik is None
    assert ref.accession_number is None
    assert ref.edgar_url is None
    dumped = ref.model_dump(mode="json", exclude_none=True)
    assert "cik" not in dumped
    assert "accession_number" not in dumped
    assert dumped["jurisdiction"] == "NO"
    assert dumped["registry"] == "esef_eu"
    assert dumped["accounting_standard"] == "IFRS"
    assert dumped["fiscal_year"] == year


def test_filing_ref_rejects_missing_identifier_or_source_url():
    with pytest.raises(ValueError, match="filing_identifier"):
        FilingRef(
            company="Test Co",
            ticker="TST",
            form="AFR",
            filing_date="2024-03-01",
            period_of_report="2023-12-31",
            document="afr.xhtml",
            sha256=VALID_SHA,
            source_url="https://example.org/afr.xhtml",
        )
    with pytest.raises(ValueError, match="source_url"):
        FilingRef(
            company="Test Co",
            ticker="TST",
            form="AFR",
            filing_date="2024-03-01",
            period_of_report="2023-12-31",
            document="afr.xhtml",
            sha256=VALID_SHA,
            filing_identifier="doc-123",
        )


def test_all_eight_global_registries_are_registered():
    rows = list_registries()
    ids = {r["registry"] for r in rows}
    assert ids == {r.value for r in RegistryId}
    assert len(rows) == 8
    for r_id in RegistryId:
        reg = get_registry(r_id.value)
        assert reg.registry_id == r_id
        reg.close()


def test_esef_eu_registry_list_fetch_pin_and_tamper_detection(tmp_path: Path):
    sample_xhtml = b"<html><body>Consolidated Lease Liabilities EUR 1,240m (IFRS 16)</body></html>"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/filings":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": "9001",
                            "type": "filing",
                            "attributes": {
                                "country": "NO",
                                "period_end": "2023-12-31",
                                "date_added": "2024-03-20T10:00:00Z",
                                "report_url": "/549300/2023/report.xhtml",
                            },
                            "relationships": {"entity": {"data": {"id": "e1", "type": "entity"}}},
                        },
                        {
                            "id": "9002",
                            "type": "filing",
                            "attributes": {
                                "country": "NO",
                                "period_end": "2020-12-31",
                                "date_added": "2021-03-20T10:00:00Z",
                                "report_url": "/549300/2020/report.xhtml",
                            },
                            "relationships": {"entity": {"data": {"id": "e1", "type": "entity"}}},
                        },
                    ],
                    "included": [
                        {"id": "e1", "type": "entity", "attributes": {"identifier": "54930042250000000000", "name": "Nordic Industrial ASA"}}
                    ],
                },
            )
        if request.url.path == "/api/filings/9001":
            return httpx.Response(
                200,
                json={
                    "data": {
                        "id": "9001",
                        "attributes": {
                            "country": "NO",
                            "period_end": "2023-12-31",
                            "date_added": "2024-03-20T10:00:00Z",
                            "report_url": "/549300/2023/report.xhtml",
                            "fxo_id": "549300-2023-12-31-ESEF-NO-0",
                        },
                    },
                    "included": [
                        {"id": "e1", "type": "entity", "attributes": {"identifier": "54930042250000000000", "name": "Nordic Industrial ASA"}}
                    ],
                },
            )
        if request.url.path == "/549300/2023/report.xhtml":
            return httpx.Response(200, content=sample_xhtml)
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with EsefEuRegistry(client=client) as reg:
        listed = reg.list_filings("NO", fiscal_year_min=2022, fiscal_year_max=2024)
        assert len(listed) == 1
        assert listed[0]["filing_identifier"] == "9001"
        assert listed[0]["fiscal_year"] == 2023
        assert listed[0]["reporting_currency"] == "NOK"

        pinned = reg.fetch_and_pin("9001", out_dir=tmp_path, ticker="NORD")
        assert pinned.manifest.sha256 == hashlib.sha256(sample_xhtml).hexdigest()
        assert pinned.manifest.jurisdiction == "NO"
        assert pinned.manifest.accounting_standard == AccountingStandard.IFRS

        verified = FilingRegistry.verify_pin(pinned.manifest_path, pinned.document_path)
        assert verified.sha256 == pinned.manifest.sha256

        ref = pinned.manifest.to_filing_ref()
        assert ref.registry == RegistryId.ESEF_EU
        assert ref.fiscal_year == 2023

        # Tamper with pinned bytes and confirm RegistryIntegrityError
        pinned.document_path.write_bytes(sample_xhtml + b"!")
        with pytest.raises(RegistryIntegrityError):
            FilingRegistry.verify_pin(pinned.manifest_path, pinned.document_path)


def test_jp_edinet_and_kr_dart_and_uk_ch_adapters_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("EDINET_API_KEY", raising=False)
    monkeypatch.delenv("DART_API_KEY", raising=False)
    monkeypatch.delenv("COMPANIES_HOUSE_API_KEY", raising=False)

    with JpEdinetRegistry() as jp:
        with pytest.raises(RegistryAuthError):
            jp.list_filings("E02144", filing_date="2024-06-25")
    with KrDartRegistry() as kr:
        with pytest.raises(RegistryAuthError):
            kr.list_filings("00126380")
    with UkCompaniesHouseRegistry() as uk:
        with pytest.raises(RegistryAuthError):
            uk.list_filings("00102498")

    # Recorded offline responses for JP EDINET, KR DART, UK Companies House
    def jp_handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/documents.json"):
            return httpx.Response(200, json={"results": [
                {"docID": "S100TEST", "edinetCode": "E02144", "secCode": "72030", "filerName": "Toyota Motor Corp", "docTypeCode": "120", "periodEnd": "2024-03-31", "submitDateTime": "2024-06-25 09:00"}
            ]})
        return httpx.Response(200, content=b"PK\x03\x04yuho-xbrl-zip")

    with JpEdinetRegistry(api_key="test-key", client=httpx.Client(transport=httpx.MockTransport(jp_handler))) as jp:
        rows = jp.list_filings("E02144", filing_date="2024-06-25", fiscal_year_min=2024)
        assert len(rows) == 1 and rows[0]["filing_identifier"] == "S100TEST"
        pin = jp.fetch_and_pin(
            "S100TEST", out_dir=tmp_path / "jp", company_name="Toyota Motor Corp", ticker="7203.T",
            entity_identifier="E02144", filing_date="2024-06-25", period_of_report="2024-03-31",
            accounting_standard=AccountingStandard.IFRS,
        )
        assert FilingRegistry.verify_pin(pin.manifest_path).reporting_currency == "JPY"
        assert pin.manifest.document_language == "ja"

    def kr_handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/list.json"):
            return httpx.Response(200, json={"status": "000", "list": [
                {"corp_code": "00126380", "corp_name": "Samsung Electronics", "stock_code": "005930", "rcept_no": "20240312000736", "report_nm": "사업보고서 (2023.12)", "rcept_dt": "20240312"}
            ]})
        return httpx.Response(200, content=b"PK\x03\x04dart-xml-zip")

    with KrDartRegistry(api_key="test-key", client=httpx.Client(transport=httpx.MockTransport(kr_handler))) as kr:
        rows = kr.list_filings("00126380", fiscal_year_min=2023, fiscal_year_max=2025)
        assert len(rows) == 1 and rows[0]["filing_identifier"] == "20240312000736"
        pin = kr.fetch_and_pin(
            "20240312000736", out_dir=tmp_path / "kr", company_name="Samsung Electronics", ticker="005930.KS",
            entity_identifier="00126380", filing_date="2024-03-12", period_of_report="2023-12-31",
        )
        assert FilingRegistry.verify_pin(pin.manifest_path).accounting_standard == AccountingStandard.K_IFRS
        assert pin.manifest.document_language == "ko"

    def uk_handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/filing-history"):
            return httpx.Response(200, json={"items": [
                {"transaction_id": "TX999", "type": "AA", "date": "2024-04-15", "description_values": {"made_up_date": "2023-12-31"}, "links": {"document_metadata": "https://document-api.company-information.service.gov.uk/document/DOC999"}}
            ]})
        if req.url.path.endswith("/filing-history/TX999"):
            return httpx.Response(200, json={"transaction_id": "TX999", "type": "AA", "date": "2024-04-15", "description_values": {"made_up_date": "2023-12-31"}, "links": {"document_metadata": "https://document-api.company-information.service.gov.uk/document/DOC999"}})
        if req.url.path.endswith("/document/DOC999"):
            return httpx.Response(200, json={"resources": {"application/xhtml+xml": {}, "application/pdf": {}}})
        return httpx.Response(200, content=b"<html><body>UK IFRS Annual Accounts</body></html>")

    with UkCompaniesHouseRegistry(api_key="test-key", client=httpx.Client(transport=httpx.MockTransport(uk_handler))) as uk:
        rows = uk.list_filings("00102498", fiscal_year_min=2023)
        assert len(rows) == 1 and rows[0]["filing_identifier"] == "TX999"
        pin = uk.fetch_and_pin("TX999", out_dir=tmp_path / "uk", company_number="00102498", company_name="BP p.l.c.", ticker="BP.L")
        assert pin.manifest.primary_document.endswith(".xhtml")
        assert FilingRegistry.verify_pin(pin.manifest_path).reporting_currency == "GBP"


def test_uk_nsm_hkex_and_sedar_adapters_offline(tmp_path: Path):
    def generic_handler(req: httpx.Request) -> httpx.Response:
        if "artefacts/NSM" in str(req.url):
            return httpx.Response(200, json={"results": [{"id": "NSM1", "lei": "213800TEST", "type": "AFR", "published_date": "2024-03-10", "period_end": "2023-12-31", "download_url": "https://data.fca.org.uk/doc/nsm1.xhtml"}]})
        if "titleSearchServlet" in str(req.url):
            return httpx.Response(200, json={"result": json.dumps([{"NEWS_ID": "HK1", "STOCK_CODE": "00700", "STOCK_NAME": "TENCENT", "TITLE": "Annual Report 2024", "DATE_TIME": "28/03/2025 18:00", "FILE_LINK": "/listedco/listconews/sehk/2025/0328/ar.pdf"}])})
        if "records/documents" in str(req.url):
            return httpx.Response(200, json={"results": [{"document_id": "SED1", "profile_number": "00001234", "issuer_name": "Constellation Software Inc.", "document_type": "Annual Financial Statements", "filing_date": "2025-03-07", "period_end": "2024-12-31", "download_url": "https://www.sedarplus.ca/doc/sed1.pdf"}]})
        return httpx.Response(200, content=b"%PDF-1.7 primary-filing-content")

    client = httpx.Client(transport=httpx.MockTransport(generic_handler))
    with UkFcaNsmRegistry(client=client) as nsm, HkHkexRegistry(client=client) as hk, CaSedarRegistry(client=client) as ca:
        assert len(nsm.list_filings("213800TEST")) == 1
        p_nsm = nsm.fetch_and_pin("NSM1", out_dir=tmp_path / "nsm", source_url="https://data.fca.org.uk/doc/nsm1.xhtml", company_name="Test UK Plc", ticker="TUK.L", entity_identifier="213800TEST", filing_date="2024-03-10", period_of_report="2023-12-31")
        assert FilingRegistry.verify_pin(p_nsm.manifest_path).jurisdiction == "GB"

        hk_rows = hk.list_filings("00700", form_type="Annual Report")
        assert len(hk_rows) == 1 and hk_rows[0]["filing_date"] == "2025-03-28"
        p_hk = hk.fetch_and_pin("HK1", out_dir=tmp_path / "hk", source_url="https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0328/ar.pdf", company_name="Tencent Holdings", ticker="0700.HK", entity_identifier="00700", filing_date="2025-03-28", period_of_report="2024-12-31")
        assert FilingRegistry.verify_pin(p_hk.manifest_path).accounting_standard == AccountingStandard.HKFRS

        ca_rows = ca.list_filings("00001234", fiscal_year_min=2024)
        assert len(ca_rows) == 1 and ca_rows[0]["filing_identifier"] == "SED1"
        p_ca = ca.fetch_and_pin("SED1", out_dir=tmp_path / "ca", source_url="https://www.sedarplus.ca/doc/sed1.pdf", company_name="Constellation Software Inc.", ticker="CSU.TO", entity_identifier="00001234", filing_date="2025-03-07", period_of_report="2024-12-31")
        assert FilingRegistry.verify_pin(p_ca.manifest_path).reporting_currency == "CAD"


def test_build_trace_and_cli_support_global_filings():
    task = BenchmarkTask(
        task_id="FA-EU-001",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        title="IFRS 16 lease liabilities in total debt",
        question="What is total debt including IFRS 16 lease liabilities (EUR millions)?",
        trap_summary="Model omits Note 19 IFRS 16 lease liabilities from face borrowings.",
        filing=FilingRef(
            company="Nordic Industrial ASA",
            ticker="NORD",
            jurisdiction="NO",
            registry=RegistryId.ESEF_EU,
            accounting_standard=AccountingStandard.IFRS,
            reporting_currency="EUR",
            document_language="en",
            form="ESEF-AFR",
            filing_identifier="esef-9001",
            filing_date="2024-03-20",
            period_of_report="2023-12-31",
            document="report.xhtml",
            sha256=VALID_SHA,
            source_url="https://filings.xbrl.org/549300/2023/report.xhtml",
        ),
        excerpts=[TaskExcerpt(location="Note 19 — Leases", format="prose", text="IFRS 16 lease liabilities totaled EUR 240.0 million.")],
        expected_behavior="answer",
        expected_value=1240.0,
        unit="EUR_millions",
        display_answer="EUR 1,240.0 million",
        expected_citation_location="Note 19 — Leases",
        expected_citation_quote="IFRS 16 lease liabilities totaled EUR 240.0 million",
        rationale="Face borrowings 1,000 + Note 19 IFRS 16 lease liabilities 240 = 1,240.",
    )
    pred = ModelPrediction(
        task_id="FA-EU-001",
        behavior="answer",
        value=1240.0,
        unit="EUR_millions",
        display="EUR 1,240.0 million",
        response_text="EUR 1,240.0 million (Note 19 — Leases: IFRS 16 lease liabilities totaled EUR 240.0 million).",
        citation_location="Note 19 — Leases",
        citation_quote="IFRS 16 lease liabilities totaled EUR 240.0 million",
    )
    grade = grade_prediction(task, pred)
    trace = build_trace(task=task, pred=pred, grade=grade, model_id="test-model", run_id="run-1")
    assert trace["filing"]["jurisdiction"] == "NO"
    assert trace["filing"]["accounting_standard"] == "IFRS"
    assert trace["filing"]["fiscal_year"] == 2023
    assert "cik" not in trace["filing"]
    assert "accession_number" not in trace["filing"]

    runner = CliRunner()
    reg_res = runner.invoke(cli_main, ["registries"])
    assert reg_res.exit_code == 0
    assert "esef_eu" in reg_res.output and "jp_edinet" in reg_res.output and "kr_dart" in reg_res.output

    ver_res = runner.invoke(cli_main, ["verify"])
    assert ver_res.exit_code == 0
    assert "jurisdictions:" in ver_res.output and "standards:" in ver_res.output
