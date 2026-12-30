"""Keep the static crawler surfaces aligned with the executable benchmark."""

import json
import tomllib
from pathlib import Path

from finaudit.schema import FailureModeId

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
PUBLIC = SITE / "public"


def test_taxonomy_and_comparison_are_available_without_javascript():
    modes = [mode.value for mode in FailureModeId]
    schema = json.loads((PUBLIC / "data/schema.json").read_text(encoding="utf-8"))
    assert modes == schema["$defs"]["FailureModeId"]["enum"]
    html = (SITE / "index.html").read_text(encoding="utf-8")
    linked_data = html.partition('<script type="application/ld+json">')[2].partition("</script>")[0]
    graph = json.loads(linked_data)["@graph"]
    nodes = {node["@type"]: node for node in graph}
    pairs = json.loads((ROOT / "tasks/twin_pairs/admitted_v1_100.json").read_text(encoding="utf-8"))
    twin_modes = sorted(pairs["by_failure_mode"])
    assert set(twin_modes).issubset(nodes["Dataset"]["keywords"])
    assert nodes["Person"]["name"] == "Robert Tolan"
    for kind, field in [("Dataset", "creator"), ("SoftwareSourceCode", "author")]:
        assert nodes[kind][field]["@id"] == nodes["Person"]["@id"]
    summary = html.partition("<noscript>")[2].partition("</noscript>")[0]
    assert "<!-- finaudit:leaderboard:start -->" in summary
    assert summary.count("<table ") == 3
    assert "/data/step2_twin_pairs.json" in summary
    llms_index = (PUBLIC / "llms.txt").read_text(encoding="utf-8")
    llms_full = (PUBLIC / "llms-full.txt").read_text(encoding="utf-8")
    core_labels = [*twin_modes, "FinAudit-Benchmark", "Silent Failure Rate", "Pair-Joint Accuracy", "SHA-256"]
    comparison_labels = ["FinQA", "FinanceBench", "DocFinQA", "FinBen", "Vals AI Finance Agent"]
    for text in (summary, llms_index, llms_full):
        for label in core_labels:
            assert label in text
    assert "llms-full.txt" in llms_index
    for text in (summary, llms_full):
        for label in comparison_labels:
            assert label in text
    for text in (llms_index, llms_full, linked_data):
        assert "8 global" not in text and "Adversarial Forensic Slice results" not in text


def test_deploy_requires_guard_and_orders_proxy_rules():
    config = tomllib.loads((SITE / "netlify.toml").read_text(encoding="utf-8"))
    assert config["build"]["command"] == "npm run build:prod"
    assert [(rule["from"], rule["to"], rule["status"]) for rule in config["redirects"]] == [
        ("/ingest/static/*", "https://us-assets.i.posthog.com/static/:splat", 200),
        ("/ingest/*", "https://us.i.posthog.com/:splat", 200),
    ]
