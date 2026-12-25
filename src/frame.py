"""Builds the frame: every public repository on GitHub that is no fork and not archived, has at least 500 stars and was
pushed to since the window began. GitHub's search gives at most 1,000 results, so the range of stars is cut until each
piece is smaller; a piece whose rows do not match GitHub's own count is written down."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gh import ROOT, graphql

STARS, SINCE = 500, "2026-10-26"
OUT = ROOT / "raw/frame.jsonl"
Q = """query($q:String!,$after:String){search(query:$q,type:REPOSITORY,first:100,after:$after){repositoryCount pageInfo{hasNextPage endCursor}
nodes{...on Repository{databaseId nameWithOwner stargazerCount pushedAt isMirror}}}}"""


def name(lo, hi):
    return f"stars:{lo}..{hi if hi else '*'} pushed:>={SINCE} fork:false archived:false is:public"


def count(p):
    return p, graphql("query($q:String!){search(query:$q,type:REPOSITORY,first:1){repositoryCount}}", q=name(*p))["data"]["search"]["repositoryCount"]


def rows(p):
    out, after = [], None
    while True:
        s = graphql(Q, q=name(*p), **({"after": after} if after else {}))["data"]["search"]
        out += [n for n in s["nodes"] if n]
        if not s["pageInfo"]["hasNextPage"]:
            return p, s["repositoryCount"], out
        after = s["pageInfo"]["endCursor"]


def main():
    edges = sorted({*range(500, 700, 10), *range(700, 1000, 20), *range(1000, 2000, 50), *range(2000, 5000, 200), *range(5000, 20000, 2500), 20000, 50000})
    todo, small = [(a, b - 1) for a, b in zip(edges, edges[1:])] + [(edges[-1], None)], []
    with ThreadPoolExecutor(8) as e:
        while todo:
            nxt = []
            for (lo, hi), n in e.map(count, todo):
                if n > 950 and hi and hi > lo:
                    m = (lo + hi) // 2
                    nxt += [(lo, m), (m + 1, hi)]
                else:
                    small.append((lo, hi))
            todo = nxt
        seen, short = {}, []
        for p, n, got in e.map(rows, sorted(small, key=str)):
            if len(got) != n:
                short.append([*p, n, len(got)])
            for r in got:
                seen[r["databaseId"]] = r
    with OUT.open("w") as f:
        for k in sorted(seen):
            f.write(json.dumps(seen[k]) + "\n")
    (ROOT / "raw/frame-notes.json").write_text(json.dumps({"pieces": len(small), "rows": len(seen), "short": short}))
    print(len(small), "pieces", len(seen), "repositories; pieces whose rows differ from the count:", short)


if __name__ == "__main__":
    main()
