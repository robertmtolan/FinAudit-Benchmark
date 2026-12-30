"""v0.9.5 clarifications are regenerated from saved files and the paper uses them."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "docs" / "paper" / "finaudit.tex"


def test_rendered_prompts_match_the_harness() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "render_condition_prompts.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_clarification_files_match_a_fresh_run() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "v095_clarifications.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_paper_uses_generated_numbers_and_drops_the_abstention_claim() -> None:
    text = PAPER.read_text(encoding="utf-8")
    assert "generated/clarification_macros.tex" in text
    assert "generated/leaderboard_rows.tex" in text
    lowered = text.lower()
    assert "only by abstaining" not in lowered
    assert "keeps a low sfr" not in lowered
    for name in (
        r"\leaktemplate",
        r"\leakconceptstrat",
        r"\larhits",
        r"\larden",
        r"\gptscored",
        r"\gptnotools",
        r"\xbrldshits",
        r"\xbrldsverified",
        r"\pilotgeminikeys",
        r"\capregex",
    ):
        assert name in text
