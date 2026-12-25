"""Reads the released rows, writes every number and figure of the paper. The estimates and verdicts are those of estimate.py (a copy of src/)."""
import csv
import json
import statistics as st
import sys
from pathlib import Path

from kit.results import Results

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import estimate as E  # noqa: E402

R = Results(HERE / "derived")
rows = list(csv.DictReader((HERE / "data/pulls.csv").open()))
ends = list(csv.DictReader((HERE / "data/ends.csv").open()))
C = json.loads((HERE / "data/counts.json").read_text())
V = json.loads((HERE / "data/validation.json").read_text())
for r in rows:
    r["days"], r["checks_min"] = float(r["days"]), float(r["checks_min"]) if r["checks_min"] else None
    for k in ("seen", "pushes_after", "pushes_after_held"):
        r[k] = int(r[k])
for r in ends:
    r["days"] = float(r["days"])
K, X = C["newcomers' pull requests"], C["before release"]  # X: computed by release.py on the exact records; the columns for it would name repositories
N, G = len(rows), len(E.by_repo(rows))
def put(name, f, unit="", dp=0, says="", rows=rows, scale=1.0):
    lo, hi = E.interval(rows, f)
    k, n = f.kn(rows) if hasattr(f, "kn") else (None, None)
    return R.put(name, f(rows) * scale, lo * scale, hi * scale, k, n, unit, dp, says)


def given(name, key, says):
    x = X[key]
    return R.put(name, x["v"], x["lo"], x["hi"], round(x["v"] * x["n"]), x["n"], "pct", 0, says)


# ---- the sample
for name, v, says in (("n.held", N, "held pull requests by newcomers"), ("n.repos", G, "repositories with a held pull request"), ("n.drawn", C["drawn"], "repositories drawn"),
                      ("n.frame", C["frame"], "repositories in the frame"), ("n.taken", sum(K.values()), "newcomers' pull requests looked at"),
                      ("n.none", K["no-runs"], "newcomers' pull requests without any run of a pull-request workflow"), ("n.not", K["not-held"], "newcomers' pull requests whose checks ran at once"),
                      ("n.unclear", K["unclear"], "pull requests whose first state cannot be read"), ("n.late", K["late"], "pull requests first held less than 30 days ago"),
                      ("n.commit", K["had a commit"], "held pull requests of authors who had a commit before"), ("n.unknown", K["commit not known"], "held pull requests whose author's earlier commits GitHub could not search"),
                      ("n.laterpush", C["first push cannot be read, a later one was held"], "newcomers' pull requests whose first push cannot be read and a later one was held"),
                      ("n.runs", C["runs"], "workflow runs read"), ("n.again", C["runs started again, never held"], "runs started a second time that were never held"),
                      ("n.active", C["drawn repositories with a newcomer's pull request"], "drawn repositories with a newcomer's pull request"),
                      ("told", C["recognisable"]["repositories told by the pages of their pull requests"], "released repositories that public pages of pull requests alone would tell"),
                      ("told.counts", C["recognisable"]["fewest drawn repositories that fit one by its counts"], "fewest drawn repositories that fit a released one by its counts")):
    R.put(name, v, says=says)
assert K["held"] == N
given("gate", "held of those with checks", "share of newcomers' pull requests with checks whose checks were held")

# ---- outcomes
put("never", E.not_started, "pct", 0, "held pull requests whose checks were not started within 30 days")
put("started", E.share(E.started), "pct", 0, "held pull requests whose checks were started within 30 days")
for o in ("nobody", "closed", "merged"):
    put(o, E.share(lambda r, o=o: r["outcome"] == o), "pct", 0, f"held pull requests that were {o} first" if o != "nobody" else "held pull requests for which nothing came in 30 days")
