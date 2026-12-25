"""From the judged pull requests to the numbers of the paper. A row is a dict with `repo`, `outcome`, `days`, `checks_min`, `weight`,
`account`, `draft`, `fork_gone`, `seen` (a person wrote before the end). Intervals come from drawing whole repositories."""
from __future__ import annotations

import random
import statistics as st

DRAWS = 4000


def by_repo(rows):
    g = {}
    for r in rows:
        g.setdefault(r["repo"], []).append(r)
    return list(g.values())


def interval(rows, f, draws=DRAWS, seed=7):
    """Percentile interval of f over draws of whole repositories. Draws in which f has nothing to say are dropped and counted by the caller."""
    g, rnd, out = by_repo(rows), random.Random(seed), []
    for _ in range(draws):
        v = f([r for b in rnd.choices(g, k=len(g)) for r in b])
        if v is not None:
            out.append(v)
    out.sort()
    return out[int(.025 * len(out))], out[min(len(out) - 1, int(.975 * len(out)))]


def share(of, among=lambda r: True):
    def f(rows):
        n = [r for r in rows if among(r)]
        return sum(of(r) for r in n) / len(n) if n else None
    f.kn = lambda rows: (sum(bool(of(r)) for r in rows if among(r)), sum(1 for r in rows if among(r)))
    return f


started = lambda r: r["outcome"] == "started"
not_started = share(lambda r: r["outcome"] != "started")
nobody = share(lambda r: r["outcome"] == "nobody")
late_start = share(started, lambda r: r["days"] > 7)
seen = share(lambda r: r["seen"], lambda r: r["outcome"] != "started")


def median_of(key, among=lambda r: True):
    def f(rows):
        v = [r[key] for r in rows if among(r) and r.get(key) is not None]
        return st.median(v) if v else None
    return f


wait = median_of("days", started)
checks = median_of("checks_min", started)


def ratio(rows):
    a, b = wait(rows), checks(rows)
    return a * 1440 / b if a is not None and b else None


def each_repo_the_same(rows):
    return st.mean(sum(r["outcome"] != "started" for r in g) / len(g) for g in by_repo(rows))


def weighted(rows):
    return sum(r["weight"] for r in rows if not started(r)) / sum(r["weight"] for r in rows)


def one_each(rows, key, seed):
    rnd, g = random.Random(seed), {}
    for r in rows:
        g.setdefault(key(r), []).append(r)
    return [rnd.choice(sorted(v, key=lambda r: r["code"])) for _, v in sorted(g.items(), key=lambda e: str(e[0]))]


def curve(rows, outcome, days):
    """Share of the pull requests for which `outcome` had come by each day. Nothing is censored, so a count is the estimate."""
    return [sum(r["outcome"] == outcome and r["days"] <= d for r in rows) / len(rows) for d in days]


# ---- the four predictions, in the wording of PLAN.md ----------------------------------------------------------------------
def verdict(lo, hi, bound, below=False):
    if below:
        lo, hi, bound = -hi, -lo, -bound
    return "held" if lo > bound else "wrong" if hi < bound else "no answer"


PREDICTIONS = [
    ("p1", not_started, 1 / 3, False),
    ("p2", ratio, 50, False),
    ("p3", late_start, 1 / 5, True),
    ("p4", seen, 1 / 4, False),
]


def judge_predictions(rows):
    out = {}
    for name, f, bound, below in PREDICTIONS:
        lo, hi = interval(rows, f)
        out[name] = {"v": f(rows), "lo": lo, "hi": hi, "bound": bound, "verdict": verdict(lo, hi, bound, below)}
        if hasattr(f, "kn"):
            out[name]["k"], out[name]["n"] = f.kn(rows)
    return out
