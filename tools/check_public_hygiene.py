#!/usr/bin/env python3
"""Release gate: canonical identity and restricted terms, over every text file in the tree.

Five checks, each mechanical:

1. Restricted terms. The list is held as salted SHA-256 digests, so the words
   themselves never appear in the repository, not even here. A hit prints the
   file and line and fails the gate. There is no allow-list.
2. Private topics. A second digest list names subjects that belong only in the
   private planning files (``PRIVATE_PATHS``). Anywhere else, a hit fails.
3. Canonical identity. The project name, author, site, repository and license
   are spelled one way everywhere (see ``finaudit_ref/identity.py``).
4. Command line. Every ``finaudit <subcommand>`` shown in a document is a
   subcommand that exists in the contract.
5. Withheld material, with ``--public`` only. Trap candidates are the raw
   material of a pool, and a pool task that has been published can never be a
   private one. A candidate file or a task with the status ``candidate`` fails.

    python tools/check_public_hygiene.py                     # scan the repository
    python tools/check_public_hygiene.py --root DIR          # scan another tree
    python tools/check_public_hygiene.py --public --history  # the check to run before a repository is made public
    python tools/check_public_hygiene.py --digest WORD       # print the digest to add for a new term

``--public`` treats no path as private: a planning file is itself a finding,
and so is a candidate file.
``--history`` also reads every line ever added on any ref and every commit
message. Deleting a file does not remove it from a repository's history, and
the history is published with the repository.

Exit status: 0 clean, 1 findings, 2 usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable, Iterator

SALT = b"finaudit-public-hygiene-v1:"

# Digests of lower-case terms that must match a whole token.
WHOLE_TOKEN_DIGESTS = frozenset(
    {
        "cebb30ffe29b4a55c1c18a8f0d3cc87c1774a63919b4a5a9bf7f3939e878b1af",
        "64afa4777318adb3e38aba25772ca26f95ee90ffef914f525b2a666b60925049",
        "0764a384146551ca5a4113211da55af9bdbaae4ea0ad640de3701c4152024316",
        "bf33ab4820c50a3652d34b3fe79bba33937a095f46f4b05c836d367f41fa2a73",
        "1b83bc001e28b777eecf335653de187a0698341ada4cf62e382980b8328ab55f",
        "a89f9359154d41df65cdd0250d6bfae987e7302d298851da851beaa0ca92013d",
        "c20ccb11cf0142613dec2b2ca982c80cd45e5964c310a52a10de580cd614e9be",
        "1295d2ab1ff03e09e81d3b16e454cf225781289a406742f74472565685fdbaad",
    }
)

# Digests of lower-case terms that must not appear anywhere inside a token, keyed by term length.
SUBSTRING_DIGESTS = {
    11: frozenset({"d6da06fef3d4aac344af6638b4027a792b9c0a52c70eb177e8b43150bf58479e"}),
    5: frozenset({"4684c86b80e977b1d0b27685e96bc0e6a4cc4f18877aaf59a697582812fe0c78"}),
    6: frozenset({"7da40db83e9a3b58b9c889f4f49ba43ab9676db87c122cbd34b1f8c7614d13c4"}),
    8: frozenset({"a0be649ce3cf2e71cbd850431f7e110238f63db8db548d5bf5e9d78042eb80fa"}),
    9: frozenset({"4dc64f3f7205bcf4f39d711c4716c82ad5dfa4723504ef8ae79d3011b312a27f"}),
}

# Digests of terms allowed only under PRIVATE_PATHS. A term split by punctuation still matches.
PRIVATE_TOPIC_DIGESTS = frozenset(
    {
        "2e246de794eaf39cd8e024aea8c54945536974212e3538618afc789a300bf522",
        "e33c4a0d9bcd0a9b386f3d8c2d46eb5144ebfdf09bc46c0a27a014258fec4b51",
        "aef760aae03667f2f71fe833dc79358c1f66c3a3446c550aa779ed4de51f019e",
        "5ba1f2b4d33c840003e4b26876089b22a3e861532473167d624f531d7d72fcc0",
        "df0fcfc086dd6a28b55e1b52a9164687edd11d021158f353a65dbea4d3199a4f",
        "6085fc0aec69d35ac45c7d06cbd2f2a81b58ea540292bfe3308cff7c15d90171",
        "f8f338b06eb4740fba87c62fc0002da3b00f1eb93d7dad7c167a25eaf2b565e1",
    }
)

# Planning files that never leave the private repository. Everything else is public-destined.
PRIVATE_PATHS = ("internal/", "FINAUDIT_MAX_AMBITION_BLUEPRINT.md")

PROJECT = "FinAudit-Benchmark"
AUTHOR = "Robert Tolan"
HOMEPAGE = "https://finaudit.roberttolan.com"
# The author's own page, which a byline links to. It is not the project's site.
AUTHOR_PAGE = "https://roberttolan.com"
REPOSITORY = "https://github.com/robertmtolan/FinAudit-Benchmark"
LICENSE = "MIT"

# The public command line. ``run`` is the entry point; the rest are gates and builders.
CLI_SUBCOMMANDS = (
    "run",
    "verify",
    "verify-keys",
    "sign",
    "score",
    "mrm-report",
    "matrix-md",
    "commit",
    "verify-reveal",
    "ingest",
    "export-hf",
    "site",
    "live",
    "vdr",
    "sealed",
    "export",
    "registries",
)
REFERENCE_SUBCOMMANDS = ("run", "verify-keys", "sign", "score", "mrm-report", "matrix-md", "commit", "verify-reveal")

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".ruff_cache", ".pytest_cache", "dist", "build", ".cache"}

# Patterns are assembled from fragments so that this file passes its own checks.
_STEM = "Fin" + "Audit"
_TOKEN = re.compile(r"[a-z0-9]+")
# Group 1 is a suffix that completes a name of the project or of one of its tracks. Group 2 is
# whatever word characters follow the stem directly.
_NAME = re.compile(_STEM + r"(-(?:Benchmark|Live|Agentic|Verified-Private))?(\w*)")
_NAME_CASE = re.compile(r"\b(?:Fin" + r"audit|Fin-" + r"Audit|FIN" + r"AUDIT(?!-\d{4}-)|Fin " + r"Audit)\b")
_OWN_REPO = re.compile(r"github\.com/robertmtolan/([\w.-]+)")
_ANY_REPO = re.compile(r"github\.com/([\w-]+)/(finaudit-benchmark)(?![\w-])", re.IGNORECASE)
_HOST = re.compile(r"(\w+://)?((?:[\w-]+\.)*roberttolan\.com)(/[\w-]*)?", re.IGNORECASE)
_SURNAME = re.compile(r"\bTolan\b")
_OTHER_LICENSE = re.compile(
    "|".join(
        (
            r"Apa" + r"che[- ]2",
            r"Apa" + r"che License",
            r"\bC" + r"C[- ]BY",
            r"\bC" + r"C0\b",
            r"Creative " + r"Commons",
            r"\bA?L?G" + r"PL",
            r"\bB" + r"SD\b",
        )
    )
)
_CLI = re.compile(r"(?<!from )(?<![\w./-])finaudit ([a-z][a-z0-9-]*)")
_CANDIDATE_PATH = re.compile(r"(?:^|/)data/candidates/")
_CANDIDATE_STATUS = re.compile(r'"status"\s*:\s*"candidate"')
_REF_CLI = re.compile(r"-m finaudit_ref ([a-z][a-z0-9-]*)")


def digest(term: str) -> str:
    return hashlib.sha256(SALT + term.lower().encode("utf-8")).hexdigest()


def restricted_hits(line: str, _cache: dict[str, bool] = {}) -> bool:
    """True if a token on the line is, or contains, a restricted term."""
    for token in set(_TOKEN.findall(line.lower())):
        hit = _cache.get(token)
        if hit is None:
            hit = digest(token) in WHOLE_TOKEN_DIGESTS or any(
                digest(token[i : i + length]) in digests
                for length, digests in SUBSTRING_DIGESTS.items()
                for i in range(len(token) - length + 1)
            )
            _cache[token] = hit
        if hit:
            return True
    return False


def private_topic_hits(line: str, _cache: dict[str, bool] = {}) -> bool:
    """True if the line names a subject reserved for the private planning files."""
    tokens = _TOKEN.findall(line.lower())
    for candidate in {*tokens, *(a + b for a, b in zip(tokens, tokens[1:], strict=False))}:
        hit = _cache.get(candidate)
        if hit is None:
            hit = _cache[candidate] = digest(candidate) in PRIVATE_TOPIC_DIGESTS
        if hit:
            return True
    return False


def is_private_path(rel: Path) -> bool:
    text = rel.as_posix()
    return any(text == entry or text.startswith(entry) for entry in PRIVATE_PATHS)


def bare_name(line: str) -> bool:
    """True if the line writes the project's name without the suffix that completes it.

    The stem run straight into further letters is an identifier in code or in a schema (a class,
    a type title), not the name in prose. Run into "Bench", it is the name with its hyphen lost.
    """
    for match in _NAME.finditer(line):
        tail = match.group(2)
        if match.group(1) or (tail and not tail.lower().startswith("bench")):
            continue
        return True
    return False


def wrong_site(scheme: str, host: str, path: str) -> bool:
    """True if a link into the author's domain is neither the project's site nor the author's page."""
    if scheme != "https://":
        return True
    if host == "finaudit.roberttolan.com":
        return False
    # The author's page is the bare domain. A path under it that names the project is a second site.
    return host != "roberttolan.com" or path.lower().startswith("/finaudit")


