"""Planted truth: pull requests made up with a known fate go in as GitHub would record them, and the known fate must come out."""
import datetime as dt
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from rules import DAY, judge, ts, was_held  # noqa: E402

T0 = ts("2026-10-28T12:00:00Z")
NOW = T0 + 58 * DAY
iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(i, created, fate, at=None, sha="a", closed=None):
    """One run as the API gives it after `fate`."""
    r = {"id": i, "created": iso(created), "started": iso(created), "updated": iso(created), "attempt": 1, "status": "completed", "conclusion": "action_required", "sha": sha}
    if fate == "approved":
        r.update(attempt=2, first="action_required", started=iso(at), second_started=iso(at), updated=iso(at + 600), conclusion="success")
    elif fate == "closed":
        r.update(conclusion="failure", jobs=0, updated=iso(closed + 2))
    elif fate == "expired":
        r.update(conclusion="failure", jobs=0, updated=iso(created + 30 * DAY + at))
    elif fate == "free":
        r.update(conclusion="success", updated=iso(created + 300))
    elif fate == "again":  # an ordinary run that somebody started a second time
        r.update(attempt=2, first="failure", started=iso(at), updated=iso(at + 600), conclusion="success")
    elif fate == "red":
        r.update(conclusion="failure", jobs=3, updated=iso(created + 300))
    elif fate == "broken":  # a workflow file that cannot be read: a failure without jobs, at once
        r.update(conclusion="failure", jobs=0, updated=iso(created + 1))
    return r


def posted(r, n=1):
    """The same run after somebody posted `n` checks into its suite from outside."""
    return r | {"jobs": n}


def pull(runs, closed=None, merged=False):
    return {"created": iso(T0), "closed": iso(closed) if closed else None, "merged": iso(closed) if merged else None, "runs": runs}


def test_each_fate_is_read_back():
    h = T0 + 5
    j = judge(pull([run(1, h, "approved", h + 2 * DAY), run(2, h, "approved", h + 2 * DAY + 1)]), NOW)
    assert (j["kind"], j["outcome"], round(j["days"], 6), j["checks_min"]) == ("held", "started", 2, 601 / 60)
    for left in ("still", "expired"):
        j = judge(pull([run(1, h, left, 200)]), NOW)
        assert (j["outcome"], j["days"]) == ("nobody", 30)
    j = judge(pull([run(1, h, "expired", 3800)]), NOW)  # the clocks changed in between
    assert j["outcome"] == "nobody"
    c = h + 4 * DAY
    assert judge(pull([run(1, h, "closed", closed=c)], c), NOW)["outcome"] == "closed"
    j = judge(pull([run(1, h, "closed", closed=c)], c, True), NOW)
    assert (j["outcome"], round(j["days"], 6)) == ("merged", 4)


def test_a_second_start_is_no_approval():
    assert judge(pull([run(1, T0 + 5, "again", T0 + 3 * DAY)]), NOW)["kind"] == "not-held"
    assert was_held(run(1, T0, "again", T0 + 9), None) is False


def test_ordinary_results_are_not_held():
    for fate in ("free", "red"):
        assert judge(pull([run(1, T0 + 5, fate)]), NOW)["kind"] == "not-held"
    assert judge(pull([run(1, T0 + 5, "broken")]), NOW)["kind"] == "unclear"
    assert judge(pull([]), NOW)["kind"] == "no-runs"


def test_a_newer_push_is_neither_a_start_nor_an_end():
    h = T0 + 5
    j = judge(pull([run(1, h, "still"), run(2, h + DAY, "still", sha="b"), run(3, h + 6 * DAY, "approved", h + 8 * DAY, sha="c")]), NOW)
    assert (j["outcome"], round(j["days"], 6), len(j["pushes"])) == ("started", 8, 3)
    j = judge(pull([run(1, h, "still"), run(2, h + 3 * DAY, "free", sha="b")]), NOW)  # the newer push was let through
    assert (j["outcome"], round(j["days"], 6), j["by_new_run"]) == ("started", 3, True)


def test_the_first_event_counts():
    h = T0 + 5
    j = judge(pull([run(1, h, "approved", h + 35 * DAY)]), NOW)
    assert j["outcome"] == "nobody" and j["later_start"]
    j = judge(pull([run(1, h, "approved", h + DAY)], h + 2 * DAY, True), NOW)
    assert j["outcome"] == "started"
    assert judge(pull([run(1, NOW - 9 * DAY, "still")]), NOW)["kind"] == "late"


def test_who_is_in_the_group_does_not_hang_on_the_outcome():
    """The same held pull request under every fate: always in the group."""
    rnd = random.Random(1)
    for _ in range(500):
        h = T0 + rnd.uniform(2, 60)
        n, c = rnd.randint(1, 6), h + rnd.uniform(60, 29 * DAY)
        for fate in ("approved", "closed", "expired", "still"):
            p = pull([run(i, h + i * .5, fate, c if fate == "approved" else rnd.uniform(0, 4000), closed=c) for i in range(n)], c if fate == "closed" else None)
            assert judge(p, NOW)["kind"] == "held", fate


def test_a_check_posted_from_outside_does_not_open_the_gate():
    """Found by a review: one posted check made held pull requests look as if they had run. The rule before the repair fails here."""
    h, c = T0 + 5, T0 + 4 * DAY
    for fate, close in (("closed", c), ("expired", None)):
        runs = [run(k, h + k * .4, fate, 200, closed=c) for k in range(3)]
        for k in range(3):
            j = judge(pull([posted(r) if i == k else r for i, r in enumerate(runs)], close), NOW)
            assert (j["kind"], j.get("outcome")) == ("held", "nobody" if close is None else "closed")
    first, late = [run(k, h, "expired", 200) for k in range(2)], [run(k, h + DAY, "expired", 200, sha="b") for k in (2, 3)]
    j = judge(pull([*first, late[0], posted(late[1])]), NOW)  # nor is it a start in a later push
    assert j["outcome"] == "nobody" and j["pushes"][1] == {"d": 1, "held": True, "ran_d": None}


def test_a_job_that_waited_for_an_environment_is_no_hold():
    h = T0 + 5
    assert judge(pull([run(1, h, "free"), posted(run(2, h, "expired", 3), 2)]), NOW)["kind"] == "not-held"
    assert judge(pull([posted(run(2, h, "expired", 3), 2)]), NOW)["kind"] == "not-held"


def test_a_first_push_that_cannot_be_read_is_unclear():
    """The plan: a pull request is held when its first push was, and what cannot be read is counted as unclear."""
    h = T0 + 5
    p = pull([run(1, h, "broken"), run(2, h + DAY, "approved", h + 2 * DAY, sha="b")])
    assert judge(p, NOW) == {"kind": "unclear", "later_push_held": True}
    assert judge(p, NOW, any_push=True)["outcome"] == "started"
    p = pull([run(1, h, "broken"), run(2, h + DAY, "expired", 200)])  # closed and opened again: the same commit, held again
    assert judge(p, NOW)["kind"] == "held"
