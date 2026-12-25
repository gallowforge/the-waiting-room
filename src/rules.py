"""The rules of the study, without network or files. Input: one pull request as recorded; output: what became of its checks.

A run was HELD when its first attempt was refused with `action_required`. Three later events rewrite that word, and each
leaves a mark in the record that has nothing to do with the outcome of the checks:
  approved   the run gets a second attempt; the first one still says `action_required`
  closed     closing or merging turns the held run into `failure`, seconds after the close, with no job in it
  expired    30 days after its creation GitHub turns it into `failure`, with no job in it
"No job" is read from a count that also holds checks posted into the run's suite from outside. A run with such a check is told by
the other runs of its push: see `first_states`.
"""
from __future__ import annotations

import datetime as dt

DAY = 86400.0
HORIZON = 30 * DAY   # GitHub's own limit for a held run
CLOSE_SLACK = 30.0   # seconds between a close and the rewriting of the run
EXPIRY = (-300.0, 7200.0)  # seconds around the 30 days: the sweep comes minutes later, and an hour more when the clocks change in between
ONE_PUSH = 10.0      # runs of one commit created within this many seconds belong to one push


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() if s else None


def rewritten(run, closed):
    """Does the time of the last change match a close or the end of the 30 days?"""
    lag = ts(run["updated"]) - ts(run["created"])
    if EXPIRY[0] <= lag - HORIZON <= EXPIRY[1]:
        return "expired"
    if closed and -2 <= ts(run["updated"]) - closed <= CLOSE_SLACK:
        return "closed"
    return None


def was_held(run, closed):
    """True, False, or None when the record cannot say. `first` is the conclusion of attempt 1, `jobs` the number of jobs."""
    if run["attempt"] > 1:
        return None if run.get("first") is None else run["first"] == "action_required"
    if run["conclusion"] == "action_required" or run["status"] == "action_required":
        return True
    if run["conclusion"] in ("failure", "cancelled") and run.get("jobs") == 0:
        return True if run["conclusion"] == "failure" and rewritten(run, closed) else None
    return False


def first_states(runs, closed):
    """was_held for every run, by id. A failed run with something in its suite is held as well when another run of the same push was
    held and both were rewritten in the same seconds: that is the gate, and what lies in the suite was posted there by somebody else.
    Where the other runs of the push worked (a job that waited for an environment, say), it stays a run that began."""
    held = {r["id"]: was_held(r, closed) for r in runs}
    sure = [r for r in runs if r["attempt"] == 1 and held[r["id"]] and r["conclusion"] == "failure"]
    for r in runs:
        if r["attempt"] == 1 and r["conclusion"] == "failure" and r.get("jobs") and rewritten(r, closed) and any(
                q["sha"] == r["sha"] and abs(ts(q["created"]) - ts(r["created"])) <= ONE_PUSH and abs(ts(q["updated"]) - ts(r["updated"])) <= ONE_PUSH for q in sure):
            held[r["id"]] = True
    return held


def ran_at(run, held):
    """The moment the run began to work, or None if it never did."""
    if held:
        return ts(run["second_started"]) if run["attempt"] > 1 else None
    if held is None:
        return None
    return ts(run["started"])


def judge(pr, now, any_push=False):
    """One pull request -> a dict with `kind`:
      no-runs   no run of a pull-request workflow is on record
      not-held  the first push was not held
      late      held, but less than 30 days ago
      unclear   a run whose first state cannot be read decides the case, also when only a later push can be read (`later_push_held`)
      held      and then `outcome`: started | merged | closed | nobody, with `days`, the time from the first hold to it
    `any_push` counts a pull request also when its first push cannot be read and a later one was held; only for the comparison.
    """
    opened, closed = ts(pr["created"]), ts(pr["closed"])
    runs = [r for r in pr["runs"] if ts(r["created"]) >= opened - 60 and (closed is None or ts(r["created"]) <= closed + CLOSE_SLACK)]
    if not runs:
        return {"kind": "no-runs"}
    held = first_states(runs, closed)
    first_held = min((ts(r["created"]) for r in runs if held[r["id"]]), default=None)
    first_any = min(ts(r["created"]) for r in runs)
    if first_held is None:
        return {"kind": "unclear" if all(v is None for v in held.values()) else "not-held"}
    worked_before = [r for r in runs if held[r["id"]] is False and ts(r["created"]) < first_held + ONE_PUSH]
    if worked_before:
        return {"kind": "not-held", "mixed": True}
    first_push = min(runs, key=lambda r: r["created"])["sha"]
    if not any_push and not any(held[r["id"]] for r in runs if r["sha"] == first_push):
        return {"kind": "unclear", "later_push_held": True}
    if now - first_held < HORIZON:
        return {"kind": "late"}
    starts = [(ran_at(r, held[r["id"]]), r["id"]) for r in runs]
    starts = sorted((t, i) for t, i in starts if t is not None and t >= first_held)
    t_start = starts[0][0] if starts else None
    if any(r["attempt"] > 1 and held[r["id"]] is None for r in runs) and t_start is None:
        return {"kind": "unclear"}
    ends = [(first_held + HORIZON, "nobody")]
    if t_start is not None:
        ends.append((t_start, "started"))
    if closed is not None:
        ends.append((max(closed, first_held), "merged" if pr["merged"] else "closed"))
    order = {"started": 0, "merged": 1, "closed": 1, "nobody": 2}
    t, outcome = min(ends, key=lambda e: (e[0], order[e[1]]))
    out = {"kind": "held", "outcome": outcome, "days": (t - first_held) / DAY, "held_at": first_held, "after_open_s": first_held - opened,
           "later_start": t_start is not None and outcome != "started", "gap_other_runs_s": first_held - first_any}
    if outcome == "started":
        out.update(work(runs, held, t_start, starts[0][1]))
    out["pushes"] = pushes(runs, held, first_held)
    return out


def work(runs, held, t0, rid):
    """How long the checks took that were started first: from the start to the last sign of the last run of that push."""
    sha = next(r["sha"] for r in runs if r["id"] == rid)
    ends, full = [], True
    for r in runs:
        s = ran_at(r, held[r["id"]])
        if r["sha"] != sha or s is None or not t0 <= s <= t0 + 300:
            continue
        if (held[r["id"]] and r["attempt"] == 2 or held[r["id"]] is False and r["attempt"] == 1) and r["status"] == "completed":
            ends.append(ts(r["updated"]))
        else:
            full = False
    return {"checks_min": (max(ends) - t0) / 60 if ends else None, "checks_full": full, "checks_runs": len(ends), "by_new_run": held[rid] is False}


def pushes(runs, held, first_held):
    """Every push in order: was it held, did it ever run, and how long after its own hold."""
    out = {}
    for r in sorted(runs, key=lambda r: r["created"]):
        p = out.setdefault(r["sha"], {"at": ts(r["created"]), "held": False, "ran": None})
        if held[r["id"]]:
            p["held"] = True
        s = ran_at(r, held[r["id"]])
        if s is not None:
            p["ran"] = s if p["ran"] is None else min(p["ran"], s)
    return [{"d": (p["at"] - first_held) / DAY, "held": p["held"], "ran_d": None if p["ran"] is None else (p["ran"] - first_held) / DAY}
            for p in sorted(out.values(), key=lambda p: p["at"])]
