"""Generate all 10 publication-quality SVG + PNG charts for Stage 11B.9 (B0–B4).

Uses only Python stdlib (SVG) and Pillow (PNG) — zero matplotlib/cairosvg dependency.
Reads measured data strictly from docs/research/evidence/stage-11b9-2027-01-01/.
Refreshes SHA256SUMS.txt across the complete Stage 11B.9 evidence bundle.
"""

from __future__ import annotations

import hashlib
import html
import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b9-2027-01-01"
CHARTS_DIR = BUNDLE_DIR / "charts"
COMP_JSON = BUNDLE_DIR / "untouched_s9_comparative_results.json"
SEM_JSON = BUNDLE_DIR / "untouched_s9_semantic_review_agent_assisted.json"

BG = "#FFFFFF"
PANEL = "#F8F7F4"
GRID = "#E2DFD7"
INK = "#171717"
MUTED = "#5A5852"
GOLD = "#B8860B"
OBSIDIAN = "#1F2937"
TEAL = "#0F766E"
SLATE = "#64748B"
CRIMSON = "#B91C1C"
AMBER = "#D97706"
EMERALD = "#15803D"
SOFT_GREEN = "#DCFCE7"
SOFT_RED = "#FEE2E2"
SOFT_GOLD = "#FEF3C7"


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    cands = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in cands:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


class _Canvas:
    def __init__(self, width: int, height: int) -> None:
        self.w = width
        self.h = height
        self.svg: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Arial, sans-serif">',
            f'<rect width="{width}" height="{height}" fill="{BG}"/>',
        ]
        self.img = Image.new("RGB", (width, height), BG)
        self.draw = ImageDraw.Draw(self.img)

    def rect(
        self, x: float, y: float, w: float, h: float, fill: str, stroke: str | None = None
    ) -> None:
        sc = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
        self.svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(0.0, w):.1f}" '
            f'height="{max(0.0, h):.1f}" fill="{fill}"{sc}/>'
        )
        self.draw.rectangle([x, y, x + max(0.0, w), y + max(0.0, h)], fill=fill, outline=stroke)

    def line(
        self, x1: float, y1: float, x2: float, y2: float, stroke: str, width: int = 1
    ) -> None:
        self.svg.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{width}"/>'
        )
        self.draw.line([x1, y1, x2, y2], fill=stroke, width=width)

    def text(
        self,
        x: float,
        y: float,
        label: str,
        size: int = 13,
        fill: str = INK,
        bold: bool = False,
        anchor: str = "start",
    ) -> None:
        esc = html.escape(label)
        wt = "700" if bold else "400"
        self.svg.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{wt}" '
            f'fill="{fill}" text-anchor="{anchor}">{esc}</text>'
        )
        fnt = _font(size, bold=bold)
        bx = self.draw.textbbox((0, 0), label, font=fnt)
        tw, th = bx[2] - bx[0], bx[3] - bx[1]
        dx = x - tw / 2 if anchor == "middle" else (x - tw if anchor == "end" else x)
        self.draw.text((dx, y - th * 0.9), label, fill=fill, font=fnt)

    def save(self, stem: str) -> None:
        self.svg.append("</svg>")
        CHARTS_DIR.mkdir(parents=True, exist_ok=True)
        (CHARTS_DIR / f"{stem}.svg").write_text("\n".join(self.svg) + "\n", encoding="utf-8")
        self.img.save(CHARTS_DIR / f"{stem}.png", format="PNG")


def _chrome(c: _Canvas, title: str, subtitle: str, footer: str) -> None:
    c.rect(0, 0, c.w, 6, GOLD)
    c.text(42, 40, title, size=21, fill=INK, bold=True)
    c.text(42, 64, subtitle, size=13, fill=MUTED)
    c.line(42, c.h - 32, c.w - 42, c.h - 32, GRID)
    c.text(42, c.h - 12, footer, size=11, fill=MUTED)