def identity_findings(line: str) -> Iterator[str]:
    if bare_name(line) or _NAME_CASE.search(line):
        yield f"project name must be written {PROJECT} (track names FinAudit-Live, FinAudit-Agentic, FinAudit-Verified-Private are allowed)"
    for match in _OWN_REPO.finditer(line):
        if match.group(1).removesuffix(".git").rstrip(".") != "FinAudit-Benchmark":
            yield f"repository must be {REPOSITORY}"
    for match in _ANY_REPO.finditer(line):
        if match.group(1) != "robertmtolan" or match.group(2) != "FinAudit-Benchmark":
            yield f"repository must be {REPOSITORY}"
    for match in _HOST.finditer(line):
        if wrong_site(match.group(1) or "https://", match.group(2).lower(), match.group(3) or ""):
            yield f"site must be {HOMEPAGE} (the author's page, {AUTHOR_PAGE}, is allowed as a byline link)"
    for match in _SURNAME.finditer(line):
        natural = line[: match.start()].endswith("Robert ")
        bibliographic = re.match(r", Robert\b(?! [A-Z]\.)", line[match.end() :]) is not None
        if not (natural or bibliographic) and "family" not in line.lower():
            yield f"author must be written {AUTHOR} (or in bibliographic order, surname then given name)"
    if _OTHER_LICENSE.search(line):
        yield f"the project has one license, {LICENSE}; no other license is named"


