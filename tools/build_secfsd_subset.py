#!/usr/bin/env python3
"""Pin the SEC Financial Statement Data Set rows for the benchmark's filings.

The quarterly zip files are about 60–120 MB each. Nine quarters that can cover
this corpus are about 800 MB, and a full secfsdstools ``update()`` downloads
every quarter back to 2009 (multiple GB). This script downloads only the
quarters that contain, or could contain, the 91 accessions, reads them with
secfsdstools, and writes the accession-filtered rows under ``data/secfsd/``.

    pip install -e ".[secfsd]"
    python tools/build_secfsd_subset.py

The manifest records each source zip's URL, byte length, SHA-256 and fetch
time. Re-running reuses a cached zip when the hash is already in the manifest
and the file is still on disk (``--cache-dir``, default ``.cache/secfsd/zips``).
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from finaudit.secfsd_tool import (  # noqa: E402
    SECFSD_AUTHOR,
    SECFSD_DATASET,
    SECFSD_DATASET_PAGE,
    SECFSD_LIBRARY,
    SECFSD_PYPI,
    SECFSD_URL,
    canon_decimal,
    iso_date,
    next_quarter,
    parse_segments,
    quarter_key,
)

USER_AGENT = "FinAudit-Benchmark research robertmtolan1@gmail.com"
CORPUS = ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json"
OUT_DIR = ROOT / "data" / "secfsd"
INDEX_URL = SECFSD_DATASET_PAGE

NUM_COLS = ["adsh", "tag", "version", "ddate", "qtrs", "uom", "segments", "coreg", "value", "footnote"]
PRE_COLS = ["adsh", "report", "line", "stmt", "inpth", "tag", "version", "plabel", "negating"]
SUB_COLS = ["adsh", "cik", "name", "sic", "form", "period", "fy", "fp", "filed"]
TAG_COLS = ["tag", "version", "custom", "datatype", "tlabel"]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _request(url: str, method: str = "GET") -> tuple[bytes, dict[str, str]]:
    req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as response:
        payload = b"" if method == "HEAD" else response.read()
        headers = {key.lower(): value for key, value in response.headers.items()}
        return payload, headers


def _index_zips() -> dict[str, str]:
    body, _headers = _request(INDEX_URL)
    text = body.decode("utf-8", "replace")
    found: dict[str, str] = {}
    for match in __import__("re").finditer(r'href="([^"]+?(\d{4}q[1-4])\.zip)"', text):
        href, name = match.group(1), match.group(2)
        url = href if href.startswith("http") else "https://www.sec.gov" + href
        found[f"{name}.zip"] = url
    if not found:
        raise RuntimeError(f"No quarterly zip links on {INDEX_URL}")
    return found


def _load_pairs() -> list[dict[str, Any]]:
    payload = json.loads(CORPUS.read_text(encoding="utf-8"))
    return list(payload["pairs"])


def _wanted_quarters(pairs: list[dict[str, Any]], published: dict[str, str]) -> tuple[list[str], list[str]]:
    """Quarters to download, and calendar quarters that are not on the SEC page."""
    needed: set[str] = set()
    unpublished: set[str] = set()
    for pair in pairs:
        current = quarter_key(pair["filing_date"])
        nxt = next_quarter(current)
        for name in (current, nxt):
            filename = f"{name}.zip"
            if filename in published:
                needed.add(name)
            elif name == current:
                unpublished.add(name)
    return sorted(needed), sorted(unpublished)


def _download(url: str, dest: Path) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=600) as response:
        last_modified = response.headers.get("last-modified", "")
        with tmp.open("wb") as handle:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
    tmp.replace(dest)
    return last_modified


def _read_tables(zip_path: Path, adshs: set[str]) -> tuple[Any, Any, Any, Any]:
    """Read one quarter with secfsdstools and keep rows for ``adshs``."""
    try:
        from secfsdstools.a_utils.fileutils import read_df_from_file_in_zip
    except ImportError as exc:
        raise SystemExit(
            "secfsdstools could not be imported. Install it with: pip install -e '.[secfsd]'\n"
            f"Import error: {exc}"
        ) from exc

    num = read_df_from_file_in_zip(
        zip_file=str(zip_path),
        file_to_extract="num.txt",
        dtype=str,
        usecols=lambda name: name in NUM_COLS,
        low_memory=False,
    )
    num = num[num["adsh"].isin(adshs)]
    pre = read_df_from_file_in_zip(
        zip_file=str(zip_path),
        file_to_extract="pre.txt",
        dtype=str,
        usecols=lambda name: name in PRE_COLS,
        low_memory=False,
    )
    pre = pre[pre["adsh"].isin(adshs)]
    sub = read_df_from_file_in_zip(
        zip_file=str(zip_path),
        file_to_extract="sub.txt",
        dtype=str,
        usecols=lambda name: name in SUB_COLS,
        low_memory=False,
    )
    sub = sub[sub["adsh"].isin(adshs)]
    kept_pairs = {(row.tag, row.version) for row in num.itertuples(index=False)}
    kept_pairs.update((row.tag, row.version) for row in pre.itertuples(index=False))
    tag = read_df_from_file_in_zip(
        zip_file=str(zip_path),
        file_to_extract="tag.txt",
        dtype=str,
        usecols=lambda name: name in TAG_COLS,
        low_memory=False,
    )
    if kept_pairs:
        mask = [(row.tag, row.version) in kept_pairs for row in tag.itertuples(index=False)]
        tag = tag.loc[mask]
    else:
        tag = tag.iloc[0:0]
    return sub, pre, num, tag


def _presentation(row: Any) -> dict[str, Any]:
    line_text = canon_decimal(row.line)
    inpth_text = canon_decimal(row.inpth)
    report_text = canon_decimal(row.report)
    neg_text = canon_decimal(row.negating)
    return {
        "stmt": None if str(row.stmt).strip().lower() in {"", "nan"} else str(row.stmt),
        "line": int(line_text) if line_text is not None else None,
        "plabel": None if str(row.plabel).strip().lower() in {"", "nan"} else str(row.plabel),
        "negating": int(neg_text) if neg_text is not None else 0,
        "report": int(report_text) if report_text is not None else None,
        "inpth": int(inpth_text) if inpth_text is not None else 0,
    }


def _library_version() -> str:
    try:
        from importlib.metadata import version

        return version("secfsdstools")
    except Exception:
        return "unknown"


def build(cache_dir: Path, out_dir: Path) -> dict[str, Any]:
    pairs = _load_pairs()
    by_adsh = {pair["accession_number"]: pair for pair in pairs}
    adshs = set(by_adsh)
    published = _index_zips()
    quarters, unpublished = _wanted_quarters(pairs, published)
    print(f"quarters: {quarters}", flush=True)
    print(f"unpublished calendar quarters: {unpublished}", flush=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    quarter_meta: list[dict[str, Any]] = []
    # adsh -> quarter -> rows
    subs: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    pres: dict[str, dict[tuple[str, str], list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    nums: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    tags: dict[tuple[str, str], dict[str, Any]] = {}

    for name in quarters:
        filename = f"{name}.zip"
        dest = cache_dir / filename
        url = published[filename]
        fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        last_modified = ""
        if not dest.is_file():
            print(f"download {url}", flush=True)
            last_modified = _download(url, dest)
        else:
            print(f"reuse {dest}", flush=True)
            try:
                _body, headers = _request(url, method="HEAD")
                last_modified = headers.get("last-modified", "")
            except Exception:
                last_modified = ""
        digest = _sha256(dest)
        print(f"read {filename} sha256={digest[:12]}", flush=True)
        sub, pre, num, tag = _read_tables(dest, adshs)
        quarter_meta.append(
            {
                "quarter": name,
                "filename": filename,
                "url": url,
                "byte_length": dest.stat().st_size,
                "sha256": digest,
                "fetched_at": fetched_at,
                "http_last_modified": last_modified,
                "rows_sub_kept": int(len(sub)),
                "rows_pre_kept": int(len(pre)),
                "rows_num_kept": int(len(num)),
                "rows_tag_kept": int(len(tag)),
            }
        )
        for row in sub.itertuples(index=False):
            subs[row.adsh][name] = {
                "adsh": row.adsh,
                "cik": str(row.cik).zfill(10),
                "name": None if str(row.name).lower() == "nan" else str(row.name),
                "sic": canon_decimal(row.sic),
                "form": None if str(row.form).lower() == "nan" else str(row.form),
                "period": iso_date(row.period),
                "fy": canon_decimal(row.fy),
                "fp": None if str(row.fp).lower() == "nan" else str(row.fp),
                "filed": iso_date(row.filed),
                "source_quarter": name,
            }
        for row in pre.itertuples(index=False):
            pres[row.adsh][(row.tag, row.version)].append(_presentation(row))
        for row in num.itertuples(index=False):
            value = canon_decimal(row.value)
            if value is None:
                continue
            segments = None if str(row.segments).strip().lower() in {"", "nan"} else str(row.segments)
            coreg = None if str(row.coreg).strip().lower() in {"", "nan"} else str(row.coreg)
            footnote = None if str(row.footnote).strip().lower() in {"", "nan"} else str(row.footnote)
            if footnote is not None and len(footnote) > 500:
                footnote = footnote[:500]
            nums[row.adsh][name].append(
                {
                    "adsh": row.adsh,
                    "tag": str(row.tag),
                    "version": str(row.version),
                    "ddate": iso_date(row.ddate),
                    "qtrs": int(canon_decimal(row.qtrs) or "0"),
                    "uom": str(row.uom),
                    "segments": segments,
                    "segment_members": parse_segments(segments),
                    "coreg": coreg,
                    "value": value,
                    "footnote": footnote,
                    "source_quarter": name,
                }
            )
        for row in tag.itertuples(index=False):
            key = (str(row.tag), str(row.version))
            custom_text = canon_decimal(row.custom)
            tags[key] = {
                "tlabel": None if str(row.tlabel).strip().lower() in {"", "nan"} else str(row.tlabel),
                "datatype": None if str(row.datatype).strip().lower() in {"", "nan"} else str(row.datatype),
                "custom": custom_text == "1",
            }

    submissions_out: list[dict[str, Any]] = []
    facts_out: list[dict[str, Any]] = []
    missing: list[dict[str, str]] = []
    for adsh, pair in sorted(by_adsh.items()):
        calendar = quarter_key(pair["filing_date"])
        available = [name for name in quarters if nums[adsh].get(name) or subs[adsh].get(name)]
        if not available:
            missing.append(
                {
                    "pair_id": pair["pair_id"],
                    "adsh": adsh,
                    "filing_date": pair["filing_date"],
                    "calendar_quarter": calendar,
                    "reason": "not_in_published_financial_statement_data_sets",
                }
            )
            continue
        chosen = calendar if calendar in available else sorted(available)[-1]
        submission = subs[adsh].get(chosen) or {
            "adsh": adsh,
            "cik": pair["cik"],
            "name": pair["issuer"],
            "form": pair["form"],
            "filed": pair["filing_date"],
            "source_quarter": chosen,
        }
        submissions_out.append(submission)
        seen: set[tuple[Any, ...]] = set()
        for fact in nums[adsh].get(chosen, []):
            meta = tags.get((fact["tag"], fact["version"]), {})
            presentations = pres[adsh].get((fact["tag"], fact["version"]), [])
            presentations = sorted(
                presentations,
                key=lambda item: (
                    int(item.get("inpth") or 0),
                    int(item.get("line") or 0),
                    str(item.get("stmt") or ""),
                    int(item.get("report") or 0),
                ),
            )[:6]
            record = {
                **fact,
                "tlabel": meta.get("tlabel"),
                "datatype": meta.get("datatype"),
                "extension": bool(meta.get("custom"))
                if meta
                else not str(fact["version"]).split("/", 1)[0].lower().startswith("us-gaap"),
                "presentations": presentations,
            }
            identity = (
                record["tag"],
                record["version"],
                record["ddate"],
                record["qtrs"],
                record["uom"],
                record["segments"],
                record["coreg"],
                record["value"],
            )
            if identity in seen:
                continue
            seen.add(identity)
            facts_out.append(record)

    facts_out.sort(
        key=lambda item: (
            item["adsh"],
            item["tag"],
            item["version"],
            item["ddate"] or "",
            item["qtrs"],
            item["uom"],
            item["segments"] or "",
            item["value"],
        )
    )
    submissions_out.sort(key=lambda item: item["adsh"])
    out_dir.mkdir(parents=True, exist_ok=True)
    facts_path = out_dir / "facts.jsonl.gz"
    subs_path = out_dir / "submissions.jsonl"
    with gzip.open(facts_path, "wt", encoding="utf-8") as handle:
        for record in facts_out:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    subs_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in submissions_out),
        encoding="utf-8",
    )
    missing_note = (
        "No rows for this accession in the pinned SEC Financial Statement Data Sets. "
        "The sets published on the SEC page run through 2026 Q3 (page last reviewed "
        "September 30, 2026). Filings from 2026 Q4 are not in a published quarter. "
        "The sets contain face financial statements, not the notes data set."
    )
    manifest = {
        "dataset": SECFSD_DATASET,
        "dataset_page": SECFSD_DATASET_PAGE,
        "library": {
            "name": SECFSD_LIBRARY,
            "version": _library_version(),
            "author": SECFSD_AUTHOR,
            "url": SECFSD_URL,
            "pypi": SECFSD_PYPI,
            "license": "Apache-2.0",
        },
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "user_agent": USER_AGENT,
        "corpus": "tasks/twin_pairs/admitted_v1_100.json",
        "filings_requested": len(by_adsh),
        "filings_found": len(submissions_out),
        "filings_missing": missing,
        "unpublished_calendar_quarters": unpublished,
        "quarters": quarter_meta,
        "subset": {
            "facts": facts_path.name,
            "facts_sha256": _sha256(facts_path),
            "facts_rows": len(facts_out),
            "facts_bytes": facts_path.stat().st_size,
            "submissions": subs_path.name,
            "submissions_sha256": _sha256(subs_path),
            "submissions_rows": len(submissions_out),
        },
        "scope": (
            "Face financial statements only, including the segments column added in the "
            "December 2024 reprocessing. Company-specific tags are kept when they appear "
            "on those statements. The Financial Statement and Notes Data Sets are not "
            "included. Full quarterly zips are not stored in the repository; this subset "
            "keeps only rows whose adsh is one of the 91 benchmark filings."
        ),
        "missing_note": missing_note,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"wrote {facts_path} rows={len(facts_out)} bytes={facts_path.stat().st_size} "
        f"found={len(submissions_out)} missing={len(missing)}",
        flush=True,
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, default=ROOT / ".cache" / "secfsd" / "zips")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    build(args.cache_dir, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
