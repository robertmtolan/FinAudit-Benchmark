#!/usr/bin/env python3
"""Reproducible figure generator for FinAudit-Benchmark NeurIPS preprint."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = Path("/workspace/finaudit-paper")
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

TRACK_A_PATH = ROOT / "data/track_a_results.json"
ADV_SUMMARY_PATH = Path("/workspace/finaudit-adversarial-slice/pilot_results/pilot_summary.json")
ADV_BREAKDOWN_PATH = Path("/workspace/finaudit-adversarial-slice/pilot_results/per_task_breakdown.json")

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman", "serif"],
    "font.size": 8.5,
    "axes.titlesize": 9.1,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.4,
    "xtick.labelsize": 7.7,
    "ytick.labelsize": 7.7,
    "legend.fontsize": 7.4,
    "axes.edgecolor": "#222222",
    "axes.linewidth": 0.7,
    "grid.color": "#E2E2E2",
    "grid.linewidth": 0.5,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

NAVY = "#1B365D"
SLATE = "#4A6B8A"
TEAL = "#2A7B76"
AMBER = "#C47A1C"
CRIMSON = "#A62639"
LIGHT_GRAY = "#F4F5F7"
DARK_TEXT = "#111827"


def make_fig1():
    with open(TRACK_A_PATH) as f:
        track_a = json.load(f)
    with open(ADV_SUMMARY_PATH) as f:
        adv_sum = json.load(f)

    models_a = sorted(track_a["models"], key=lambda m: m["cost_per_1k_tasks_usd"])
    short_names = {
        "DeepSeek V4.1 Flash High": "DeepSeek V4.1 Flash",
        "Kimi K3 Max": "Kimi K3 Max",
        "GLM-5.3 Max": "GLM-5.3 Max",
        "AWS Bedrock Ergo 1.0 Medium": "AWS Ergo 1.0 Med",
        "Composer 2.5 Fast": "Composer 2.5 Fast",
        "Claude Haiku 5.5 Thinking High": "Claude Haiku 5.5",
        "GPT-5.6 Sol High": "GPT-5.6 Sol",
        "Muse Spark 1.3 High": "Muse Spark 1.3",
        "Gemini 4 Argon High": "Gemini 4 Argon",
        "Claude Sonnet 5 Thinking High": "Claude Sonnet 5",
        "GPT-6.3 Astra High": "GPT-6.3 Astra",
        "Claude Opus 5.6 Max": "Claude Opus 5.6",
        "Grok 4.7 Extra High": "Grok 4.7 Extra High",
    }

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(9.4, 3.95), gridspec_kw={"width_ratios": [1.15, 1.05]}
    )
    fig.subplots_adjust(wspace=0.28, left=0.17, right=0.98, top=0.88, bottom=0.15)

    y_pos = np.arange(len(models_a))
    costs = [m["cost_per_1k_tasks_usd"] for m in models_a]
    colors = [TEAL if m["access"] == "open_weights" else SLATE for m in models_a]
    labels = [short_names.get(m["display_name"], m["display_name"]) for m in models_a]

    bars = ax1.barh(y_pos, costs, height=0.66, color=colors, edgecolor="none", zorder=3)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels)
    ax1.set_xlabel("Normalized Cost (USD per 1,000 tasks)")
    ax1.set_title("A. Track A (Curated Excerpts, n = 12): 34.1x Spread")
    ax1.set_xlim(0, 238)
    ax1.grid(axis="x", linestyle="--", zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for bar, c in zip(bars, costs):
        ax1.text(
            c + 3.0, bar.get_y() + bar.get_height() / 2,
            "$%.2f" % c, va="center", ha="left", fontsize=7.2, color=DARK_TEXT
        )

    ax1.text(
        0.97, 0.06,
        "All 13 models (10 labs):\n100% Accuracy, 0.0% SFR\n(oracle-excerpt saturation)",
        transform=ax1.transAxes, ha="right", va="bottom", fontsize=7.2,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=LIGHT_GRAY, edgecolor="#CCCCCC", lw=0.6),
        color=DARK_TEXT,
    )
    leg_a = [
        patches.Patch(color=TEAL, label="Open weights"),
        patches.Patch(color=SLATE, label="Proprietary frontier"),
    ]
    ax1.legend(handles=leg_a, loc="lower right", bbox_to_anchor=(0.98, 0.30), frameon=True, facecolor="white", edgecolor="#DDDDDD")

    # Clean, non-overlapping label positions for Panel B
    arm_order = [
        ("gpt-6.3-astra-high", "B1 GPT-6.3 (Tiered)", TEAL, "o", (8, -42)),
        ("claude-opus-5-6-max", "B1 Opus 5.6 (Tiered)", NAVY, "o", (-72, 18)),
        ("grok-4.7-xhigh", "B1 Grok 4.7 (5% SFR)", CRIMSON, "D", (12, -14)),
        ("gemini-4-argon-high", "B2 Gemini 4 Argon\n(1M Full-Context)", AMBER, "s", (-106, -34)),
    ]

    pareto_keys = ["gpt-6.3-astra-high", "claude-opus-5-6-max", "gemini-4-argon-high"]
    px = [adv_sum["models"][k]["usd_per_1k_tasks"] for k in pareto_keys]
    py = [adv_sum["models"][k]["accuracy"] * 100.0 for k in pareto_keys]
    ax2.plot(px, py, linestyle="--", color="#9CA3AF", linewidth=1.1, zorder=2)

    for key, lbl, col, marker, offset in arm_order:
        m = adv_sum["models"][key]
        x = m["usd_per_1k_tasks"]
        y = m["accuracy"] * 100.0
        ci_lo = y - m["accuracy_ci95"][0] * 100.0
        ci_hi = m["accuracy_ci95"][1] * 100.0 - y
        ax2.errorbar(
            x, y, yerr=[[ci_lo], [ci_hi]],
            fmt=marker, color=col, ecolor=col, elinewidth=1.0, capsize=3.0,
            markersize=6.8, markeredgecolor="white", markeredgewidth=0.6, zorder=4
        )
        ax2.annotate(
            "%s\n%.0f%% | $%.0f/1k" % (lbl, y, x),
            xy=(x, y), xytext=offset, textcoords="offset points",
            fontsize=6.9, color=DARK_TEXT,
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85),
            arrowprops=dict(arrowstyle="-", color="#9CA3AF", lw=0.6),
        )

    ax2.set_title("B. Track C (n = 20): Cost-Safety Frontier")
    ax2.set_xlabel("Normalized Cost (USD per 1,000 tasks)")
    ax2.set_ylabel("Accuracy (%) with 95% Wilson CI")
    ax2.set_xlim(140, 710)
    ax2.set_ylim(64, 108)
    ax2.grid(True, linestyle="--", zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    leg_b = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=NAVY, markersize=6, label="B1 Tiered (0% SFR)"),
        plt.Line2D([0], [0], marker="D", color="w", markerfacecolor=CRIMSON, markersize=6, label="B1 Tiered (5% SFR)"),
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor=AMBER, markersize=6, label="B2 1M Context (0% SFR)"),
    ]
    ax2.legend(handles=leg_b, loc="lower right", frameon=True, facecolor="white", edgecolor="#DDDDDD")

    fig.savefig(FIG_DIR / "fig1_cost_safety_frontier.pdf")
    plt.close(fig)


def make_fig2():
    with open(ADV_BREAKDOWN_PATH) as f:
        tasks = json.load(f)

    arms = ["B2 Gemini 4 Argon", "B1 Opus 5.6", "B1 GPT-6.3", "B1 Grok 4.7"]
    arm_labels = [
        "B2 Gemini 4 Argon\n(1M Full-Context)",
        "B1 Opus 5.6\n(Tiered Routed)",
        "B1 GPT-6.3\n(Tiered Routed)",
        "B1 Grok 4.7\n(Tiered Routed)",
    ]
    cats = [
        ("restatement_reclassification", "Restatement &\nReclass."),
        ("off_bs_vie_covenant", "Off-BS, VIE &\nCovenants"),
        ("gaap_ifrs_reconciliation", "GAAP / IFRS\nReconcil."),
        ("adversarial_abstention", "Adversarial\nAbstention"),
    ]

    overall = {a: {"pass": 0, "fr": 0, "sf": 0} for a in arms}
    mat_pass = np.zeros((len(arms), len(cats)), dtype=int)
    mat_sf = np.zeros((len(arms), len(cats)), dtype=int)
    mat_fr = np.zeros((len(arms), len(cats)), dtype=int)

    for t in tasks:
        ci = [c[0] for c in cats].index(t["category"])
        for ai, a in enumerate(arms):
            r = t["results"][a]
            if r["correct"]:
                overall[a]["pass"] += 1
                mat_pass[ai, ci] += 1
            elif r["silent_failure"]:
                overall[a]["sf"] += 1
                mat_sf[ai, ci] += 1
            else:
                overall[a]["fr"] += 1
                mat_fr[ai, ci] += 1

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(9.2, 3.45), gridspec_kw={"width_ratios": [1.05, 1.15]}
    )
    fig.subplots_adjust(wspace=0.38, left=0.17, right=0.98, top=0.83, bottom=0.22)

    y = np.arange(len(arms))[::-1]
    p_vals = [overall[a]["pass"] for a in arms]
    fr_vals = [overall[a]["fr"] for a in arms]
    sf_vals = [overall[a]["sf"] for a in arms]

    ax1.barh(y, p_vals, height=0.55, color=TEAL, label="Correct Pass / Abstain", zorder=3)
    ax1.barh(y, fr_vals, left=p_vals, height=0.55, color=AMBER, label="False Refusal (Safe)", zorder=3)
    ax1.barh(y, sf_vals, left=np.array(p_vals) + np.array(fr_vals), height=0.55, color=CRIMSON, label="Numeric Silent Failure", zorder=3)

    ax1.set_yticks(y)
    ax1.set_yticklabels(arm_labels)
    ax1.set_xlim(0, 24.5)
    ax1.set_xticks([0, 5, 10, 15, 20])
    ax1.set_xlabel("Tasks (n = 20)")
    ax1.set_title("A. Outcome Composition by Arm")
    ax1.grid(axis="x", linestyle="--", zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for yi, p, fr, sf in zip(y, p_vals, fr_vals, sf_vals):
        sfr_txt = "SFR %.0f%%" % (sf / 20.0 * 100.0)
        ax1.text(20.4, yi, "%d/20\n(%s)" % (p, sfr_txt), va="center", ha="left", fontsize=7.2, color=DARK_TEXT)

    ax1.legend(loc="upper center", bbox_to_anchor=(0.48, -0.24), ncol=3, frameon=False, fontsize=7.1)

    acc_mat = mat_pass / 5.0 * 100.0
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "stark_teal", ["#FDE8E8", "#FEF3C7", "#D1ECE8", "#2A7B76"]
    )
    ax2.imshow(acc_mat, cmap=cmap, vmin=50, vmax=100, aspect="auto")

    ax2.set_xticks(np.arange(len(cats)))
    ax2.set_xticklabels([c[1] for c in cats], fontsize=7.4)
    ax2.set_yticks(np.arange(len(arms)))
    ax2.set_yticklabels([a.replace("B2 ", "").replace("B1 ", "") for a in arms], fontsize=7.5)
    ax2.set_title("B. Category Accuracy (5 tasks per category)")

    for ai in range(len(arms)):
        for ci in range(len(cats)):
            p = mat_pass[ai, ci]
            fr = mat_fr[ai, ci]
            sf = mat_sf[ai, ci]
            txt = "%d/5" % p
            sub = []
            if fr > 0:
                sub.append("%d FR" % fr)
            if sf > 0:
                sub.append("%d SF" % sf)
            if sub:
                txt += "\n(" + ", ".join(sub) + ")"
            txt_color = "white" if p == 5 else DARK_TEXT
            ax2.text(ci, ai, txt, ha="center", va="center", fontsize=7.4, fontweight="bold" if p < 5 else "normal", color=txt_color)

    for edge in ["top", "right", "bottom", "left"]:
        ax2.spines[edge].set_color("#CCCCCC")
        ax2.spines[edge].set_linewidth(0.7)
    ax2.set_xticks(np.arange(-0.5, len(cats), 1), minor=True)
    ax2.set_yticks(np.arange(-0.5, len(arms), 1), minor=True)
    ax2.grid(which="minor", color="white", linestyle="-", linewidth=1.6)
    ax2.tick_params(which="minor", bottom=False, left=False)

    fig.savefig(FIG_DIR / "fig2_adversarial_breakdown.pdf")
    plt.close(fig)


def make_fig3():
    fig, ax = plt.subplots(figsize=(9.4, 3.25))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 38)
    ax.axis("off")

    def draw_box(x, y, w, h, title, body, fc="white", ec=NAVY, lw=1.0, title_col=NAVY):
        box = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.35,rounding_size=0.8",
            facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 1.9, title, ha="center", va="top", fontsize=7.5, fontweight="bold", color=title_col, zorder=4)
        ax.text(x + w / 2, y + h - 4.7, body, ha="center", va="top", fontsize=6.5, color=DARK_TEXT, linespacing=1.28, zorder=4)

    def arrow(x1, y1, x2, y2, color=NAVY, ls="-"):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55", color=color, lw=1.05, linestyle=ls),
            zorder=2
        )

    ax.text(50, 36.2, "Full-Filing Stress Mode v1.2.0: Tiered Routed Architecture (B1) vs. 1M Full-Context Control (B2)",
            ha="center", va="center", fontsize=8.8, fontweight="bold", color=DARK_TEXT)

    draw_box(0.8, 17.5, 15.2, 13.8, "1. Primary Filing",
             "SHA-256 pinned\n<accession>.txt\n60k-518k tokens\nEDGAR/EDINET/DART",
             fc=LIGHT_GRAY, ec="#555555", title_col=DARK_TEXT)

    draw_box(18.8, 17.5, 15.5, 13.8, "2. Ingest & Chunk",
             "Encoding auto-detect\n(UTF-8 / UTF-16LE)\n16k-token windows\n1k-token overlap",
             fc="#F0F5FA", ec=SLATE, title_col=NAVY)

    draw_box(37.1, 17.5, 16.0, 13.8, "3. Stage-1 Scanner",
             "Open-weight model\n(DeepSeek V4.1 Flash)\n268 chunks, 0 errs\n$0.13 / task",
             fc="#EDF7F6", ec=TEAL, title_col=TEAL)

    draw_box(55.9, 17.5, 18.2, 13.8, "4. v1.2.0 Verifier",
             "Verbatim substring\n& digit-boundary gate\n319/323 passed (98.8%)\n0 numeric mutations",
             fc="#FFF9EC", ec=AMBER, lw=1.25, title_col="#9A5B0C")

    draw_box(76.9, 17.5, 22.3, 13.8, "5. Stage-2 Auditor & Scorer",
             "Packed evidence <=12k tok\n(mean 3,043 tok; 50x comp.)\nFrontier auditor -> atomic\nAccuracy, SFR, FRR, Traps",
             fc="#F0F5FA", ec=NAVY, lw=1.15, title_col=NAVY)

    arrow(16.4, 24.4, 18.4, 24.4)
    arrow(34.7, 24.4, 36.7, 24.4)
    arrow(53.5, 24.4, 55.5, 24.4)
    arrow(74.5, 24.4, 76.5, 24.4)

    ax.text(65.0, 14.3, "4 non-verbatim spans rejected; zero corrupted digits reach Stage 2",
            ha="center", va="center", fontsize=6.4, style="italic", color="#9A5B0C")

    # Wide B2 Control box so text fits comfortably inside
    draw_box(16.5, 1.5, 65.0, 9.2, "B2 Control Track: Direct 1M Full-Context Ingestion (Gemini 4 Argon)",
             "Full unexcerpted filing packet passed directly (4.91M input tokens across 20 tasks; $640.24 / 1k tasks).\nEliminates Stage-1 retrieval misses (20/20, 0% SFR) at 1.5x to 2.8x the cost of B1 tiered routing.",
             fc="#FDFBF7", ec=AMBER, lw=0.95, title_col="#9A5B0C")

    ax.plot([8.4, 8.4], [17.1, 6.1], color=AMBER, lw=1.0, linestyle="--", zorder=2)
    arrow(8.4, 6.1, 16.1, 6.1, color=AMBER, ls="--")
    ax.plot([81.9, 88.0], [6.1, 6.1], color=AMBER, lw=1.0, linestyle="--", zorder=2)
    arrow(88.0, 6.1, 88.0, 17.1, color=AMBER, ls="--")

    fig.savefig(FIG_DIR / "fig3_tiered_pipeline.pdf")
    plt.close(fig)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    print("Regenerated all 3 vector PDF figures in", FIG_DIR)