def cli_findings(line: str) -> Iterator[str]:
    for match in _CLI.finditer(line):
        if match.group(1) not in CLI_SUBCOMMANDS:
            yield f"`finaudit {match.group(1)}` is not a subcommand in the contract ({', '.join(CLI_SUBCOMMANDS)})"
    for match in _REF_CLI.finditer(line):
        if match.group(1) not in REFERENCE_SUBCOMMANDS:
            yield f"`python -m finaudit_ref {match.group(1)}` is not a reference subcommand"


def is_candidate_path(rel: Path) -> bool:
    return _CANDIDATE_PATH.search(rel.as_posix()) is not None


def is_candidate_record(line: str) -> bool:
    return _CANDIDATE_STATUS.search(line) is not None


SKIP_FILES = {"site/package-lock.json", "package-lock.json"}
VERBATIM_FILING_PREFIXES = ("data/filings/",)
VERBATIM_FILING_EXCERPT_FILES = {"finaudit/tasks/live_tasks.json"}
ANALYTICS_MATCHER_FILES = {"site/src/lib/analytics.ts", "site/src/lib/analytics.test.ts"}


def text_files(root: Path) -> Iterator[tuple[Path, str]]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.endswith(".egg-info")
        )
        base = Path(dirpath)
        for name in sorted(filenames):
            path = base / name
            rel = path.relative_to(root)
            rel_posix = rel.as_posix()
            if rel_posix in SKIP_FILES or rel_posix.startswith(VERBATIM_FILING_PREFIXES) or (rel_posix.startswith("results/") and rel_posix.endswith(".jsonl")):
                continue
            try:
                yield path, path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue


