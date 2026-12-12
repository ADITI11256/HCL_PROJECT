"""Generate a complete academic & GitHub submission PDF containing problem statement,
solution architecture, reports, embedded images, and all code across every project folder.
"""

from __future__ import annotations

import json
import os
import re
import textwrap
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["text.parse_math"] = False
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PDF_PATH = PROJECT_ROOT / "reports" / "Sales_Performance_Dashboard_Full_Project.pdf"

A4_SIZE = (8.27, 11.69)  # inches
NAVY = "#0F172A"
BLUE = "#2563EB"
SLATE = "#475569"
LIGHT_BG = "#F8FAFC"
BORDER = "#CBD5E1"
CODE_BG = "#F1F5F9"

# Replace emoji glyphs not present in DejaVu fonts
EMOJI_REPLACEMENTS = {
    "📊": "[Dashboard]",
    "📈": "[Trends]",
    "🧹": "[Data Quality]",
    "✅": "[PASS]",
    "▶": ">",
    "↳": "->",
}


def _sanitize(text: str) -> str:
    for k, v in EMOJI_REPLACEMENTS.items():
        text = text.replace(k, v)
    # Strip any remaining high-plane emojis (> U+FFFF) so DejaVu renders cleanly
    return re.sub(r"[\U00010000-\U0010ffff]", "", text)


def _new_page(fig_title: str = "") -> tuple[plt.Figure, plt.Axes]:
    fig = plt.figure(figsize=A4_SIZE)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    if fig_title:
        ax.text(0.06, 0.962, _sanitize(fig_title), fontsize=8.5, fontweight="bold", color=BLUE, family="DejaVu Sans")
        ax.plot([0.06, 0.94], [0.952, 0.952], color=BORDER, linewidth=0.8)
    return fig, ax


def _add_footer(ax: plt.Axes, page_num: int) -> None:
    ax.plot([0.06, 0.94], [0.045, 0.045], color=BORDER, linewidth=0.6)
    ax.text(0.06, 0.028, "Sales Performance Dashboard - Retail & E-Commerce Analytics", fontsize=7.5, color=SLATE, family="DejaVu Sans")
    ax.text(0.94, 0.028, f"Page {page_num}", fontsize=7.5, color=SLATE, ha="right", family="DejaVu Sans")


def _wrap_lines(text: str, width: int) -> list[str]:
    wrapped: list[str] = []
    for raw_line in _sanitize(text).splitlines():
        if not raw_line.strip():
            wrapped.append("")
            continue
        chunks = textwrap.wrap(
            raw_line,
            width=width,
            expand_tabs=True,
            tabsize=4,
            replace_whitespace=False,
            drop_whitespace=False,
            break_long_words=True,
            break_on_hyphens=False,
        )
        wrapped.extend(chunks if chunks else [""])
    return wrapped


