"""What is released tells no repository by its counts, and the numbers can be made from it. The last test needs the private records and is left out without them."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from recognise import STEPS, all_fit, band  # noqa: E402

DATA = ROOT / "paper/the-waiting-room/data"
sheet = lambda name: list(csv.DictReader((DATA / f"{name}.csv").open()))
PULLS, ENDS, COUNTS = sheet("pulls"), sheet("ends"), json.loads((DATA / "counts.json").read_text())
FEWEST = 10  # drawn repositories that must fit every released one by its counts


def test_only_these_files_and_columns_are_released():
    assert {f.name for f in DATA.iterdir()} == {"pulls.csv", "ends.csv", "counts.json", "validation.json", "trial.json"}
    assert list(PULLS[0]) == ["code", "repo", "stars", "outcome", "days", "checks_min", "seen", "pushes_after", "pushes_after_held"]
    assert list(ENDS[0]) == ["stars", "outcome", "days", "ended_by"]


def test_no_repository_can_be_told_by_its_counts():
    """All that is released about a repository is its band of stars and its number of held pull requests, at least so many newcomers' pull requests it must have."""
    size = COUNTS["drawn repositories with at least so many newcomers' pull requests"]
    held = Counter((r["repo"], r["stars"]) for r in PULLS)
    assert len(held) == len({r["repo"] for r in PULLS})  # one band for each repository
    assert min(size[f"{stars} / {n}"] for (_, stars), n in held.items()) >= FEWEST


def test_times_are_coarse():
    for r in PULLS:
        d = float(r["days"])
        if r["outcome"] == "started":
            steps = d * 24 * (10 if d <= 2 else 1)
            assert abs(steps - round(steps)) < .003, r["code"]
        else:
            assert d in STEPS and (r["outcome"] != "nobody" or d == 30)
    assert {float(e["days"]) for e in ENDS} <= {.0417, .25, *range(1, 31)}


def test_the_two_files_agree():
    assert Counter(r["outcome"] for r in PULLS if r["outcome"] in ("closed", "merged")) == Counter(e["outcome"] for e in ENDS)
    for s in STEPS:
        assert sum(r["outcome"] in ("closed", "merged") and float(r["days"]) <= s for r in PULLS) == sum(float(e["days"]) <= s for e in ENDS)


def test_the_search_for_a_repository_finds_one_that_is_there():
    row = lambda o, d, seen=0: {"outcome": o, "days": d, "seen": seen}
    page = lambda e, d, wrote=None: {"end": e, "days": d, "wrote": wrote}
    pages = [page("closed", .4), page("merged", 5), page("open", 999)]
    assert all_fit([row("closed", 1), row("merged", 7), row("nobody", 30)], pages)
    assert not all_fit([row("closed", 1), row("closed", 1)], pages)      # one page cannot serve two rows
    assert not all_fit([row("merged", 1)], pages)                         # another step of time
    assert not all_fit([row("nobody", 30, 1)], [page("open", 999, False)])


@pytest.mark.skipif(not (ROOT / "raw/repos").exists(), reason="needs the private records")
def test_the_table_of_sizes_is_that_of_the_drawn_repositories():
    recs = [json.loads(f.read_text()) for f in (ROOT / "raw/repos").glob("*.json")]
    size = Counter(f"{band(r['stars'])} / {k}" for r in recs for k in range(1, len(r["prs"]) + 1))
    assert dict(size) == COUNTS["drawn repositories with at least so many newcomers' pull requests"] and len(recs) == 800
    names = {r["name"] for r in recs}
    text = "".join(f.read_text() for f in DATA.iterdir())
    assert not [n for n in names if n in text]
