"""Render the memo's charts from analysis/results/ and analysis/extracts/.

The two comparison charts each show one series: the estimated difference per category with its 95%
CI. A filled dot means the CI excludes zero; a hollow dot means no detectable
change. Shape carries that distinction, so the chart doesn't rely on color.
"""

import csv
from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

HERE = Path(__file__).resolve().parent

# Light-mode palette.
SURFACE = "#fcfcfb"
SERIES = "#2a78d6"
WHISKER = "#86b6ef"  # sequential step 250: lightest step that clears 2:1
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
RULE = "#c3c2b7"


def read(name: str, folder: str = "results") -> list[dict]:
    with (HERE / folder / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def diff_chart(rows, title, subtitle, xlabel, out):
    rows = sorted(rows, key=lambda r: float(r["diff"]))
    y = range(len(rows))
    diff = [100 * float(r["diff"]) for r in rows]
    low = [100 * float(r["ci_low"]) for r in rows]
    high = [100 * float(r["ci_high"]) for r in rows]
    clear = [lo > 0 or hi < 0 for lo, hi in zip(low, high)]

    fig, ax = plt.subplots(figsize=(8, 0.42 * len(rows) + 1.9), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    ax.axvline(0, color=RULE, linewidth=1, zorder=1)
    ax.hlines(y, low, high, color=WHISKER, linewidth=2, zorder=2)
    for yi, d, c in zip(y, diff, clear):
        ax.plot(
            d,
            yi,
            "o",
            markersize=8,
            zorder=3,
            markeredgewidth=2,
            markeredgecolor=SERIES,
            markerfacecolor=SERIES if c else SURFACE,
        )
    for yi, d, h in zip(y, diff, high):
        ax.annotate(
            f"{d:+.1f}",
            (h, yi),
            xytext=(9, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
            color=TEXT_2,
        )

    ax.set_yticks(list(y), [r["category_l1"] for r in rows], color=TEXT, fontsize=9)
    ax.tick_params(axis="x", colors=TEXT_2, labelsize=8)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel(xlabel, color=TEXT_2, fontsize=9)
    ax.grid(axis="x", color=RULE, linewidth=0.5, alpha=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.margins(x=0.12)

    legend = [
        Line2D(
            [],
            [],
            marker="o",
            linestyle="",
            markersize=7,
            markeredgewidth=2,
            markeredgecolor=SERIES,
            markerfacecolor=SERIES,
            label="95% CI excludes 0",
        ),
        Line2D(
            [],
            [],
            marker="o",
            linestyle="",
            markersize=7,
            markeredgewidth=2,
            markeredgecolor=SERIES,
            markerfacecolor=SURFACE,
            label="No detectable change",
        ),
    ]
    ax.legend(
        handles=legend, loc="lower right", frameon=False, fontsize=8, labelcolor=TEXT_2
    )
    head = 0.9 / fig.get_figheight()  # keep ~0.9in for the title block
    fig.tight_layout(rect=(0, 0, 1, 1 - head))
    fig.text(
        0.02,
        1 - 0.3 * head,
        title,
        ha="left",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color=TEXT,
    )
    fig.text(
        0.02,
        1 - 0.72 * head,
        subtitle,
        ha="left",
        va="center",
        fontsize=9,
        color=TEXT_2,
    )
    (HERE / "charts").mkdir(exist_ok=True)
    fig.savefig(HERE / "charts" / out, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    print(f"analysis/charts/{out}")


def tracking_chart() -> None:
    """Buyers with no cart event per day, with every known tracking fault shaded."""
    health = read("tracking_health_daily", "extracts")
    days = [date.fromisoformat(r["event_date"]) for r in health]
    # A share of a handful of buyers means nothing: leave a gap on those days.
    shares = [
        (
            100 * float(r["share_buyers_without_cart"])
            if int(r["buying_sessions"]) >= 1000
            else float("nan")
        )
        for r in health
    ]
    fig, ax = plt.subplots(figsize=(8, 3.4), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    labels = {
        "2019-10-01": "cart events\nmissing",
        "2019-11-14": "purchase\ngap",
        "2020-01-01": "purchases\nmissing",
        "2020-02-10": "purchases\nlogged twice",
        "2020-02-27": "views and\ncarts missing",
        "2020-04-19": "purchases\nmissing",
    }
    for r in read("q5_tracking_incidents"):
        first, last = (date.fromisoformat(r[k]) for k in ("start", "end"))
        half = timedelta(hours=12)
        ax.axvspan(first - half, last + half, color=RULE, alpha=0.4, lw=0)
        ax.annotate(
            labels[r["start"]],
            (first + (last - first) / 2, 103),
            # The two February faults are close: point their labels apart.
            ha={"2020-02-10": "right", "2020-02-27": "left"}.get(r["start"], "center"),
            va="bottom",
            fontsize=7.5,
            color=TEXT_2,
            annotation_clip=False,
        )
    ax.plot(days, shares, color=SERIES, lw=1.8)
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.tick_params(colors=TEXT_2, labelsize=8, length=0)
    ax.grid(axis="y", color=RULE, linewidth=0.5, alpha=0.6)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.set_title(
        "Buying sessions with no cart event, per day (shaded: known tracking faults)",
        loc="left",
        pad=30,
        fontsize=11.5,
        fontweight="bold",
        color=TEXT,
    )
    fig.tight_layout()
    fig.savefig(HERE / "charts" / "q0_cart_tracking.png", dpi=160, facecolor=SURFACE)
    plt.close(fig)
    print("analysis/charts/q0_cart_tracking.png")


def main() -> None:
    diff_chart(
        read("q1_category_black_friday"),
        "Most categories converted better than in the weeks just before",
        "Black Friday week vs Nov 8–24, fully tracked days only · session × category · 95% CI",
        "Difference in purchase rate (percentage points)",
        "q1_purchase_rate_black_friday.png",
    )
    diff_chart(
        read("q2_band_contrast"),
        "Pricier items are usually abandoned less, not more",
        "Abandonment, top price quartile minus bottom, within each category · fully tracked days · 95% CI",
        "Top-quartile minus bottom-quartile abandonment (percentage points)",
        "q2_abandonment_price_band.png",
    )
    tracking_chart()


if __name__ == "__main__":
    main()