def _render_cover_page(pdf: PdfPages) -> int:
    fig, ax = _new_page()
    # Top accent banner
    banner = FancyBboxPatch((0.06, 0.68), 0.88, 0.24, boxstyle="round,pad=0.015,rounding_size=0.02", facecolor=NAVY, edgecolor=NAVY)
    ax.add_patch(banner)
    ax.text(0.09, 0.865, "2ND YEAR B.TECH DATA ANALYTICS CAPSTONE PROJECT", fontsize=9.5, fontweight="bold", color="#93C5FD", family="DejaVu Sans")
    ax.text(0.09, 0.80, "Sales Performance Dashboard", fontsize=22, fontweight="bold", color="#FFFFFF", family="DejaVu Sans")
    ax.text(0.09, 0.755, "Retail and E-Commerce Analytics", fontsize=16, fontweight="bold", color="#E2E8F0", family="DejaVu Sans")
    ax.text(0.09, 0.705, "Complete Project Report: Problem Statement, Solution, Architecture, Visuals & Full Source Code", fontsize=9.5, color="#CBD5E1", family="DejaVu Sans")

    # Verified KPI highlight cards
    cards = [
        ("Raw -> Clean Records", "12,240 -> 11,257", "983 quarantined / excluded"),
        ("Total Net Sales", "$7,684,421.85", "39.26% Gross Profit Margin"),
        ("3-Way Reconciliation", "0.0000% Variance", "CSV = SQL = Power BI (PASS)"),
        ("Automated Test Suite", "22 / 22 Passed", "Includes Live Streamlit AppTest"),
    ]
    for i, (lbl, val, sub) in enumerate(cards):
        col = i % 2
        row = i // 2
        x0 = 0.06 + col * 0.455
        y0 = 0.50 - row * 0.13
        box = FancyBboxPatch((x0, y0), 0.425, 0.105, boxstyle="round,pad=0.008,rounding_size=0.012", facecolor=LIGHT_BG, edgecolor=BORDER, linewidth=1.0)
        ax.add_patch(box)
        ax.text(x0 + 0.02, y0 + 0.075, lbl.upper(), fontsize=8, fontweight="bold", color=BLUE, family="DejaVu Sans")
        ax.text(x0 + 0.02, y0 + 0.042, val, fontsize=13.5, fontweight="bold", color=NAVY, family="DejaVu Sans")
        ax.text(x0 + 0.02, y0 + 0.015, sub, fontsize=8, color=SLATE, family="DejaVu Sans")

    # Tech stack & Contents summary
    info_box = FancyBboxPatch((0.06, 0.10), 0.88, 0.23, boxstyle="round,pad=0.01,rounding_size=0.015", facecolor="#FFFFFF", edgecolor=BORDER, linewidth=1.0)
    ax.add_patch(info_box)
    ax.text(0.085, 0.30, "Document Contents & Technology Stack", fontsize=11, fontweight="bold", color=NAVY, family="DejaVu Sans")
    bullets = [
        "1. Repository & Folder Architecture (all 12+ project folders)",
        "2. Problem Statement, Business Objectives & KPI Definitions",
        "3. Solution Architecture, Oracle Star Schema & Data Quality Findings",
        "4. Exploratory Data Analysis Charts (5 Matplotlib PNG Figures)",
        "5. Testing, 3-Way Reconciliation, Business Insights, Slides, Viva Q&A & Demo Script",
        "6. Complete Source Code Appendix (src/, app/, database/, oracle_sql/, powerbi/, notebooks/, tests/, config/)",
        "Stack: Python (Pandas, NumPy, Matplotlib, Plotly, Streamlit) | Oracle SQL | Power BI (DAX/M)",
    ]
    y = 0.27
    for b in bullets:
        ax.text(0.085, y, f"• {b}", fontsize=8.5, color="#1E293B", family="DejaVu Sans")
        y -= 0.024

    _add_footer(ax, 1)
    pdf.savefig(fig)
    plt.close(fig)
    return 2


def _render_text_pages(
    pdf: PdfPages,
    page_num: int,
    header_title: str,
    section_heading: str,
    body_text: str,
    is_code: bool = False,
) -> int:
    wrap_w = 96 if is_code else 92
    font_family = "DejaVu Sans Mono" if is_code else "DejaVu Sans"
    font_size = 7.4 if is_code else 8.8
    line_step = 0.0145 if is_code else 0.0175

    lines = _wrap_lines(body_text, wrap_w)
    idx = 0
    first_page = True

    while idx < len(lines) or first_page:
        fig, ax = _new_page(header_title)
        y = 0.925

        if first_page:
            ax.text(0.06, y, _sanitize(section_heading), fontsize=12.5, fontweight="bold", color=NAVY, family="DejaVu Sans")
            y -= 0.028
            first_page = False
        else:
            ax.text(0.06, y, _sanitize(f"{section_heading} (cont.)"), fontsize=10, fontweight="bold", color=SLATE, family="DejaVu Sans")
            y -= 0.024

        if is_code:
            # Estimate lines fitting on this page and draw a shaded code container
            max_lines = int((y - 0.065) / line_step)
            chunk = lines[idx : idx + max_lines]
            box_h = max(len(chunk) * line_step + 0.02, 0.04)
            code_box = FancyBboxPatch(
                (0.055, y - box_h + 0.01),
                0.89,
                box_h,
                boxstyle="round,pad=0.005,rounding_size=0.008",
                facecolor=CODE_BG,
                edgecolor=BORDER,
                linewidth=0.6,
            )
            ax.add_patch(code_box)
            y -= 0.008
        else:
            max_lines = int((y - 0.065) / line_step)
            chunk = lines[idx : idx + max_lines]

        for line in chunk:
            color = "#1E293B"
            weight = "bold" if (not is_code and line.lstrip().startswith("#")) else "normal"
            ax.text(0.065 if is_code else 0.06, y, line, fontsize=font_size, fontweight=weight, color=color, family=font_family, va="top")
            y -= line_step

        idx += len(chunk)
        _add_footer(ax, page_num)
        pdf.savefig(fig)
        plt.close(fig)
        page_num += 1
        if idx >= len(lines):
            break

    return page_num