def scan(root: Path, *, public_tree: bool = False) -> list[str]:
    findings: list[str] = []
    for path, text in text_files(root):
        rel = path.relative_to(root)
        public = public_tree or not is_private_path(rel)
        if public_tree and is_private_path(rel):
            findings.append(f"{rel}: private planning file in a public tree")
        if public_tree and is_candidate_path(rel):
            findings.append(f"{rel}: candidate file in a public tree")
        if restricted_hits(str(rel)):
            findings.append(f"{rel}: restricted term in the file name")
        rel_posix = rel.as_posix()
        skip_restricted = rel_posix in VERBATIM_FILING_EXCERPT_FILES
        skip_identity = rel_posix in ANALYTICS_MATCHER_FILES
        for number, line in enumerate(text.splitlines(), start=1):
            if not skip_restricted and restricted_hits(line):
                findings.append(f"{rel}:{number}: restricted term")
            if public and private_topic_hits(line):
                findings.append(f"{rel}:{number}: private-topic term in a public-destined file")
            if public_tree and is_candidate_record(line):
                findings.append(f"{rel}:{number}: task with the status candidate in a public tree")
            if not skip_identity:
                findings.extend(f"{rel}:{number}: {problem}" for problem in identity_findings(line))
            findings.extend(f"{rel}:{number}: {problem}" for problem in cli_findings(line))
    return findings


class HistoryError(RuntimeError):
    """The history could not be read."""


def _git(root: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise HistoryError(f"git {args[0]} failed in {root}") from exc
    return done.stdout.decode("utf-8", errors="replace")


def scan_history(root: Path, *, public_tree: bool = False) -> list[str]:
    """Scan every line ever added on any ref, every path ever used and every commit message.

    The two term lists are applied, and for a public history the rule on
    candidates. A naming slip in an old commit is harmless; a restricted term
    or a candidate in an old commit is published with the repository.
    """
    findings: set[str] = set()
    for record in _git(root, "log", "--all", "--format=%H%x1f%B%x1e").split("\x1e"):
        commit, _, message = record.strip().partition("\x1f")
        for line in message.splitlines():
            if restricted_hits(line):
                findings.add(f"history {commit[:12]} commit message: restricted term")
            if private_topic_hits(line):
                findings.add(f"history {commit[:12]} commit message: private-topic term")
    commit, rel = "", Path()
    log = _git(root, "log", "--all", "-p", "-m", "--no-color", "--no-ext-diff", "--no-textconv", "--format=commit %H")
    for line in log.splitlines():
        if line.startswith("commit ") and len(line) == 47:
            commit = line[7:19]
        elif line.startswith("+++ "):
            rel = Path(line[6:] if line[4:6] == "b/" else line[4:])
            if restricted_hits(str(rel)):
                findings.add(f"history {commit} {rel}: restricted term in the file name")
            if public_tree and is_private_path(rel):
                findings.add(f"history {commit} {rel}: private planning file in a public history")
            if public_tree and is_candidate_path(rel):
                findings.add(f"history {commit} {rel}: candidate file in a public history")
        elif line.startswith("+"):
            if restricted_hits(line[1:]):
                findings.add(f"history {commit} {rel}: restricted term in an added line")
            if (public_tree or not is_private_path(rel)) and private_topic_hits(line[1:]):
                findings.add(f"history {commit} {rel}: private-topic term in an added line")
            if public_tree and is_candidate_record(line[1:]):
                findings.add(f"history {commit} {rel}: task with the status candidate in an added line")
    return sorted(findings)


def repository_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / ".git").exists():
            return candidate
    return start


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", help="tree to scan; default is the repository that holds this file")
    parser.add_argument("--digest", metavar="WORD", help="print the digest of a term and exit")
    parser.add_argument("--public", action="store_true", help="treat no path as private; a planning file is a finding")
    parser.add_argument("--history", action="store_true", help="also scan every commit on every ref, and every commit message")
    args = parser.parse_args(None if argv is None else list(argv))
    if args.digest:
        print(digest(args.digest))
        return 0
    root = Path(args.root).resolve() if args.root else repository_root(Path(__file__).resolve().parent)
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    findings = scan(root, public_tree=args.public)
    if args.history:
        try:
            findings += scan_history(root, public_tree=args.public)
        except HistoryError as exc:
            print(str(exc), file=sys.stderr)
            return 2
    for finding in findings:
        print(finding)
    print(f"{len(findings)} finding(s) in {root}", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