put("ended", E.share(lambda r: r["outcome"] in ("closed", "merged")), "pct", 0, "held pull requests that were closed or merged first")
put("merged.of", E.share(lambda r: r["outcome"] == "merged", lambda r: r["outcome"] == "merged" or E.started(r)), "pct", 0, "merged unchecked among those started or merged")
for d in (1, 3, 7, 14):
    put(f"by{d}", E.share(lambda r, d=d: E.started(r) and r["days"] <= d), "pct", 0, f"held pull requests whose checks were started within {d} days")
put("wait.h", E.wait, "", 0, "median hours from the hold to the start, where checks were started", scale=24)
put("wait.d", E.wait, "", 1, "median days from the hold to the start, where checks were started")
s = [r for r in rows if E.started(r)]
q = st.quantiles([r["days"] * 24 for r in s], n=4)
R.put("wait.q1", q[0], says="lower quartile of the wait in hours", dp=1)
R.put("wait.q3", q[2] / 24, says="upper quartile of the wait in days", dp=1)
put("checks", E.checks, "", 1, "median minutes from the start of the checks to their end")
put("ratio", E.ratio, "", 0, "median wait divided by median length of the checks")
each = lambda rows: st.median([r["days"] * 1440 / r["checks_min"] for r in rows if E.started(r) and r["checks_min"]])
put("ratio.each", each, "", 0, "median over started pull requests of their own wait divided by the length of their own checks")
R.put("checks.n", sum(r["checks_min"] is not None for r in s), says="started pull requests with a known length of checks")
R.put("through", C["started with a newer push that was not held"], says="starts that came with a newer push that was not held")
put("late7", E.late_start, "pct", 0, "started by day 30, of those still held and open after 7 days")
put("late1", E.share(E.started, lambda r: r["days"] > 1), "pct", 0, "started by day 30, of those still held and open after one day")
put("seen", E.seen, "pct", 0, "of those not started, a person other than the author had written before the end")
for o in ("nobody", "closed", "merged"):
    put(f"seen.{o}", E.share(lambda r: r["seen"], lambda r, o=o: r["outcome"] == o), "pct", 0, f"of those that ended as {o}, another person had written before the end")
shut = [r for r in ends if r["outcome"] == "closed"]
R.put("closed.author", sum(r["ended_by"] == "author" for r in shut) / len(shut), k=sum(r["ended_by"] == "author" for r in shut), n=len(shut), unit="pct", says="closed while held, by the author")
R.put("closed.person", sum(r["ended_by"] == "person" for r in shut) / len(shut), k=sum(r["ended_by"] == "person" for r in shut), n=len(shut), unit="pct", says="closed while held, by another person")
R.put("closed.bot", sum(r["ended_by"] == "bot" for r in shut), says="closed while held, by a program")
R.put("later", C["started after day 30"], says="held for 30 days and started afterwards")

# ---- a new push after a start is held again
again = [r | {"outcome": "x", "h": h} for r in rows for h in [1] * r["pushes_after_held"] + [0] * (r["pushes_after"] - r["pushes_after_held"])]
put("again", E.share(lambda r: r["h"]), "pct", 0, "pushes after the first start that were held again", again)
R.put("again.pulls", sum(r["pushes_after"] > 0 for r in rows), says="pull requests with a push after the first start")

# ---- the same share under other choices
loo = [(E.not_started([r for r in rows if r["repo"] != g[0]["repo"]]), g[0]["repo"], len(g)) for g in E.by_repo(rows)]
R.put("loo.lo", min(loo)[0], unit="pct", dp=1, says="lowest share without one repository")
R.put("loo.hi", max(loo)[0], unit="pct", dp=1, says="highest share without one repository")
R.put("most", max(n for _, _, n in loo), says="most held pull requests of one repository")
ones = [E.not_started(E.one_each(rows, lambda r: r["repo"], k)) for k in range(10)]
R.put("one.lo", min(ones), unit="pct", says="lowest of ten draws of one pull request per repository")
R.put("one.hi", max(ones), unit="pct", says="highest of ten draws of one pull request per repository")
slow = [r for r in rows if E.started(r) or r["days"] > 1]
R.put("quick", N - len(slow), says="held pull requests closed or merged within a day")
put("slow", E.not_started, "pct", 0, "not started within 30 days, without those closed or merged within a day", slow)
sets = [("Counted as in the plan", E.not_started, rows), ("Each repository counts the same", E.each_repo_the_same, rows), ("Weighted by what each stands for", "weighted", None),
        ("One per account", "one per account", None), ("Forks that still exist", "forks that still exist", None), ("Without drafts", "without drafts", None),
        ("Later pushes count too *", "with first pushes that cannot be read", None), ("Not ended within a day *", E.not_started, slow)]
