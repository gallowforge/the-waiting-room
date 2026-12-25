"""Turns the raw records into the files that are released: rows under codes, without names, numbers, dates or addresses.

    python3 src/release.py        writes paper/the-waiting-room/data/{pulls,ends}.csv and counts.json

What would tell a repository is not in the rows: counts of its pull requests, exact ends, drafts, deleted forks, accounts, weights.
Where the paper needs them, the number is computed here, from the exact records, and stands in counts.json under "before release"."""
import csv
import datetime as dt
import hashlib
import json
import math
import random
import secrets
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import estimate as E
from collect import CAP, drawn
from gh import ROOT
from recognise import band, candidates, step
from rules import DAY, judge, ts

OUT = ROOT / "paper/the-waiting-room/data"


def private_lots():
    """The secret behind the codes. It stays in raw/, which is not released: with a public rule, anybody could turn a code back into a name."""
    f = ROOT / "raw/private-lots.txt"
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return f.read_text()


def load(folder=ROOT / "raw/repos"):
    order = {r["databaseId"]: k for k, r in enumerate(drawn())}
    recs = [json.loads(f.read_text()) for f in folder.glob("*.json")]
    added = json.loads((ROOT / "raw/added.json").read_text())  # see complete.py
    for r in recs:
        for p in r["prs"]:
            p.update(added.get(f"{r['id']}/{p['number']}", {}))
    return sorted(recs, key=lambda r: order[r["id"]])


def up(x, unit):
    """The next step upward: a wait of up to one, seven or thirty days stays one."""
    return math.ceil(round(x / unit, 6)) * unit


def coarse(outcome, days):
    """The time in a released row, in days. Starts: steps of 0.1 hours in the first two days, then whole hours. Closed or merged: 1, 7 or 30."""
    if outcome == "started":
        return round(up(days * 24, .1 if days <= 2 else 1) / 24, 5)
    return 30 if outcome == "nobody" else step(days)


def short(x):
    """Minutes to two digits."""
    return None if x is None else round(x, 1) if x < 9.95 else int(float(f"{x:.2g}"))


