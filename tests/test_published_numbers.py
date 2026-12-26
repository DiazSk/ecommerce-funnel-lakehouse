"""Figures quoted in the docs must exist in the committed results.

Catches the docs drifting from the analysis: every signed figure (+1.42,
−0.21) in these files has to match a difference or interval bound.
"""

import csv
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def published_differences() -> set[str]:
    figures = set()
    for path in (ROOT / "analysis" / "results").glob("*.csv"):
        with path.open(newline="") as f:
            for row in csv.DictReader(f):
                for column in ("diff", "ci_low", "ci_high"):
                    if column in row:
                        points = 100 * float(row[column])
                        figures |= {f"{points:+.1f}", f"{points:+.2f}"}
    return figures


def signed_figures(text: str) -> set[str]:
    return set(re.findall(r"(?<![\w.])[+-]\d+\.\d+", text.replace("−", "-")))


@pytest.mark.parametrize("doc", ["README.md", "MIGRATION.md", "analysis/findings.md"])
def test_every_signed_figure_in_the_docs_is_in_the_results(doc):
    quoted = signed_figures((ROOT / doc).read_text())

    assert quoted, f"{doc} quotes no figures: is the pattern still right?"
    assert quoted <= published_differences()