bands = [(b, [r for r in rows if r["stars"] == b]) for b in ("500 to 999", "1,000 to 4,999", "5,000 and more")]
forest = [{"group": "Other ways to count"}]
for name, f, sub in sets:
    v, (lo, hi), n = (X[f]["v"], (X[f]["lo"], X[f]["hi"]), X[f]["n"]) if sub is None else (f(sub), E.interval(sub, f), len(sub))
    forest.append({"label": name, "v": 100 * v, "lo": 100 * lo, "hi": 100 * hi, "n": n, "s": 1})
    key = name.split()[0].lower() if name != "Each repository counts the same" else "each"
    R.put(f"alt.{key}", v, lo, hi, n=n, unit="pct", says=f"not started within 30 days: {name}")
forest.append({"group": "By stars of the repository"})
for b, sub in bands:
    lo, hi = E.interval(sub, E.not_started)
    forest.append({"label": b, "v": 100 * E.not_started(sub), "lo": 100 * lo, "hi": 100 * hi, "n": len(sub), "s": 2})
    R.put(f"stars.{b.split()[0].replace(',', '')}", E.not_started(sub), lo, hi, n=len(sub), unit="pct", says=f"not started within 30 days, repositories with {b} stars")
alts = [r for r in forest if "v" in r]
R.put("alt.min", min(r["lo"] for r in alts) / 100, unit="pct", says="lowest interval end of all other choices")
R.put("alt.low", min(r["v"] for r in alts) / 100, unit="pct", says="lowest estimate of all other choices")
R.put("alt.high", max(r["v"] for r in alts) / 100, unit="pct", says="highest estimate of all other choices")
R.figure("choices", {"x": {"min": 0, "max": 100, "ticks": [0, 25, 50, 75, 100], "label": "share not started within 30 days", "unit": "%"}, "value": {"dp": 0, "unit": "%"}, "n_label": "held pull requests", "rows": forest})
g = [sum(E.not_started([r]) for r in b) / len(b) for b in E.by_repo(rows)]
R.put("repo.single", sum(len(b) == 1 and not E.started(b[0]) for b in E.by_repo(rows)), says="repositories with one held pull request, which was not started")
R.put("repo.all", sum(x == 1 for x in g) / len(g), k=sum(x == 1 for x in g), n=len(g), unit="pct", says="repositories in which none of the held pull requests was started")
R.put("repo.none", sum(x == 0 for x in g) / len(g), k=sum(x == 0 for x in g), n=len(g), unit="pct", says="repositories in which every held pull request was started")

# ---- the predictions of the plan
for name, p in E.judge_predictions(rows).items():
    R.put(f"{name}.held", int(p["verdict"] == "held"), says="1 when the prediction held")
    R.put(f"{name}.wrong", int(p["verdict"] == "wrong"), says="1 when the prediction was wrong")
(HERE / "derived").mkdir(exist_ok=True)

# ---- what the records can hide
n = C["no_runs"]
for a in ("fork gone", "fork there", "older half", "newer half"):
    k, m = n.get(f"{a} / none", 0), n.get(f"{a} / all", 0)
    R.put("hidden." + a.replace(" ", "_"), k / m if m else 0, k=k, n=m, unit="pct", says=f"pull requests without any run, {a}")
for key, name in (("first attempts", "v.first"), ("no jobs", "v.jobs")):
    R.put(name, V[key][0], k=V[key][0], n=V[key][1], says=f"check of the records by hand of a program: {key}")
