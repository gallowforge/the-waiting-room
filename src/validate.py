"""Checks what the collector takes for granted, against answers it did not ask for: python3 src/validate.py FOLDER N
 1 runs of one push started again in the same moment had the same first attempt (one of them was asked)
 2 runs without a job by GraphQL have none by REST
 3 the length of the checks from the last change of the runs agrees with the end of their last job"""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gh import ROOT, rest
from rules import judge, ts


def main(folder, n):
    rnd, one, two, three = random.Random(11), [], [], []
    for f in sorted(Path(folder).glob("*.json")):
        d = json.loads(f.read_text())
        for p in d["prs"]:
            j = judge(p, time.time())
            one += [(d["name"], r) for r in p["runs"] if r["attempt"] == 2 and not r.get("asked")]
            two += [(d["name"], r) for r in p["runs"] if r.get("jobs") == 0]
            if j.get("outcome") == "started" and j.get("checks_full"):
                t0 = j["held_at"] + j["days"] * 86400
                three.append((d["name"], [r for r in p["runs"] if r.get("second_started") and r["attempt"] == 2 and t0 - 1 <= ts(r["second_started"]) <= t0 + 300], t0, j["checks_min"]))
    out = {}
    s = rnd.sample(one, min(n, len(one)))
    out["first attempts"] = [sum(rest(f"repos/{a}/actions/runs/{r['id']}/attempts/1")["conclusion"] == r["first"] for a, r in s), len(s)]
    s = rnd.sample(two, min(n, len(two)))
    out["no jobs"] = [sum(rest(f"repos/{a}/actions/runs/{r['id']}/jobs?per_page=1")["total_count"] == 0 for a, r in s), len(s)]
    s, off = rnd.sample(three, min(n, len(three))), []
    for a, runs, t0, minutes in s:
        if len(runs) > 6:
            continue
        ends = [ts(x["completed_at"]) for r in runs for x in rest(f"repos/{a}/actions/runs/{r['id']}/jobs?per_page=100")["jobs"] if x["completed_at"]]
        if ends:
            off.append(round(minutes - (max(ends) - t0) / 60, 2))
    out["length of the checks, difference in minutes"] = sorted(off)
    print(json.dumps(out))
    (ROOT / f"raw/validate-{Path(folder).name}.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
