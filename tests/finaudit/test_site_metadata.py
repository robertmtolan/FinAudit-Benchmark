"""Keep the static crawler surfaces aligned with the executable benchmark."""

import json
import tomllib
from pathlib import Path

from finaudit.schema import FailureModeId

SITE = Path(__file__).resolve().parents[2] / "site"
PUBLIC = SITE / "public"


def test_taxonomy_and_comparison_are_available_without_javascript():
    modes = [mode.value for mode in FailureModeId]
    schema = json.loads((PUBLIC / "data/schema.json").read_text(encoding="utf-8"))
    assert modes == schema["$defs"]["FailureModeId"]["enum"]
    html = (SITE / "index.html").read_text(encoding="utf-8")
    linked_data = html.partition('<script type="application/ld+json">')[2].partition("</script>")[0]
    graph = json.loads(linked_data)["@graph"]
    nodes = {node["@type"]: node for node in graph}
    assert nodes["Dataset"]["keywords"] == modes
    assert nodes["Person"]["name"] == "Robert Tolan"
    for kind, field in [("Dataset", "creator"), ("SoftwareSourceCode", "author"), ("ScholarlyArticle", "author")]:
        assert nodes[kind][field]["@id"] == nodes["Person"]["@id"]
    summary = html.partition("<noscript>")[2].partition("</noscript>")[0]
    assert summary.count("<table ") == 2
    guides = [(PUBLIC / name).read_text(encoding="utf-8") for name in ("llms.txt", "llms-full.txt")]
    for text in [summary, *guides]:
        for label in [*modes, "FinAudit-Benchmark", "FinQA", "FinanceBench", "FinBen", "Vals AI Finance Agent",
                      "Silent Failure Rate", "$/1k Audited Tasks", "SHA-256"]:
            assert label in text


def test_deploy_requires_guard_and_orders_proxy_rules():
    config = tomllib.loads((SITE / "netlify.toml").read_text(encoding="utf-8"))
    assert config["build"]["command"] == "npm run build:prod"
    assert [(rule["from"], rule["to"], rule["status"]) for rule in config["redirects"]] == [
        ("/ingest/static/*", "https://us-assets.i.posthog.com/static/:splat", 200),
        ("/ingest/*", "https://us.i.posthog.com/:splat", 200),
    ]
