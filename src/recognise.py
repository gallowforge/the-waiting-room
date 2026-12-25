"""Which released repositories could be told by somebody who looks at public pages of pull requests, without any record of runs?

The draw is public, so the 800 names are too. For each released repository we count the drawn ones that fit it: the same band of stars, and
for every row a pull request of its own that ended in the same way, in the same step of time, and fits in who had written."""
from rules import DAY, ts

STEPS = (1, 7, 30)  # days; the end of a closed or merged row is released only as one of these
BANDS = [(5000, "5,000 and more"), (1000, "1,000 to 4,999"), (0, "500 to 999")]


def band(stars):
    return next(b for n, b in BANDS if stars >= n)


def step(days):
    return next((s for s in STEPS if days <= s), 99)


def public(rec):
    """What anybody can read on the pages of the newcomers' pull requests of a repository."""
    out = []
    for p in rec["prs"]:
        a, z = ts(p["created"]), ts(p["closed"])
        out.append({"end": ("merged" if p["merged"] else "closed") if z else "open", "days": (z - a) / DAY if z else 999,
                    "wrote": None if "said" not in p else any(w == "person" for _, w in p["said"])})
    return out


def fits(row, q):
    if row["seen"] and q["wrote"] is False:
        return False
    if row["outcome"] in ("closed", "merged"):
        return q["end"] == row["outcome"] and row["days"] in (step(q["days"]), step(q["days"] - .01))  # the hold began a little after the opening
    return q["days"] >= row["days"] - .01


def all_fit(rows, pulls):
    """Can every row get a pull request of its own? (matching in a graph of two sides)"""
    taken = {}

    def give(i, tried):
        for k, q in enumerate(pulls):
            if k not in tried and fits(rows[i], q):
                tried.add(k)
                if k not in taken or give(taken[k], tried):
                    taken[k] = i
                    return True
        return False
    return len(rows) <= len(pulls) and all(give(i, set()) for i in range(len(rows)))


def candidates(rows, recs, codes):
    """For each released repository: how many drawn ones fit by counts alone, and whether everything on the pages leaves the right one alone."""
    drawn = [(band(r["stars"]), public(r), codes[r["id"]]) for r in recs]
    groups = {}
    for r in rows:
        groups.setdefault(r["repo"], []).append(r)
    return {g: (sum(b == rs[0]["stars"] and len(p) >= len(rs) for b, p, _ in drawn), [c for b, p, c in drawn if b == rs[0]["stars"] and all_fit(rs, p)] == [g]) for g, rs in groups.items()}
