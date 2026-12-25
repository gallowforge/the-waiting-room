"""Planted truth for the estimates: repositories with habits of their own, known shares, and a case in which nothing should be found."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
import estimate as E  # noqa: E402


def world(rnd, p_start, spread, repos=250, wait=1.0, check=.01, seen=.4):
    rows = []
    for g in range(repos):
        p = min(1, max(0, rnd.gauss(p_start, spread)))
        for k in range(rnd.randint(1, 8)):
            s = rnd.random() < p
            d = min(29.9, wait * rnd.lognormvariate(0, 1.2)) if s else rnd.choice([30, rnd.uniform(0, 30)])
            rows.append({"repo": g, "code": f"{g}-{k}", "outcome": "started" if s else "nobody" if d == 30 else "closed", "days": d, "weight": 1,
                         "checks_min": check * 1440 * rnd.lognormvariate(0, 1) if s else None, "seen": rnd.random() < seen})
    return rows


def test_the_interval_holds_the_truth():
    hit = 0
    for k in range(60):
        rows = world(random.Random(k), .5, .25)
        lo, hi = E.interval(rows, E.not_started, draws=300, seed=k)
        hit += lo <= .5 <= hi
    assert hit >= 52  # 95% asked for, 60 worlds


def test_no_effect_gives_no_finding():
    """Shares exactly at the limits of the predictions: a finding there would be an error; about 1 in 20 is allowed."""
    wrong = 0
    for k in range(40):
        rows = world(random.Random(100 + k), 2 / 3, .15, seen=.25)
        for f, b in ((E.not_started, 1 / 3), (E.seen, 1 / 4)):
            lo, hi = E.interval(rows, f, draws=300, seed=k)
            wrong += E.verdict(lo, hi, b) != "no answer"
    assert wrong <= 10  # of 80


def test_a_wait_as_long_as_the_checks_is_seen_as_such():
    rows = world(random.Random(5), .6, .2, wait=.01, check=.01)
    lo, hi = E.interval(rows, E.ratio, draws=300)
    assert lo < 1.6 and hi > .6 and E.verdict(lo, hi, 50) == "wrong"


def test_the_verdicts():
    assert [E.verdict(*x) for x in ((.4, .5, 1 / 3), (.1, .2, 1 / 3), (.3, .4, 1 / 3))] == ["held", "wrong", "no answer"]
    assert [E.verdict(*x, below=True) for x in ((.05, .1, .2), (.3, .4, .2), (.1, .3, .2))] == ["held", "wrong", "no answer"]


def test_the_groups_do_not_depend_on_the_outcome():
    """Outcomes dealt out again at random keep the sample and the sizes of all groups; only the outcome shares inside a group may move."""
    rows = world(random.Random(9), .5, .25)
    dealt = [r["outcome"] for r in rows]
    random.Random(1).shuffle(dealt)
    other = [r | {"outcome": o} for r, o in zip(rows, dealt)]
    assert [len(g) for g in E.by_repo(rows)] == [len(g) for g in E.by_repo(other)]
    assert [r["code"] for r in E.one_each(rows, lambda r: r["repo"], 3)] == [r["code"] for r in E.one_each(other, lambda r: r["repo"], 3)]
    assert E.not_started(rows) == E.not_started(other)