def sheet(name, rows):
    with (OUT / f"{name}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    recs = load()
    lots = private_lots()
    rnd = random.Random(lots)
    codes = {r["id"]: f"R{k:04d}" for k, r in enumerate(sorted(recs, key=lambda r: hashlib.sha256(f"{lots}|{r['id']}".encode()).hexdigest()), 1)}
    rows, any_push, both = [], [], []
    c, kinds, no_runs = Counter(), Counter(), Counter()
    middle = ts("2026-11-10T00:00:00Z")
    for rec in recs:
        now = ts(rec["at"]) if rec.get("at") else 0
        new, asked = rec.get("newcomers", 0), rec.get("asked", 0)
        stands = rec.get("people", 0) * new / asked / max(1, min(CAP, new)) if asked else 0
        c["drawn repositories with a newcomer's pull request"] += bool(rec["prs"])
        for p in rec["prs"]:
            j = judge(p, now)
            kind = j["kind"]
            if kind == "held" and p.get("committed"):
                kind = "had a commit"
            elif kind == "held" and p.get("committed") is None:
                kind = "commit not known"
            kinds[kind] += 1
            if kind in ("held", "not-held"):
                both.append({"repo": rec["id"], "outcome": "h" if kind == "held" else "n"})
            if j.get("later_push_held") and p.get("committed") is False:
                k = judge(p, now, any_push=True)
                any_push.append({"repo": rec["id"], "outcome": k["outcome"]})
            if not rec.get("no_workflows"):
                where = ("fork gone" if p["fork_gone"] else "fork there", "older half" if ts(p["created"]) < middle else "newer half")
                no_runs[(where[0], "all")] += 1
                no_runs[(where[1], "all")] += 1
                if kind == "no-runs":
                    no_runs[(where[0], "none")] += 1
                    no_runs[(where[1], "none")] += 1
            again = [r for r in p["runs"] if r["attempt"] > 1]
            c["runs"] += len(p["runs"])
            c["runs started again"] += len(again)
            c["runs started again, never held"] += sum(r.get("first") != "action_required" for r in again)
            if kind != "held":
                continue
            end = j["held_at"] + j["days"] * DAY
            after = [q for q in j["pushes"] if j["outcome"] == "started" and q["d"] > j["days"] + 60 / DAY]
            c["started after day 30"] += j["later_start"] and j["outcome"] == "nobody"
            c["started with a newer push that was not held"] += bool(j.get("by_new_run"))
            rows.append({"repo": rec["id"], "outcome": j["outcome"], "days": j["days"], "checks_min": j.get("checks_min"), "seen": int(any(w == "person" and ts(t) <= end for t, w in p["said"])),
                         "pushes_after": len(after), "pushes_after_held": sum(q["held"] for q in after), "stars": band(rec["stars"]),
                         "draft": p["draft"], "fork_gone": p["fork_gone"], "weight": stands, "account": p["account"], "ended_by": p["ended_by"]})
    # ---- computed on the exact records, because the columns would tell the repository
    rnd.shuffle(rows)
    for k, r in enumerate(rows):
        r["code"] = f"{k:05d}"
    one = {r["code"] for r in E.one_each(rows, lambda r: r["account"], 1)}

    def exact(f, sub):
        lo, hi = E.interval(sub, f)
        return {"v": f(sub), "lo": lo, "hi": hi, "n": len(sub)}
    before = {"held of those with checks": exact(E.share(lambda r: r["outcome"] == "h"), both), "weighted": exact(E.weighted, rows),
              "one per account": exact(E.not_started, [r for r in rows if r["code"] in one]), "forks that still exist": exact(E.not_started, [r for r in rows if not r["fork_gone"]]),
              "without drafts": exact(E.not_started, [r for r in rows if not r["draft"]]), "with first pushes that cannot be read": exact(E.not_started, rows + any_push)}
    # ---- the rows
    n, pulls, ends = Counter(), [], []
    for r in rows:
        g = codes[r["repo"]]
        n[g] += 1
        pulls.append({"code": f"{g}-{n[g]}", "repo": g, "stars": r["stars"], "outcome": r["outcome"], "days": coarse(r["outcome"], r["days"]), "checks_min": short(r["checks_min"]),
                      "seen": r["seen"], "pushes_after": r["pushes_after"], "pushes_after_held": r["pushes_after_held"]})
        if r["outcome"] in ("closed", "merged"):
            ends.append({"stars": r["stars"], "outcome": r["outcome"], "days": 1 / 24 if r["days"] <= 1 / 24 else .25 if r["days"] <= .25 else math.ceil(r["days"]), "ended_by": r["ended_by"]})
    pulls.sort(key=lambda p: (p["repo"], int(p["code"].split("-")[1])))
    ends.sort(key=lambda e: (e["outcome"], e["days"], e["ended_by"], e["stars"]))
    for e in ends:
        e["days"] = round(e["days"], 4)
    OUT.mkdir(parents=True, exist_ok=True)
    sheet("pulls", pulls)
    sheet("ends", ends)
    fit = candidates(pulls, recs, codes)
    size = Counter()
    for rec in recs:
        for k in range(1, len(rec["prs"]) + 1):
            size[f"{band(rec['stars'])} / {k}"] += 1
    notes = json.loads((ROOT / "raw/frame-notes.json").read_text())
    (OUT / "counts.json").write_text(json.dumps({
        "frame": notes["rows"], "drawn": len(recs), "cap": CAP, **c, "newcomers' pull requests": dict(sorted(kinds.items())), "first push cannot be read, a later one was held": len(any_push),
        "no_runs": {" / ".join(k): v for k, v in sorted(no_runs.items())}, "before release": before, "drawn repositories with at least so many newcomers' pull requests": dict(sorted(size.items())),
        "recognisable": {"fewest drawn repositories that fit one by its counts": min(a for a, _ in fit.values()), "repositories told by the pages of their pull requests": sum(told for _, told in fit.values()),
                         "repositories": len(fit)}}, indent=1) + "\n")
    print(len(recs), "repositories,", len(pulls), "held pull requests in", len(fit))


if __name__ == "__main__":
    main()
