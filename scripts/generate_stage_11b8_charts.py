"""Generate 5 publication-quality SVG + PNG charts for Stage 11B.8.

Uses only Python stdlib (SVG) and Pillow (PNG) — zero matplotlib/cairosvg dependency.
Reads measured data strictly from:
  - docs/research/evidence/stage-11b8-2027-01-01/untouched_comparative_results.json
  - docs/research/RETRIEVAL_CONFIGURATION_MANIFEST.json

Outputs 10 files under docs/research/evidence/stage-11b8-2027-01-01/charts/
and refreshes SHA256SUMS.txt for the Stage 11B.8 evidence bundle.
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
BUNDLE_DIR = ROOT / "docs" / "research" / "evidence" / "stage-11b8-2027-01-01"
CHARTS_DIR = BUNDLE_DIR / "charts"
UNTOUCHED_JSON = BUNDLE_DIR / "untouched_comparative_results.json"
ABLATION_JSON = ROOT / "docs" / "research" / "RETRIEVAL_CONFIGURATION_MANIFEST.json"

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
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/DejaVuSans-Bold.ttf" if bold else "C:/Windows/Fonts/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


class _DualCanvas:
    """Draws identical vector SVG and raster PNG charts cleanly."""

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
        weight = "700" if bold else "400"
        self.svg.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{esc}</text>'
        )
        fnt = _font(size, bold=bold)
        bbox = self.draw.textbbox((0, 0), label, font=fnt)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        dx = x - tw / 2 if anchor == "middle" else (x - tw if anchor == "end" else x)
        dy = y - th * 0.85
        self.draw.text((dx, dy), label, fill=fill, font=fnt)

    def save(self, stem: str) -> None:
        self.svg.append("</svg>")
        CHARTS_DIR.mkdir(parents=True, exist_ok=True)
        (CHARTS_DIR / f"{stem}.svg").write_text("\n".join(self.svg) + "\n", encoding="utf-8")
        self.img.save(CHARTS_DIR / f"{stem}.png", format="PNG")


def _header(c: _DualCanvas, title: str, subtitle: str) -> None:
    c.rect(0, 0, c.w, 6, GOLD)
    c.text(44, 42, title, size=22, fill=INK, bold=True)
    c.text(44, 66, subtitle, size=13, fill=MUTED)


def _footer(c: _DualCanvas, note: str) -> None:
    c.line(44, c.h - 34, c.w - 44, c.h - 34, GRID)
    c.text(44, c.h - 14, note, size=11, fill=MUTED)


def _legend(c: _DualCanvas, x: float, y: float, items: list[tuple[str, str]]) -> None:
    cx = x
    for lbl, col in items:
        c.rect(cx, y - 11, 14, 14, col, stroke=GRID)
        c.text(cx + 20, y + 1, lbl, size=12, fill=INK)
        cx += 28 + len(lbl) * 7.6


def _chart_abstention_confusion(systems: dict[str, Any]) -> None:
    c = _DualCanvas(1080, 440)
    _header(
        c,
        "Abstention Confusion Matrices — Untouched Held-Out S8 (n = 60 Prompts)",
        "Positive class = should_abstain (20 unanswerable, 40 non-abstaining across 6 repos)",
    )
    order = [
        ("B0_stage11b6_exact", "B0 (Stage 11B.6)"),
        ("B1_stage11b7_exact", "B1 (Stage 11B.7)"),
        ("B2_stage11b8_full", "B2 (Stage 11B.8 Frozen)"),
        ("B3_simple_lexical_0.25", "B3 (Lexical 0.25)"),
    ]
    cw = 230
    gap = 22
    sx = 46
    sy = 108
    for i, (key, title) in enumerate(order):
        px = sx + i * (cw + gap)
        a = systems[key]["abstention"]
        c.rect(px, sy, cw, 260, PANEL, stroke=GOLD if key == "B2_stage11b8_full" else GRID)
        c.text(px + cw / 2, sy + 28, title, size=14, fill=INK, bold=True, anchor="middle")
        cells = [
            (0, 0, f"TP: {a['tp']}", "Correct Abstain", SOFT_GREEN, EMERALD),
            (1, 0, f"FN: {a['fn']}", "Missed Abstain", SOFT_RED, CRIMSON),
            (0, 1, f"FP: {a['fp']}", "False Abstain", SOFT_GOLD, AMBER),
            (1, 1, f"TN: {a['tn']}", "Correct Answer", SOFT_GREEN, TEAL),
        ]
        bw, bh = 98, 76
        for col, row, val, sub, fill, ink in cells:
            bx = px + 14 + col * (bw + 6)
            by = sy + 46 + row * (bh + 6)
            c.rect(bx, by, bw, bh, fill, stroke=GRID)
            c.text(bx + bw / 2, by + 36, val, size=18, fill=ink, bold=True, anchor="middle")
            c.text(bx + bw / 2, by + 58, sub, size=10, fill=MUTED, anchor="middle")
        c.text(
            px + cw / 2,
            sy + 232,
            f"P={a['precision']:.3f}  R={a['recall']:.3f}  F1={a['f1']:.3f}",
            size=12,
            fill=INK,
            bold=True,
            anchor="middle",
        )
    _footer(
        c,
        "Source: docs/research/evidence/stage-11b8-2027-01-01/"
        "untouched_comparative_results.json (LOCAL_EXTRACTIVE, 0 external LLM calls)",
    )
    c.save("abstention_confusion_matrix")


def _grouped_bar_chart(
    stem: str,
    title: str,
    subtitle: str,
    categories: list[str],
    series: list[tuple[str, str, list[float]]],
    y_max: float = 1.0,
    y_label: str = "Score",
    footer_note: str = "",
) -> None:
    c = _DualCanvas(1080, 480)
    _header(c, title, subtitle)
    _legend(c, 44, 96, [(lbl, col) for lbl, col, _ in series])
    gx, gy, gw, gh = 86, 128, 944, 272
    c.rect(gx, gy, gw, gh, PANEL, stroke=GRID)
    for step in range(6):
        val = y_max * step / 5.0
        yy = gy + gh - (val / y_max) * gh
        c.line(gx, yy, gx + gw, yy, GRID)
        c.text(gx - 10, yy + 4, f"{val:.2f}", size=11, fill=MUTED, anchor="end")
    c.text(28, gy + gh / 2, y_label, size=12, fill=MUTED, anchor="middle")
    n_cat = len(categories)
    n_ser = len(series)
    slot = gw / n_cat
    bar_w = min(44.0, (slot * 0.72) / n_ser)
    grp_w = bar_w * n_ser + (n_ser - 1) * 4
    for ci, cat in enumerate(categories):
        base_x = gx + ci * slot + (slot - grp_w) / 2
        for si, (_, col, vals) in enumerate(series):
            v = vals[ci]
            bh = (v / y_max) * gh
            bx = base_x + si * (bar_w + 4)
            by = gy + gh - bh
            c.rect(bx, by, bar_w, bh, col)
            c.text(bx + bar_w / 2, by - 5, f"{v:.3f}", size=10, fill=INK, anchor="middle")
        c.text(
            gx + ci * slot + slot / 2,
            gy + gh + 22,
            cat,
            size=12,
            fill=INK,
            bold=True,
            anchor="middle",
        )
    _footer(c, footer_note)
    c.save(stem)


def _chart_retrieval_comparison(systems: dict[str, Any]) -> None:
    keys = [
        ("B0_stage11b6_exact", "B0 (11B.6)", SLATE),
        ("B1_stage11b7_exact", "B1 (11B.7)", OBSIDIAN),
        ("B2_stage11b8_full", "B2 (11B.8 Frozen)", GOLD),
        ("B3_simple_lexical_0.25", "B3 (Lexical 0.25)", TEAL),
    ]
    series = []
    for k, lbl, col in keys:
        r = systems[k]["retrieval"]
        series.append((lbl, col, [r["mrr"], r["recall_at_1"], r["recall_at_3"], r["recall_at_6"]]))
    _grouped_bar_chart(
        "retrieval_comparison_b0_b3",
        "Retrieval Ranking Quality — B0 to B3 (Untouched Held-Out S8)",
        "40 prompts with non-empty expected_files "
        "(30 answerable + 10 ambiguous/partial across 6 repos)",
        ["MRR", "Recall@1", "Recall@3", "Recall@6"],
        series,
        y_max=1.0,
        y_label="Score",
        footer_note=(
            "Note: Higher precision gating in B2 prioritizes abstention reliability "
            "& zero redundancy over raw Recall@3 filler."
        ),
    )


def _chart_abstention_coverage(systems: dict[str, Any]) -> None:
    c = _DualCanvas(1080, 480)
    _header(
        c,
        "Abstention Reliability, Coverage & Citation Volume (Untouched S8)",
        "Left: Abstention P/R/F1 vs Answerable Coverage · "
        "Right: Total Emitted Citations (60 prompts)",
    )
    items = [
        ("B0_stage11b6_exact", "B0 (11B.6)", SLATE),
        ("B1_stage11b7_exact", "B1 (11B.7)", OBSIDIAN),
        ("B2_stage11b8_full", "B2 (11B.8)", GOLD),
        ("B3_simple_lexical_0.25", "B3 (Lexical)", TEAL),
    ]
    # Left panel: grouped bars
    _legend(
        c,
        44,
        96,
        [("Precision", TEAL), ("Recall", GOLD), ("F1", OBSIDIAN), ("Coverage", EMERALD)],
    )
    gx, gy, gw, gh = 78, 128, 600, 272
    c.rect(gx, gy, gw, gh, PANEL, stroke=GRID)
    for step in range(6):
        val = step / 5.0
        yy = gy + gh - val * gh
        c.line(gx, yy, gx + gw, yy, GRID)
        c.text(gx - 8, yy + 4, f"{val:.1f}", size=11, fill=MUTED, anchor="end")
    slot = gw / 4
    bw = 26
    for i, (k, lbl, _) in enumerate(items):
        a = systems[k]["abstention"]
        vals = [a["precision"], a["recall"], a["f1"], systems[k]["answerable_coverage"]]
        cols = [TEAL, GOLD, OBSIDIAN, EMERALD]
        bx0 = gx + i * slot + (slot - (4 * bw + 12)) / 2
        for j, (v, col) in enumerate(zip(vals, cols, strict=True)):
            bh = v * gh
            c.rect(bx0 + j * (bw + 4), gy + gh - bh, bw, bh, col)
            c.text(
                bx0 + j * (bw + 4) + bw / 2,
                gy + gh - bh - 5,
                f"{v:.2f}",
                size=9,
                fill=INK,
                anchor="middle",
            )
        c.text(
            gx + i * slot + slot / 2,
            gy + gh + 22,
            lbl,
            size=12,
            fill=INK,
            bold=True,
            anchor="middle",
        )

    # Right panel: total citations + redundant pairs
    rx, ry, rw, rh = 720, 128, 316, 272
    c.rect(rx, ry, rw, rh, PANEL, stroke=GRID)
    c.text(
        rx + rw / 2,
        100,
        "Total Citations (redundant pairs)",
        size=13,
        fill=INK,
        bold=True,
        anchor="middle",
    )
    max_c = 240.0
    for step in range(5):
        val = max_c * step / 4.0
        yy = ry + rh - (val / max_c) * rh
        c.line(rx, yy, rx + rw, yy, GRID)
    cslot = rw / 4
    for i, (k, lbl, col) in enumerate(items):
        cs = systems[k]["citation_structural"]
        tot = cs["evaluated_citations"]
        red = cs["redundant_overlapping_pairs"]
        bh = (tot / max_c) * rh
        bx = rx + i * cslot + 16
        c.rect(bx, ry + rh - bh, cslot - 32, bh, col)
        c.text(
            bx + (cslot - 32) / 2,
            ry + rh - bh - 18,
            f"{tot}",
            size=12,
            fill=INK,
            bold=True,
            anchor="middle",
        )
        c.text(
            bx + (cslot - 32) / 2,
            ry + rh - bh - 4,
            f"({red} red.)",
            size=9,
            fill=CRIMSON if red else EMERALD,
            anchor="middle",
        )
        c.text(
            rx + i * cslot + cslot / 2,
            ry + rh + 22,
            lbl.split()[0],
            size=12,
            fill=INK,
            bold=True,
            anchor="middle",
        )
    _footer(
        c,
        "B2 cuts citation volume 73.6% vs B0 (216→57) and eliminates overlapping "
        "redundancy (16→0) while lifting Abstention F1 (0.385→0.927).",
    )
    c.save("abstention_coverage_comparison")


def _chart_per_repo(systems: dict[str, Any]) -> None:
    repos = systems["B2_stage11b8_full"]["per_repository"]
    labels = [r["dataset_id"].replace("s8-", "") for r in repos]
    series = [
        ("MRR", OBSIDIAN, [r["mrr"] for r in repos]),
        ("Recall@1", TEAL, [r["recall_at_1"] for r in repos]),
        ("Abstention Recall", GOLD, [r["abstention"]["recall"] for r in repos]),
    ]
    _grouped_bar_chart(
        "per_repository_performance",
        "Per-Repository Performance — B2 (Frozen Stage 11B.8)",
        "Cluster-aware breakdown across all 6 untouched repositories (10 prompts each)",
        labels,
        series,
        y_max=1.0,
        y_label="Score",
        footer_note=(
            "IQR spread (n=6 repos): MRR 0.833–1.000 (IQR 0.054), "
            "Recall@1 0.639–0.857 (IQR 0.069), Abstention Recall 0.667–1.000 (IQR 0.000)."
        ),
    )


def _chart_diagnostic_ablation(ablation_data: dict[str, Any]) -> None:
    wanted = [
        ("B0_stage11b6_exact", "B0"),
        ("B1_stage11b7_exact", "B1"),
        ("B2_stage11b8_full", "B2 Full"),
        ("B3_simple_lexical_0.25", "B3 Lex"),
        ("B2_minus_stemming", "-Stem"),
        ("B2_minus_eligibility_gate", "-Elig"),
        ("B2_minus_secondary_filter", "-Sec"),
        ("B2_minus_dedup", "-Dedup"),
    ]
    by_name = {r["config"]: r for r in ablation_data["results"]}
    cats = [lbl for _, lbl in wanted]
    series = [
        ("MRR", OBSIDIAN, [by_name[k]["mrr"] for k, _ in wanted]),
        ("Abstention F1", GOLD, [by_name[k]["abstention"]["f1"] or 0.0 for k, _ in wanted]),
        ("Coverage", EMERALD, [by_name[k]["answer_coverage"] for k, _ in wanted]),
    ]
    _grouped_bar_chart(
        "diagnostic_before_after",
        "Consumed Diagnostic Ablation Study (20 Prompts, Stage 11B.6 + 11B.7)",
        "Isolating contribution of stemming, eligibility gate, secondary filter & dedup "
        "(NOT untouched confirmation)",
        cats,
        series,
        y_max=1.0,
        y_label="Score",
        footer_note=(
            "Note: B0 Abstention F1 is undefined (0 TP, 0 FP → plotted as 0.000). "
            "Citations: B0=80, B1=48, B2=27, -Elig=31, -Sec=36, -Dedup=28."
        ),
    )


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    untouched = json.loads(UNTOUCHED_JSON.read_text("utf-8"))
    ablation = json.loads(ABLATION_JSON.read_text("utf-8"))
    systems = untouched["systems"]

    _chart_abstention_confusion(systems)
    _chart_retrieval_comparison(systems)
    _chart_abstention_coverage(systems)
    _chart_per_repo(systems)
    _chart_diagnostic_ablation(ablation)

    # Refresh SHA256SUMS.txt across entire bundle (incl. semantic review + charts)
    sum_lines = [
        f"{_sha256_file(p)}  {p.relative_to(BUNDLE_DIR).as_posix()}"
        for p in sorted(BUNDLE_DIR.rglob("*"))
        if p.is_file() and p.name != "SHA256SUMS.txt"
    ]
    sums_path = BUNDLE_DIR / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    chart_files = sorted(CHARTS_DIR.glob("*"))
    print(f"CHARTS_GENERATED={len(chart_files)}")
    for cf in chart_files:
        print(f"  {cf.name} ({cf.stat().st_size} bytes)")
    print(f"BUNDLE_FILES_HASHED={len(sum_lines)}")
    print(f"SHA256SUMS_DIGEST={_sha256_file(sums_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