off = [abs(x) for x in V["length of the checks, difference in minutes"]]
R.put("v.length", max(off), n=len(off), dp=1, says="largest difference of the length of the checks, in minutes")

# ---- the script of the advice, tried on projects that are not named
tried = json.loads((HERE / "data/trial.json").read_text())
for name, key in (("trial.projects", "projects"), ("trial.yes", "right"), ("trial.no", "right, not listed"), ("trial.waiting", "waiting pull requests there"), ("trial.missing", "of these missing from that list")):
    R.put(name, tried[key], says=f"trial of the script held: {key}")
assert tried["right"] == tried["listed ones compared with their pages"] and tried["right, not listed"] == tried["open ones not listed compared with their pages"]

# ---- the signature figure
end = {"started": "their checks were started", "closed": "closed; nobody had started them", "merged": "merged; nobody had started them", "nobody": "open, and not started within 30 days"}
say = lambda d: f"{d * 1440:.0f} minutes" if d < 1 / 24 else f"{d * 24:.0f} hours" if d < 2 else f"{d:.0f} days"
upto = lambda d: "up to 1 hour" if d < .05 else "up to 6 hours" if d < .3 else "up to 1 day" if d == 1 else f"{d - 1:.0f} to {d:.0f} days"
lines = [{"head": f"Pull request {r['code']}", "days": r["days"], "state": r["outcome"], "facet": f"{r['stars']} stars", "said": [f"held for {say(r['days'])}"],
          "got": [end[r["outcome"]] + (f"; they took {r['checks_min']:.0f} min" if r["checks_min"] is not None and r["checks_min"] >= 1 else "")]} for r in rows if r["outcome"] in ("started", "nobody")]
lines += [{"head": f"A pull request that was {r['outcome']}", "days": min(r["days"], 30), "state": r["outcome"], "facet": f"{r['stars']} stars", "said": [f"held for {upto(r['days'])}"], "got": [end[r["outcome"]]]} for r in ends]
cases = lines
assert len(cases) == N
cnt = lambda o: sum(r["outcome"] == o for r in rows)
R.figure("waiting", {
    "stamp": "", "unit": f"In {G} repositories, opened from 26 October to 24 November 2026. Closed and merged ones: rounded up, mostly to whole days.",
    "lead": f"{N:,} pull requests by newcomers, all held at first",
    "how": "",
    "from_label": "held", "to_label": "30 days later", "end": 30, "ticks": [0, 1, 7, 14, 21, 30], "pitch": [.13, .25],
    "order": [o for o in ("started", "nobody", "closed", "merged") if cnt(o)], "count": "nobody",
    "groups": [g for g in ({"state": "started", "note": f"Middle case: after {st.median(r['days'] for r in s) * 24:.0f} hours."},
                           {"state": "nobody", "note": "Then GitHub lets the held checks expire."},
                           {"state": "closed", "note": "The pull request ended before anybody started its checks."},
                           {"state": "merged", "note": "The change went in; its held checks had not run."}) if cnt(g["state"])],
    "states": {"started": {"label": "had their checks started", "style": "trace"}, "nobody": {"label": "stayed open, not started in 30 days", "style": "alert"},
               "closed": {"label": "were closed first", "style": "alert"}, "merged": {"label": "were merged first", "style": "alert"}},
    "checks_days": E.checks(rows) / 1440, "checks_label": f"The checks themselves: {E.checks(rows):.1f} minutes",
    "checks_note": "The middle case. On this scale it is thinner than the blue mark.",
    "said_label": "How long the checks were held", "got_label": "What came then", "facet": "Repository", "tally": "{k} of {n} waited the full 30 days", "strong": "said",
    "social": {"lead": f"{N:,} newcomers’ pull requests, one line each: how long their checks were held", "started": "had their checks started", "never": "did not have them started within 30 days"},
    "cases": cases})
R.save()