def _bar_chart(
    stem: str,
    title: str,
    subtitle: str,
    cats: list[str],
    series: list[tuple[str, str, list[float]]],
    y_max: float,
    fmt: str,
    footer: str,
) -> None:
    c = _Canvas(1080, 460)
    _chrome(c, title, subtitle, footer)
    lx = 42.0
    for lbl, col, _ in series:
        c.rect(lx, 84, 14, 14, col, stroke=GRID)
        c.text(lx + 20, 96, lbl, size=12, fill=INK)
        lx += 34 + len(lbl) * 7.6
    gx, gy, gw, gh = 84, 118, 954, 266
    c.rect(gx, gy, gw, gh, PANEL, stroke=GRID)
    for i in range(6):
        val = y_max * i / 5.0
        yy = gy + gh - (val / y_max) * gh
        c.line(gx, yy, gx + gw, yy, GRID)
        c.text(gx - 10, yy + 4, f"{val:{fmt}}", size=11, fill=MUTED, anchor="end")
    slot = gw / len(cats)
    ns = len(series)
    bw = min(58.0, (slot * 0.72) / ns)
    gw_grp = bw * ns + (ns - 1) * 5
    for ci, cat in enumerate(cats):
        bx0 = gx + ci * slot + (slot - gw_grp) / 2
        for si, (_, col, vals) in enumerate(series):
            v = vals[ci]
            bh = (v / y_max) * gh
            bx = bx0 + si * (bw + 5)
            by = gy + gh - bh
            c.rect(bx, by, bw, bh, col)
            c.text(bx + bw / 2, by - 6, f"{v:{fmt}}", size=10, fill=INK, anchor="middle")
        c.text(
            gx + ci * slot + slot / 2,
            gy + gh + 22,
            cat,
            size=12,
            fill=INK,
            bold=True,
            anchor="middle",
        )
    c.save(stem)


