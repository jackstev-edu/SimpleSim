"""Write the two slide figures for the final presentation into docs/figures/.

    python -m scripts.final_figures [--out docs/figures]

dataset_overview.png      rows of simulation data per bracket family (horizontal bars, log axis)
model_comparison_v1.png   median stress and deflection error on the v1 test split, one panel each

Every number is read from files already in the repo; nothing is retrained. Needs matplotlib
(src/models/requirements.txt). The figures are 16:9 at 1920 x 1080 on a white background.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_DATA = ROOT / "docs" / "model_data"
MULTIFAMILY_AUDIT = ROOT / "data" / "processed" / "formal_multifamily_v1" / "audit_summary.json"
OUT = ROOT / "docs" / "figures"

SINGLE_FAMILIES = {"l_bracket_v0": "L-bracket (v0)", "l_bracket_gusset_v1": "Gusseted L-bracket (v1)"}
MODELS = {"power_law": "Power law", "gp": "GP", "autogluon": "AutoGluon"}
METRICS = {"max_stress_mpa": "Peak stress", "max_disp_mm": "Deflection"}

BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e4e4e4"  # one bar colour; text stays in text inks
SIZE_IN, DPI = (16, 9), 120  # 1920 x 1080


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _template_label(key: str) -> str:
    """t03_twin_slot_v1 -> T03 twin slot."""
    code, *words = key.removesuffix("_v1").split("_")
    return f"{code.upper()} {' '.join(words)}"


def dataset_rows() -> list[tuple[str, int]]:
    """(label, rows) per family: v0 and v1 from their benchmark files, the templates from Role 1's audit."""
    rows = [(label, int(_json(MODEL_DATA / f"{key}_benchmark.json")["rows"])) for key, label in SINGLE_FAMILIES.items()]
    counts = _json(MULTIFAMILY_AUDIT)["family_counts"]
    # The multi-family table repeats the 200 v0 runs; count them once.
    rows += [(_template_label(key), int(n)) for key, n in sorted(counts.items()) if key not in SINGLE_FAMILIES]
    return rows


def v1_errors() -> tuple[dict[str, dict[str, float]], int]:
    """Median absolute percent error per metric and model on the v1 test split, and the size of that split."""
    bench = _json(MODEL_DATA / "l_bracket_gusset_v1_benchmark.json")
    by_model = {m["model"]: m["calibrated"] for m in bench["models"]}
    errors = {metric: {model: float(by_model[model][metric]["median_pct"]) for model in MODELS} for metric in METRICS}
    return errors, int(bench["split"]["test"])


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")  # no display needed
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": MUTED,
                         "xtick.color": INK, "ytick.color": INK, "figure.facecolor": "white", "axes.facecolor": "white",
                         "savefig.facecolor": "white"})
    return plt


def _clean(ax, grid_axis: str) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=1)  # recessive hairlines behind the bars
    ax.set_axisbelow(True)


def dataset_overview(path: Path) -> Path:
    plt = _pyplot()
    rows = dataset_rows()
    labels, counts = [r[0] for r in rows], [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=SIZE_IN, dpi=DPI)
    y = range(len(rows))
    ax.barh(y, counts, height=0.58, color=BLUE)
    ax.set_xscale("log")
    ax.set_xlim(10, max(counts) * 2.4)  # room for the value at the tip of the longest bar
    ax.set_yticks(list(y), labels, fontsize=23)
    ax.invert_yaxis()  # v0 at the top, T10 at the bottom
    ax.set_xticks([10, 100, 1000], ["10", "100", "1,000"], fontsize=22)
    ax.minorticks_off()
    ax.tick_params(axis="y", length=0, pad=10)
    ax.set_xlabel("Simulation rows per family (log scale)", fontsize=24, labelpad=14)
    for i, n in enumerate(counts):
        ax.text(n * 1.07, i, f"{n:,}", va="center", ha="left", fontsize=23, fontweight="bold")
    _clean(ax, "x")
    ax.spines["left"].set_visible(False)
    # The title starts at the figure edge, not at the axis, so it cannot run off the right side.
    fig.suptitle(f"Training data: {sum(counts):,} rows across {len(rows)} bracket families",
                 fontsize=31, fontweight="bold", x=0.035, ha="left", y=0.965)
    fig.tight_layout(rect=(0.02, 0.02, 0.98, 0.91))
    fig.savefig(path)
    plt.close(fig)
    return path


def model_comparison_v1(path: Path) -> Path:
    plt = _pyplot()
    errors, n_test = v1_errors()
    # Two panels with their own axes: never two measures on one dual axis.
    fig, axes = plt.subplots(1, 2, figsize=SIZE_IN, dpi=DPI, sharey=True)
    top = max(max(v.values()) for v in errors.values()) * 1.22
    names = list(MODELS.values())
    for ax, (metric, title) in zip(axes, METRICS.items()):
        values = [errors[metric][model] for model in MODELS]
        ax.bar(names, values, width=0.5, color=BLUE)
        for x, v in enumerate(values):
            ax.text(x, v + top * 0.015, f"{v:.2f}%", ha="center", va="bottom", fontsize=27, fontweight="bold")
        ax.set_ylim(0, top)
        ax.set_title(title, fontsize=28, loc="left", pad=16)
        ax.tick_params(axis="x", length=0, pad=12, labelsize=25)
        ax.tick_params(axis="y", labelsize=22, labelleft=True)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
        _clean(ax, "y")
    axes[0].set_ylabel("Median absolute error", fontsize=24, labelpad=14)
    fig.suptitle("Gusseted L-bracket (v1): model error against CalculiX", fontsize=31, fontweight="bold", x=0.035, ha="left", y=0.965)
    fig.text(0.035, 0.03, f"Median absolute percent error on {n_test} held-out test designs. Lower is better.", fontsize=21, color=MUTED)
    fig.tight_layout(rect=(0.02, 0.09, 0.98, 0.91), w_pad=5.0)
    fig.savefig(path)
    plt.close(fig)
    return path


def main(out: Path = OUT) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    return [dataset_overview(out / "dataset_overview.png"), model_comparison_v1(out / "model_comparison_v1.png")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT, help="folder for the two PNG files")
    for written in main(ap.parse_args().out):
        print(written)