def _render_image_pages(pdf: PdfPages, page_num: int, images_dir: Path) -> int:
    image_files = sorted(images_dir.glob("*.png"))
    if not image_files:
        return page_num

    captions = {
        "01_monthly_sales_trend.png": "Figure 1: Monthly Net Sales & Gross Profit Trend (2024-01 to 2025-12)",
        "02_top_10_products.png": "Figure 2: Top 10 Products Ranked by Total Net Sales",
        "03_regional_sales_comparison.png": "Figure 3: Regional Net Sales Comparison Across E-Commerce & Retail Store",
        "04_category_sales_margin.png": "Figure 4: Category Revenue vs. Gross Profit Margin %",
        "05_data_quality_audit.png": "Figure 5: Data Quality Audit Breakdown (Quarantined, Imputed & Verified Returns)",
    }

    # Place 2 charts per page cleanly
    for i in range(0, len(image_files), 2):
        fig, ax = _new_page("Section 4: Exploratory Data Analysis & Data Quality Visuals")
        if i == 0:
            ax.text(0.06, 0.925, "Generated EDA & Data Quality Charts (docs/images/)", fontsize=13, fontweight="bold", color=NAVY, family="DejaVu Sans")
            slots = [(0.06, 0.49, 0.88, 0.39), (0.06, 0.065, 0.88, 0.39)]
        else:
            slots = [(0.06, 0.50, 0.88, 0.41), (0.06, 0.065, 0.88, 0.41)]

        for slot_idx, img_path in enumerate(image_files[i : i + 2]):
            x, y, w, h = slots[slot_idx]
            cap = captions.get(img_path.name, img_path.name)
            ax.text(x, y + h - 0.018, cap, fontsize=9.5, fontweight="bold", color=NAVY, family="DejaVu Sans")
            img_ax = fig.add_axes([x, y, w, h - 0.032])
            img_ax.imshow(Image.open(img_path))
            img_ax.axis("off")

        _add_footer(ax, page_num)
        pdf.savefig(fig)
        plt.close(fig)
        page_num += 1

    return page_num


def _format_notebook_source(nb_path: Path) -> str:
    data = json.loads(nb_path.read_text(encoding="utf-8"))
    parts: list[str] = []
    for idx, cell in enumerate(data.get("cells", []), start=1):
        ctype = cell.get("cell_type", "code").upper()
        src = "".join(cell.get("source", []))
        parts.append(f"--- [Cell {idx}: {ctype}] ---")
        parts.append(src)
        parts.append("")
    return "\n".join(parts)


def _build_folder_tree_text() -> str:
    skip_dirs = {"__pycache__", ".git", ".pytest_cache", ".ipynb_checkpoints", ".venv", "venv"}
    lines: list[str] = ["sales-performance-dashboard/"]
    for root, dirs, files in os.walk(PROJECT_ROOT):
        dirs[:] = sorted([d for d in dirs if d not in skip_dirs])
        rel_root = Path(root).relative_to(PROJECT_ROOT)
        depth = 0 if rel_root == Path(".") else len(rel_root.parts)
        indent = "    " * depth
        if rel_root != Path("."):
            lines.append(f"{indent[:-4]}|-- {rel_root.name}/")
        for f in sorted(files):
            if f.endswith((".pyc", ".pdf")) or f == ".DS_Store":
                continue
            lines.append(f"{indent}|-- {f}")
    return "\n".join(lines)