def _confusion_grid(systems: dict[str, Any]) -> None:
    c = _Canvas(1180, 420)
    _chrome(
        c,
        "Abstention Confusion Matrices — B0 to B4 (Untouched Held-Out S9, n = 80)",
        "Positive class = should_abstain (31 unanswerable/false-premise, 49 non-abstaining)",
        "Source: stage-11b9-2027-01-01/untouched_s9_comparative_results.json "
        "(0 external LLM calls)",
    )
    order = [
        ("B0_stage11b6_exact", "B0 (11B.6)"),
        ("B1_stage11b7_exact", "B1 (11B.7)"),
        ("B2_stage11b8_exact", "B2 (11B.8)"),
        ("B3_simple_lexical_0.25", "B3 (Lex 0.25)"),
        ("B4_stage11b9_full", "B4 (11B.9)"),
    ]
    cw, gap, sx, sy = 206, 16, 42, 98
    for i, (k, lbl) in enumerate(order):
        px = sx + i * (cw + gap)
        a = systems[k]["abstention"]
        c.rect(px, sy, cw, 256, PANEL, stroke=GOLD if k == "B4_stage11b9_full" else GRID)
        c.text(px + cw / 2, sy + 26, lbl, size=13, fill=INK, bold=True, anchor="middle")
        cells = [
            (0, 0, f"TP:{a['tp']}", "Abstain OK", SOFT_GREEN, EMERALD),
            (1, 0, f"FN:{a['fn']}", "Missed", SOFT_RED, CRIMSON),
            (0, 1, f"FP:{a['fp']}", "False Abst.", SOFT_GOLD, AMBER),
            (1, 1, f"TN:{a['tn']}", "Answer OK", SOFT_GREEN, TEAL),
        ]
        bw, bh = 88, 74
        for col, row, v, sub, fill, ink in cells:
            bx = px + 12 + col * (bw + 6)
            by = sy + 44 + row * (bh + 6)
            c.rect(bx, by, bw, bh, fill, stroke=GRID)
            c.text(bx + bw / 2, by + 35, v, size=16, fill=ink, bold=True, anchor="middle")
            c.text(bx + bw / 2, by + 56, sub, size=10, fill=MUTED, anchor="middle")
        c.text(
            px + cw / 2,
            sy + 230,
            f"P={a['precision']:.3f} R={a['recall']:.3f} F1={a['f1']:.3f}",
            size=10,
            fill=INK,
            bold=True,
            anchor="middle",
        )
    c.save("confusion_matrices_b0_b4")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    s = json.loads(COMP_JSON.read_text("utf-8"))["systems"]
    sem = json.loads(SEM_JSON.read_text("utf-8"))
    order = [
        ("B0_stage11b6_exact", "B0 (11B.6)"),
        ("B1_stage11b7_exact", "B1 (11B.7)"),
        ("B2_stage11b8_exact", "B2 (11B.8)"),
        ("B3_simple_lexical_0.25", "B3 (Lex 0.25)"),
        ("B4_stage11b9_full", "B4 (11B.9)"),
    ]
    cats = [lbl for _, lbl in order]
    keys = [k for k, _ in order]

    _bar_chart(
        "abstention_f1_comparison",
        "Abstention F1 Comparison — B0 to B4 (Untouched S9, n = 80)",
        "Hardened benchmark incl. 16 entity-anchored false-premise & 15 pure unanswerable prompts",
        cats,
        [("Abstention F1", GOLD, [s[k]["abstention"]["f1"] for k in keys])],
        1.0,
        ".3f",
        "B4 lifts Abstention F1 by +0.307 over B2 (0.582→0.889) "
        "and +0.673 over B0 (0.216→0.889).",
    )
    _bar_chart(
        "precision_recall_comparison",
        "Abstention Precision & Recall — B0 to B4 (Untouched S9)",
        "Positive class = should_abstain (31 expected abstentions, 49 expected answers)",
        cats,
        [
            ("Precision", TEAL, [s[k]["abstention"]["precision"] for k in keys]),
            ("Recall", GOLD, [s[k]["abstention"]["recall"] for k in keys]),
        ],
        1.0,
        ".3f",
        "B4 is the only system exceeding 0.85 on BOTH Precision (0.875) and Recall (0.903).",
    )
    _bar_chart(
        "retrieval_mrr_comparison",
        "Retrieval MRR & Recall@1 — B0 to B4 (Untouched S9)",
        "49 prompts with non-empty expected_files across 8 untouched repositories",
        cats,
        [
            ("MRR", OBSIDIAN, [s[k]["retrieval"]["mrr"] for k in keys]),
            ("Recall@1", TEAL, [s[k]["retrieval"]["recall_at_1"] for k in keys]),
        ],
        1.0,
        ".3f",
        "B4 keeps B2 ranking (MRR 0.969, R@1 0.684) and beats B3 (MRR 0.939).",
    )
    _bar_chart(
        "answer_coverage_comparison",
        "Answerable-Question Coverage — B0 to B4 (Untouched S9)",
        "Fraction of 49 non-abstaining prompts receiving grounded responses (1 − FAR)",
        cats,
        [("Coverage", EMERALD, [s[k]["answerable_coverage"] for k in keys])],
        1.0,
        ".3f",
        "B4 recovers coverage above 0.900 (0.837 B2 → 0.918 B4) "
        "via metadata & decorator fixes.",
    )
    cm = sem["citation_level_metrics"]
    am = sem["atomic_claim_level_metrics"]
    _bar_chart(
        "unsupported_claim_rate",
        "B4 Citation & Atomic Claim Support Rates (Agent-Assisted S9 Review)",
        "Citation counts (n=90) vs atomic code/static claims (n=152); 0 human raters",
        [
            "Core Cite",
            "Tangential",
            "FP Cite",
            "Non-Core",
            "FP/Atomic",
            "NC/Atomic",
        ],
        [
            (
                "Rate",
                CRIMSON,
                [
                    cm["core_supporting_rate"],
                    cm["tangential_rate"],
                    cm["false_premise_unsupported_rate"],
                    cm["combined_non_core_rate"],
                    am["false_premise_over_atomic_rate"],
                    am["non_core_over_atomic_rate"],
                ],
            )
        ],
        1.0,
        ".3f",
        "0 independent human raters (inter_rater_agreement: N/A). "
        "Do NOT equate citations with atomic claims.",
    )
    _bar_chart(
        "citation_redundancy_comparison",
        "Emitted Citations & Redundant Overlapping Pairs (Untouched S9)",
        "Redundant pair = two citations in the same file with overlapping line intervals",
        cats,
        [
            (
                "Total Citations",
                SLATE,
                [float(s[k]["citation_structural"]["evaluated_citations"]) for k in keys],
            ),
            (
                "Redundant Pairs",
                CRIMSON,
                [
                    float(s[k]["citation_structural"]["redundant_overlapping_pairs"])
                    for k in keys
                ],
            ),
        ],
        300.0,
        ".0f",
        "B2 and B4 completely eliminate overlapping citation redundancy (23 B0 → 14 B1 → 0 B2/B4).",
    )
    _bar_chart(
        "latency_median_p95",
        "Response Latency — Median & p95 in Milliseconds (Untouched S9)",
        "Local deterministic execution on Windows host (0 external LLM network latency)",
        cats,
        [
            ("Median (ms)", OBSIDIAN, [s[k]["latency_ms"]["median"] for k in keys]),
            ("p95 (ms)", AMBER, [s[k]["latency_ms"]["p95"] for k in keys]),
        ],
        150.0,
        ".1f",
        "B4 median (46.6 ms) matches B2 (53.7 ms) & B1 (52.9 ms); "
        "B3 lacks IDF/AST guards.",
    )
    _confusion_grid(s)

    b4_repos = s["B4_stage11b9_full"]["per_repository"]
    _bar_chart(
        "per_repository_performance_b4",
        "Per-Repository Performance — B4 (Frozen Stage 11B.9)",
        "Cluster-aware breakdown across all 8 untouched S9 repositories (10 prompts each)",
        [r["dataset_id"].replace("s9-", "") for r in b4_repos],
        [
            ("MRR", OBSIDIAN, [r["mrr"] for r in b4_repos]),
            ("Recall@1", TEAL, [r["recall_at_1"] for r in b4_repos]),
            ("Abst. Recall", GOLD, [r["abstention"]["recall"] for r in b4_repos]),
        ],
        1.0,
        ".2f",
        "Cluster spread (n=8): MRR 0.917–1.000 (IQR 0.083), "
        "Abst. Recall 0.500–1.000 (IQR 0.063).",
    )
    _bar_chart(
        "false_premise_and_slices_b2_b4",
        "Targeted Hard Slices — B2 vs B4 Accuracy (Untouched S9)",
        "False premise (16), Python decorators (3), Metadata (8), Partial (9)",
        ["False Premise (16)", "Decorators (3)", "Metadata (8)", "Partial (9)"],
        [
            (
                "B2 (11B.8)",
                SLATE,
                [
                    s["B2_stage11b8_exact"]["slice_metrics"][k]["correct"]
                    / s["B2_stage11b8_exact"]["slice_metrics"][k]["total"]
                    for k in ("false_premise", "decorator", "metadata", "partial")
                ],
            ),
            (
                "B4 (11B.9)",
                GOLD,
                [
                    s["B4_stage11b9_full"]["slice_metrics"][k]["correct"]
                    / s["B4_stage11b9_full"]["slice_metrics"][k]["total"]
                    for k in ("false_premise", "decorator", "metadata", "partial")
                ],
            ),
        ],
        1.0,
        ".2f",
        "B4 leaps on False Premise (6%→81%), Decorators (67%→100%), "
        "Metadata (13%→75%); Partial 7/9.",
    )

    sum_lines = [
        f"{_sha256_file(p)}  {p.relative_to(BUNDLE_DIR).as_posix()}"
        for p in sorted(BUNDLE_DIR.rglob("*"))
        if p.is_file() and p.name != "SHA256SUMS.txt"
    ]
    sums_path = BUNDLE_DIR / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sum_lines) + "\n", encoding="utf-8")
    print(f"CHARTS_GENERATED={len(list(CHARTS_DIR.glob('*')))}")
    print(f"BUNDLE_FILES_HASHED={len(sum_lines)}")
    print(f"SHA256SUMS_DIGEST={_sha256_file(sums_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
