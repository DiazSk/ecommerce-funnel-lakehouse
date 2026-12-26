"""Figures and files the docs point to must exist in the committed repo.

Catches the docs drifting from the analysis: every signed figure (+1.42,
−0.21) in these files has to match a difference or interval bound, and every
relative link has to lead to a tracked file.
"""

import csv
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["README.md", "MIGRATION.md", "analysis/findings.md"]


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


@pytest.mark.parametrize("doc", DOCS)
def test_every_signed_figure_in_the_docs_is_in_the_results(doc):
    quoted = signed_figures((ROOT / doc).read_text())

    assert quoted, f"{doc} quotes no figures: is the pattern still right?"
    assert quoted <= published_differences()


@pytest.mark.parametrize("doc", DOCS)
def test_every_relative_link_in_the_docs_is_a_tracked_file(doc):
    # Tracked, not just present: a gitignored file works locally and 404s on GitHub.
    listing = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True
    )
    tracked = set(listing.stdout.splitlines())
    targets = re.findall(r"\]\(([^)\s#]+)", (ROOT / doc).read_text())
    linked = {
        os.path.normpath(os.path.join(os.path.dirname(doc), target))
        for target in targets
        if "://" not in target
    }

    assert linked, f"{doc} has no relative links: is the pattern still right?"
    assert linked <= tracked
