"""After the repair of the rules: asks GitHub the two questions of the plan that were never put for pull requests which the old rule took for not held.

    python3 src/complete.py        writes raw/added.json; the records of the collection stay as they are

Asked are only pull requests on record: had the author a commit before (as in collect.py), who had written, who ended it."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from collect import committed_before, talk
from gh import ROOT, graphql
from rules import judge, ts


def main():
    f = ROOT / "raw/added.json"
    out = json.loads(f.read_text()) if f.exists() else {}
    for g in sorted((ROOT / "raw/repos").glob("*.json")):
        rec = json.loads(g.read_text())
        for p in rec["prs"]:
            key = f"{rec['id']}/{p['number']}"
            if key in out or "committed" in p or judge(p, ts(rec["at"]))["kind"] != "held":
                continue
            o, n = rec["name"].split("/")
            q = '{repository(owner:"%s",name:"%s"){pullRequest(number:%d){number createdAt author{__typename login}}}}' % (o, n, p["number"])
            pr = graphql(q)["data"]["repository"]["pullRequest"]
            add = {"committed": committed_before(rec["name"], pr), "asked": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            if add["committed"] is False:
                (said, ended_by), = talk(rec["name"], [pr])
                add.update(said=said, ended_by=ended_by)
            out[key] = add
            f.write_text(json.dumps(out, indent=1))
    print(len(out), "pull requests completed;", sum(a["committed"] is False for a in out.values()), "of them by newcomers")


if __name__ == "__main__":
    main()
