"""Generate high-level Python system architecture diagram for Resume Builder."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "matplotlib_cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt


def draw_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body: str,
    facecolor: str,
) -> None:
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        linewidth=1.6,
        edgecolor="#1E293B",
        facecolor=facecolor,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center", fontsize=11, fontweight="bold", color="#0F172A")
    ax.text(x + w / 2, y + h * 0.36, body, ha="center", va="center", fontsize=9, color="#334155", linespacing=1.4)


def generate_diagram(output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(13, 6.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(
        0.5,
        0.93,
        "RESUME BUILDER (PYTHON) — HIGH-LEVEL SYSTEM ARCHITECTURE | P_101",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#0F172A",
    )

    draw_box(
        ax, 0.04, 0.52, 0.26, 0.29,
        "CLIENT — Jinja2 / HTML5 UI",
        "Dashboard • Resume Builder • Preview\n4 templates • 10 accent colors • Print PDF\nServer-rendered HTML + CSS",
        "#E0ECFF",
    )
    draw_box(
        ax, 0.37, 0.52, 0.26, 0.29,
        "API — Starlette / Uvicorn",
        "JWT + bcrypt Auth • Resume CRUD\nAI enhancement & parsing routes\nMultipart image uploads • REST APIs",
        "#DCFCE7",
    )
    draw_box(
        ax, 0.70, 0.52, 0.26, 0.29,
        "DATA — SQLite & EDA",
        "Users & Resumes tables (SQLite)\n500 x 28 synthetic dataset.csv\nEDA pipeline & data dictionary",
        "#FEF3C7",
    )
    draw_box(
        ax, 0.37, 0.11, 0.26, 0.27,
        "AI & FILE SERVICES",
        "OpenAI/Gemini-compatible httpx client\nOffline Python summary/bullet fallbacks\nRegex resume parser • Local image uploads",
        "#F3E8FF",
    )
    draw_box(
        ax, 0.70, 0.11, 0.26, 0.27,
        "OUTPUT & SHARING",
        "Live template preview\nBrowser Print-to-PDF (@media print)\nPublic/private /preview/<id> links",
        "#FFE4E6",
    )

    arrow_kw = dict(arrowstyle="-|>", lw=1.6, color="#334155", mutation_scale=15)
    ax.annotate("", xy=(0.365, 0.665), xytext=(0.305, 0.665), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.695, 0.665), xytext=(0.635, 0.665), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.50, 0.39), xytext=(0.50, 0.515), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.695, 0.245), xytext=(0.635, 0.245), arrowprops=arrow_kw)

    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return output_path


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "screenshots" / "architecture_python.png"
    generate_diagram(out)
    print(f"Generated {out}")


if __name__ == "__main__":
    main()