def build_full_project_pdf(output_pdf: Path = DEFAULT_PDF_PATH) -> Path:
    """Compile the complete project report, visuals, and all folder code files into one PDF."""
    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    with PdfPages(output_pdf) as pdf:
        page_num = _render_cover_page(pdf)

        # 1. Folder Structure
        page_num = _render_text_pages(
            pdf,
            page_num,
            "Section 1: Complete Project Repository Structure",
            "Project Directory Tree (All Folders & Files)",
            _build_folder_tree_text(),
            is_code=True,
        )

        # 2. Core Problem, Solution, KPI, Star Schema & Documentation
        doc_sections = [
            ("Section 2: Problem Statement & Solution Overview", "README Overview (README.md)", PROJECT_ROOT / "README.md"),
            ("Section 2: Problem Statement", "Problem Statement & Business Context", PROJECT_ROOT / "docs" / "01_problem_statement.md"),
            ("Section 3: Solution Design & KPIs", "Standardized Business KPI Definitions", PROJECT_ROOT / "docs" / "02_kpi_definitions.md"),
            ("Section 3: Database Design", "Star Schema & Entity-Relationship Architecture", PROJECT_ROOT / "docs" / "03_er_diagram_and_star_schema.md"),
            ("Section 3: Data Governance", "Data Quality & Validation Report", PROJECT_ROOT / "docs" / "04_data_quality_report.md"),
            ("Section 3: Analytics Outcomes", "Executive Business Insights & Recommendations", PROJECT_ROOT / "docs" / "05_business_insights.md"),
            ("Section 5: Verification & Reconciliation", "Automated Test Results (22/22 Passed)", PROJECT_ROOT / "reports" / "test_results.md"),
            ("Section 5: Verification & Reconciliation", "3-Way Reconciliation Report (CSV vs SQL vs Power BI)", PROJECT_ROOT / "data" / "reconciliation" / "reconciliation_report.md"),
            ("Section 5: Academic Submission", "Presentation Slide Content", PROJECT_ROOT / "docs" / "07_presentation_slides.md"),
            ("Section 5: Academic Submission", "Viva Questions & Model Answers", PROJECT_ROOT / "docs" / "08_viva_questions_and_answers.md"),
            ("Section 5: Academic Submission", "5-Minute Live Demonstration Script", PROJECT_ROOT / "docs" / "06_demo_video_script.md"),
        ]
        for header, title, path in doc_sections:
            if path.exists():
                page_num = _render_text_pages(pdf, page_num, header, title, path.read_text(encoding="utf-8"), is_code=False)

        # 4. Embedded Images (Matplotlib PNGs)
        page_num = _render_image_pages(pdf, page_num, PROJECT_ROOT / "docs" / "images")

        # 6. Complete Code Appendix across every project folder
        code_groups: list[tuple[str, list[Path]]] = [
            ("Folder: config/ & Root Config", [
                PROJECT_ROOT / "requirements.txt",
                PROJECT_ROOT / ".gitignore",
                PROJECT_ROOT / ".streamlit" / "config.toml",
                PROJECT_ROOT / ".github" / "workflows" / "ci.yml",
                PROJECT_ROOT / "config" / "settings.yaml",
                PROJECT_ROOT / "config" / "db_config.example.env",
                PROJECT_ROOT / "data" / "raw" / "DATASET_INSTRUCTIONS.md",
                PROJECT_ROOT / "reports" / "reconciliation_report.csv",
            ]),
            ("Folder: src/ (Python Modules)", sorted((PROJECT_ROOT / "src").glob("*.py"))),
            ("Folder: app/ (Streamlit SaaS Dashboard)", sorted((PROJECT_ROOT / "app").glob("*.py"))),
            ("Folder: database/ (Oracle SQL Developer Scripts)", sorted((PROJECT_ROOT / "database").iterdir())),
            ("Folder: oracle_sql/ (Automated Warehouse SQL & CTL)", sorted((PROJECT_ROOT / "oracle_sql").iterdir())),
            ("Folder: powerbi/ (Power BI DAX, M Scripts, Theme & Guide)", sorted((PROJECT_ROOT / "powerbi").iterdir())),
            ("Folder: tests/ (Unit & Integration Test Suite)", sorted((PROJECT_ROOT / "tests").glob("*.py"))),
        ]

        for group_header, file_list in code_groups:
            for fpath in file_list:
                if not fpath.is_file():
                    continue
                rel = fpath.relative_to(PROJECT_ROOT)
                content = fpath.read_text(encoding="utf-8")
                page_num = _render_text_pages(
                    pdf,
                    page_num,
                    f"Code Appendix — {group_header}",
                    f"File: {rel}",
                    content,
                    is_code=True,
                )

        # Folder: notebooks/
        for nb_path in sorted((PROJECT_ROOT / "notebooks").glob("*.ipynb")):
            rel = nb_path.relative_to(PROJECT_ROOT)
            nb_text = _format_notebook_source(nb_path)
            page_num = _render_text_pages(
                pdf,
                page_num,
                "Code Appendix — Folder: notebooks/",
                f"Notebook: {rel}",
                nb_text,
                is_code=True,
            )

    return output_pdf


if __name__ == "__main__":
    out = build_full_project_pdf()
    print(f"Generated full project PDF at: {out} ({out.stat().st_size / 1024:.1f} KB)")
