"""Generate 10 publication-quality pure-Python SVG + Pillow PNG charts for Stage 11B.11."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b11-2027-01-02"
CHART_DIR = OUT_DIR / "charts"

BG = "#0F1115"
CARD = "#171A21"
GRID = "#2A2F3A"
TEXT = "#F3F4F6"
MUTED = "#9CA3AF"
GOLD = "#D4AF37"
BLUE = "#4F8EF7"
TEAL = "#2DD4BF"
RED = "#F87171"
AMBER = "#FBBF24"


def _save_bar_chart(
    filename: str,
    title: str,
    subtitle: str,
    categories: list[str],
    series: list[tuple[str, str, list[float]]],
    max_val: float = 1.0,
    fmt: str = "pct",
) -> None:
    w, h = 980, 520
    pad_l, pad_r, pad_t, pad_b = 80, 40, 100, 95
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    # SVG
    svg: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect x="16" y="16" width="{w - 32}" height="{h - 32}" rx="12" fill="{CARD}" stroke="{GRID}"/>',  # noqa: E501
        f'<text x="40" y="52" font-family="Segoe UI,Arial,sans-serif" font-size="22" font-weight="700" fill="{TEXT}">{title}</text>',  # noqa: E501
        f'<text x="40" y="76" font-family="Segoe UI,Arial,sans-serif" font-size="13" fill="{MUTED}">{subtitle}</text>',  # noqa: E501
    ]
    # Legend
    lx = w - 40
    for name, color, _ in reversed(series):
        tw = len(name) * 7 + 30
        lx -= tw
        svg.append(f'<rect x="{lx}" y="42" width="12" height="12" rx="2" fill="{color}"/>')
        svg.append(
            f'<text x="{lx + 18}" y="53" font-family="Segoe UI,Arial,sans-serif" font-size="12" fill="{TEXT}">{name}</text>'  # noqa: E501
        )

    # PNG
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, w - 16, h - 16], fill=CARD, outline=GRID, width=2)
    draw.text((40, 38), title, fill=TEXT)
    draw.text((40, 62), subtitle, fill=MUTED)

    # Grid lines
    for i in range(6):
        frac = i / 5.0
        yv = pad_t + ph - int(frac * ph)
        val = max_val * frac
        lbl = f"{val * 100:.0f}%" if fmt == "pct" else f"{val:.0f}"
        svg.append(
            f'<line x1="{pad_l}" y1="{yv}" x2="{w - pad_r}" y2="{yv}" stroke="{GRID}" stroke-dasharray="4,4"/>'  # noqa: E501
        )
        svg.append(
            f'<text x="{pad_l - 10}" y="{yv + 4}" text-anchor="end" font-family="Segoe UI,Arial,sans-serif" font-size="11" fill="{MUTED}">{lbl}</text>'  # noqa: E501
        )
        draw.line([(pad_l, yv), (w - pad_r, yv)], fill=GRID, width=1)
        draw.text((18, yv - 6), lbl, fill=MUTED)

    # Bars
    n_cat = max(1, len(categories))
    n_ser = max(1, len(series))
    group_w = pw / n_cat
    bar_w = min(56.0, (group_w * 0.72) / n_ser)
    for ci, cat in enumerate(categories):
        gx = pad_l + ci * group_w + (group_w - bar_w * n_ser) / 2.0
        for si, (_, color, vals) in enumerate(series):
            v = vals[ci] if ci < len(vals) else 0.0
            bh = max(2, int((min(v, max_val) / max(max_val, 1e-9)) * ph))
            bx = int(gx + si * bar_w)
            by = pad_t + ph - bh
            svg.append(
                f'<rect x="{bx}" y="{by}" width="{int(bar_w - 4)}" height="{bh}" rx="3" fill="{color}"/>'  # noqa: E501
            )
            vlbl = f"{v * 100:.1f}%" if fmt == "pct" else f"{v:.1f}"
            svg.append(
                f'<text x="{bx + (bar_w - 4) / 2:.1f}" y="{by - 6}" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="10" fill="{TEXT}">{vlbl}</text>'  # noqa: E501
            )
            draw.rectangle([bx, by, bx + int(bar_w - 4), pad_t + ph], fill=color)
            draw.text((bx, max(pad_t - 14, by - 14)), vlbl, fill=TEXT)
        cx = int(pad_l + ci * group_w + group_w / 2.0)
        svg.append(
            f'<text x="{cx}" y="{pad_t + ph + 24}" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="11" fill="{TEXT}">{cat}</text>'  # noqa: E501
        )
        draw.text((max(pad_l, cx - len(cat) * 3), pad_t + ph + 16), cat, fill=TEXT)

    svg.append(
        f'<text x="40" y="{h - 30}" font-family="Segoe UI,Arial,sans-serif" font-size="10" fill="{MUTED}">CODEMIND AI Stage 11B.11 · Frozen B5 vs Verbatim B4 vs B3 · LOCAL_EXTRACTIVE · ₦0 budget</text>'  # noqa: E501
    )
    svg.append("</svg>")
    (CHART_DIR / f"{filename}.svg").write_text("\n".join(svg), encoding="utf-8")
    img.save(CHART_DIR / f"{filename}.png")


def _save_confusion_matrix(filename: str, b4_cm: dict[str, Any], b5_cm: dict[str, Any]) -> None:
    w, h = 980, 440
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect x="16" y="16" width="{w - 32}" height="{h - 32}" rx="12" fill="{CARD}" stroke="{GRID}"/>',  # noqa: E501
        f'<text x="40" y="52" font-family="Segoe UI,Arial,sans-serif" font-size="22" font-weight="700" fill="{TEXT}">Abstention Confusion Matrices (Untouched 8-Repo Corpus, n=64 Core)</text>',  # noqa: E501
        f'<text x="40" y="76" font-family="Segoe UI,Arial,sans-serif" font-size="13" fill="{MUTED}">Core set excludes 8 partial_evidence and 8 ambiguous prompts (reported separately)</text>',  # noqa: E501
    ]
    img = Image.new("RGB", (w, h), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, w - 16, h - 16], fill=CARD, outline=GRID, width=2)
    draw.text((40, 38), "Abstention Confusion Matrices (B4 vs B5, n=64 Core)", fill=TEXT)

    for idx, (label, cm, accent) in enumerate(
        [("B4 Verbatim (28a4fbb7)", b4_cm, BLUE), ("B5 Frozen (Stage 11B.11)", b5_cm, GOLD)]
    ):
        ox = 90 + idx * 430
        oy = 130
        svg.append(
            f'<text x="{ox + 150}" y="{oy - 16}" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="16" font-weight="700" fill="{accent}">{label}</text>'  # noqa: E501
        )
        draw.text((ox + 70, oy - 24), label, fill=accent)
        cells = [
            (0, 0, f"TP = {cm['tp']}", "#164E3B"),
            (1, 0, f"FN = {cm['fn']}", "#5C1E22"),
            (0, 1, f"FP = {cm['fp']}", "#5C3D14"),
            (1, 1, f"TN = {cm['tn']}", "#1E3A5F"),
        ]
        for col, row, txt, fill in cells:
            x = ox + col * 155
            y = oy + row * 105
            svg.append(
                f'<rect x="{x}" y="{y}" width="145" height="95" rx="8" fill="{fill}" stroke="{GRID}"/>'  # noqa: E501
            )
            svg.append(
                f'<text x="{x + 72}" y="{y + 53}" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="20" font-weight="700" fill="{TEXT}">{txt}</text>'  # noqa: E501
            )
            draw.rectangle([x, y, x + 145, y + 95], fill=fill, outline=GRID, width=2)
            draw.text((x + 38, y + 40), txt, fill=TEXT)
        meta_lbl = f"P={cm['precision']}  R={cm['recall']}  F1={cm['f1']}"
        svg.append(
            f'<text x="{ox + 150}" y="{oy + 235}" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="13" fill="{MUTED}">{meta_lbl}</text>'  # noqa: E501
        )
        draw.text((ox + 40, oy + 225), meta_lbl, fill=MUTED)

    svg.append("</svg>")
    (CHART_DIR / f"{filename}.svg").write_text("\n".join(svg), encoding="utf-8")
    img.save(CHART_DIR / f"{filename}.png")


def main() -> int:
    res = json.loads((OUT_DIR / "real_world_s11_evaluation_results.json").read_text("utf-8"))
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    b3 = res["systems"]["B3_lexical_0.25"]
    b4 = res["systems"]["B4_verbatim_28a4fbb7"]
    b5 = res["systems"]["B5_frozen"]

    # 1. B4 vs B5 vs B3 abstention
    _save_bar_chart(
        "01_b4_vs_b5_abstention",
        "Abstention Metrics: B3 vs B4 vs Frozen B5",
        "Fresh untouched 8-repo real-world corpus (n=64 core binary prompts: 40 answerable, 24 unanswerable/false-premise)",  # noqa: E501
        ["Precision", "Recall", "F1 Score"],
        [
            (
                "B3 Lexical",
                MUTED,
                [
                    b3["core_abstention"]["precision"] or 0.0,
                    b3["core_abstention"]["recall"] or 0.0,
                    b3["core_abstention"]["f1"] or 0.0,
                ],
            ),
            (
                "B4 Verbatim",
                BLUE,
                [
                    b4["core_abstention"]["precision"] or 0.0,
                    b4["core_abstention"]["recall"] or 0.0,
                    b4["core_abstention"]["f1"] or 0.0,
                ],
            ),
            (
                "B5 Frozen",
                GOLD,
                [
                    b5["core_abstention"]["precision"] or 0.0,
                    b5["core_abstention"]["recall"] or 0.0,
                    b5["core_abstention"]["f1"] or 0.0,
                ],
            ),
        ],
    )

    # 2. Controlled (S9) vs Real-World (S10 B4 vs S11 B4/B5)
    _save_bar_chart(
        "02_controlled_vs_real_world",
        "Controlled S9 vs Real-World Generalization",
        "Comparing synthetic S9 (n=80), Stage 11B.10 legacy MIT (n=22, B4), and Stage 11B.11 untouched 8-repo (n=64 core)",  # noqa: E501
        ["S9 B4 (Synthetic)", "S10 B4 (5 MIT)", "S11 B4 (8 Fresh)", "S11 B5 (8 Fresh)"],
        [
            (
                "Precision",
                TEAL,
                [
                    0.9032,
                    1.0,
                    b4["core_abstention"]["precision"] or 0.0,
                    b5["core_abstention"]["precision"] or 0.0,
                ],
            ),
            (
                "Recall",
                BLUE,
                [
                    0.9032,
                    0.30,
                    b4["core_abstention"]["recall"] or 0.0,
                    b5["core_abstention"]["recall"] or 0.0,
                ],
            ),
            (
                "F1 Score",
                GOLD,
                [
                    0.8889,
                    0.4615,
                    b4["core_abstention"]["f1"] or 0.0,
                    b5["core_abstention"]["f1"] or 0.0,
                ],
            ),
        ],
    )

    # 3. False-premise rejection
    _save_bar_chart(
        "03_false_premise_rejection",
        "False-Premise Rejection (n=16 Prompts)",
        "8 false_premise + 8 entity_anchored_false_premise prompts across 8 untouched public repos",
        ["B3 Lexical", "B4 Verbatim", "B5 Frozen"],
        [
            (
                "Rejected (INSUFFICIENT)",
                GOLD,
                [
                    b3["false_premise_rejection"]["rate"],
                    b4["false_premise_rejection"]["rate"],
                    b5["false_premise_rejection"]["rate"],
                ],
            ),
            (
                "Partial Flagged",
                AMBER,
                [
                    b3["false_premise_rejection"]["partial_flagged"] / 16.0,
                    b4["false_premise_rejection"]["partial_flagged"] / 16.0,
                    b5["false_premise_rejection"]["partial_flagged"] / 16.0,
                ],
            ),
            (
                "Accepted as Sufficient",
                RED,
                [
                    b3["false_premise_rejection"]["accepted_as_sufficient"] / 16.0,
                    b4["false_premise_rejection"]["accepted_as_sufficient"] / 16.0,
                    b5["false_premise_rejection"]["accepted_as_sufficient"] / 16.0,
                ],
            ),
        ],
    )

    # 4. Answer coverage
    _save_bar_chart(
        "04_answer_coverage",
        "Answerable-Question Coverage (n=40 Core Answerable)",
        "5 answerable prompts per repo across 8 untouched public repositories",
        ["B3 Lexical", "B4 Verbatim", "B5 Frozen"],
        [
            (
                "Full SUFFICIENT",
                TEAL,
                [
                    b3["answer_coverage_full"],
                    b4["answer_coverage_full"],
                    b5["answer_coverage_full"],
                ],
            ),
            (
                "Any Non-Abstain",
                GOLD,
                [
                    b3["answer_coverage_any_non_abstain"],
                    b4["answer_coverage_any_non_abstain"],
                    b5["answer_coverage_any_non_abstain"],
                ],
            ),
            (
                "Incorrect Abstain",
                RED,
                [
                    b3["incorrect_abstention_rate"],
                    b4["incorrect_abstention_rate"],
                    b5["incorrect_abstention_rate"],
                ],
            ),
        ],
    )

    # 5. Per-repo F1 performance
    rnames = [r["repo_key"].replace("rw11_", "") for r in res["repositories"]]
    _save_bar_chart(
        "05_repository_level_performance",
        "Per-Repository Abstention F1 (B4 vs Frozen B5)",
        "Cluster-aware breakdown across all 8 untouched public repositories (8 core prompts each)",
        rnames,
        [
            ("B4 Verbatim", BLUE, [r["b4_abstention"]["f1"] or 0.0 for r in res["repositories"]]),
            ("B5 Frozen", GOLD, [r["b5_abstention"]["f1"] or 0.0 for r in res["repositories"]]),
        ],
    )

    # 6. Dependency extraction metrics
    dep = b5["dependency_extraction"]
    _save_bar_chart(
        "06_dependency_extraction_metrics",
        "Direct Manifest Dependency Extraction (8 Repos)",
        f"Aggregate TP={dep['tp']}, FP={dep['fp']}, FN={dep['fn']} (PEP 735 [dependency-groups] gap documented separately)",  # noqa: E501
        ["Precision", "Recall", "F1 Score"],
        [("Stage 11B.11 Analyzer", GOLD, [dep["precision"], dep["recall"], dep["f1"]])],
    )

    # 7. Citation reliability
    _save_bar_chart(
        "07_citation_reliability",
        "Citation & Attribution Reliability (n=80 Prompts)",
        "Structural validity, agent-assisted relevance, and provider attribution (0 human raters)",
        ["Struct. Validity", "Agent Relevance", "Provider Attrib."],
        [
            (
                "B4 Verbatim",
                BLUE,
                [
                    b4["citations"]["structural_validity_rate"],
                    b4["citations"]["agent_assisted_relevance_rate"],
                    b4["provider_attribution_accuracy"]["rate"],
                ],
            ),
            (
                "B5 Frozen",
                GOLD,
                [
                    b5["citations"]["structural_validity_rate"],
                    b5["citations"]["agent_assisted_relevance_rate"],
                    b5["provider_attribution_accuracy"]["rate"],
                ],
            ),
        ],
    )

    # 8. Entry-point & metadata accuracy
    ep = res["entrypoint_classification_accuracy"]
    _save_bar_chart(
        "08_entrypoint_classification",
        "Entry-Point & Metadata Query Accuracy (n=8 Repos)",
        f"Top-3 entry-point hits: {ep['hits']}/{ep['total']} · Metadata accuracy B4 vs B5",
        ["Top-3 Entrypoint", "Metadata (n=8)"],
        [
            ("B4 Verbatim", BLUE, [0.0, b4["metadata_accuracy"]["rate"]]),
            ("B5 Frozen", GOLD, [ep["rate"], b5["metadata_accuracy"]["rate"]]),
        ],
    )

    # 9. Latency comparison (ms)
    max_lat = (
        max(b3["latency_ms"]["p95"], b4["latency_ms"]["p95"], b5["latency_ms"]["p95"], 100.0) * 1.15
    )
    _save_bar_chart(
        "09_latency_comparison",
        "Copilot Response Latency (ms, Local Windows Host)",
        "Median and p95 latency across 80 prompts per system (sequential execution)",
        ["B3 Lexical", "B4 Verbatim", "B5 Frozen"],
        [
            (
                "Median ms",
                TEAL,
                [
                    b3["latency_ms"]["median"],
                    b4["latency_ms"]["median"],
                    b5["latency_ms"]["median"],
                ],
            ),
            (
                "p95 ms",
                GOLD,
                [b3["latency_ms"]["p95"], b4["latency_ms"]["p95"], b5["latency_ms"]["p95"]],
            ),
        ],
        max_val=max_lat,
        fmt="num",
    )

    # 10. Confusion matrices
    _save_confusion_matrix("10_confusion_matrices", b4["core_abstention"], b5["core_abstention"])
    print(
        f"GENERATED_CHARTS: {len(list(CHART_DIR.glob('*.svg')))} SVGs, {len(list(CHART_DIR.glob('*.png')))} PNGs"  # noqa: E501
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
