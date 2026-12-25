"""Collects the pull requests of the drawn repositories. One file per repository, written when it is complete, so that a stop
loses at most the repositories in hand. No login, branch name, title or text is written; accounts are kept in memory only.

    python3 src/collect.py --pilot              the eight projects looked at before the plan (never counted)
    python3 src/collect.py --held 1000          the drawn order, in blocks of 100, until 1,000 held pull requests are reached
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gh import ROOT, Gone, graphql, rest
from rules import ONE_PUSH, judge, ts

SEED = "waiting-room-1"
FIRST, LAST = "2026-10-26T00:00:00Z", "2026-11-24T23:59:59Z"  # the days on which the pull requests were opened
CAP = 10  # newcomers' pull requests taken per repository
PILOT = ["kubescape/kubescape", "vuejs/core", "grafana/grafana", "pandas-dev/pandas", "omacom/omarchy", "rustic-rs/rustic", "kopia/kopia", "jaegertracing/jaeger"]

PRS = """query($q:String!,$after:String){search(query:$q,type:ISSUE,first:100,after:$after){issueCount pageInfo{hasNextPage endCursor}
nodes{...on PullRequest{number createdAt closedAt mergedAt isDraft isCrossRepository headRefName headRepository{databaseId}
author{__typename login ...on User{id}}}}}}"""
TALK = """a%d:pullRequest(number:%d){comments(first:60){nodes{createdAt author{__typename login}}} reviews(first:40){nodes{submittedAt author{__typename login}}}
timelineItems(last:1,itemTypes:[CLOSED_EVENT,MERGED_EVENT]){nodes{...on ClosedEvent{actor{__typename login}} ...on MergedEvent{actor{__typename login}}}}} """


def rank(*parts):
    return hashlib.sha256("|".join(map(str, (SEED, *parts))).encode()).hexdigest()


def drawn():
    rows = [json.loads(x) for x in (ROOT / "raw/frame.jsonl").read_text().splitlines()]
    rows = [r for r in rows if r["nameWithOwner"].lower() not in PILOT]  # looked at before the plan: never counted
    return sorted(rows, key=lambda r: rank("repository", r["databaseId"]))


def pulls(repo):
    out, after = [], None
    while True:
        s = graphql(PRS, q=f"repo:{repo} is:pr created:{FIRST}..{LAST} sort:created-asc", **({"after": after} if after else {}))["data"]["search"]
        out += [n for n in s["nodes"] if n]
        if not s["pageInfo"]["hasNextPage"]:
            return s["issueCount"], out
        after = s["pageInfo"]["endCursor"]


def merged_before(repo, prs):
    """How many merged pull requests each author had in the repository when the pull request was opened."""
    q = "".join(f'm{i}:search(type:ISSUE,first:1,query:{json.dumps(f"repo:{repo} is:pr is:merged author:{p["author"]["login"]} merged:<{p["createdAt"]}")}){{issueCount}} '
                for i, p in enumerate(prs))
    d = graphql("{" + q + "}")["data"]
    return [d[f"m{i}"]["issueCount"] for i in range(len(prs))]


def committed_before(repo, p):
    """Did the author have a commit in the default branch by then? Asked only for held pull requests; the answer decides who is a newcomer."""
    try:
        return len(rest(f"repos/{repo}/commits?per_page=1&author={urllib.parse.quote(p['author']['login'])}&until={p['createdAt']}")) > 0
    except RuntimeError as e:
        if "HTTP 500" in str(e):  # a history too long for GitHub to search: not known, and the pull request is not used
            return None
        raise


def who(a, author):
    return "gone" if not a else "bot" if a["__typename"] != "User" else "author" if a["login"] == author else "person"


def runs_of(repo, p):
    """Every run of a pull-request workflow that belongs to this pull request, by fork and branch, or by account when the fork is gone."""
    login, fork = p["author"]["login"], (p["headRepository"] or {}).get("databaseId")
    end = (p["closedAt"] or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    span = f"{p['createdAt'][:10]}..{end[:10]}"
    base = f"repos/{repo}/actions/runs?event=pull_request&created={span}&per_page=100&branch={urllib.parse.quote(p['headRefName'], safe='')}"
    got, page, narrowed = [], 1, False
    while True:
        j = rest(f"{base}&page={page}")
        if page == 1 and j["total_count"] > 300 and not narrowed:  # a common branch name in a busy repository
            base, narrowed = base + f"&actor={urllib.parse.quote(login)}", True
            continue
        got += j["workflow_runs"]
        if len(j["workflow_runs"]) < 100 or page == 10:
            break
        page += 1
    out = []
    for x in got:
        hr = (x["head_repository"] or {}).get("id")
        actor = (x["actor"] or {}).get("login")
        if not (hr == fork if hr and fork else actor == login):
            continue
        out.append({"id": x["id"], "workflow": x["workflow_id"], "created": x["created_at"], "started": x["run_started_at"], "updated": x["updated_at"],
                    "attempt": x["run_attempt"], "suite": x["check_suite_node_id"], "status": x["status"], "conclusion": x["conclusion"], "sha": x["head_sha"], "fork_gone": hr is None,
                    "actor": who({"__typename": x["actor"]["type"], "login": actor} if x["actor"] else None, login),
                    "started_by": who({"__typename": x["triggering_actor"]["type"], "login": x["triggering_actor"]["login"]} if x["triggering_actor"] else None, login)})
    return out, narrowed, j["total_count"]


def first_attempts(repo, runs):
    """How the first attempt ended, for runs that have more than one. Runs of one push that were started again in the same moment are
    asked for once; `asked` marks the run that was asked."""
    groups = {}
    for r in runs:
        if r["attempt"] > 1:
            groups.setdefault(("a", r["sha"], int(ts(r["created"]) // ONE_PUSH), r["attempt"], int(ts(r["started"]) // 30)), []).append(r)
    for g in groups.values():
        r = g[0]
        first = rest(f"repos/{repo}/actions/runs/{r['id']}/attempts/1")["conclusion"]
        k, second = 1, None
        while first == "action_required" and k < r["attempt"]:
            k += 1
            a = {"conclusion": r["conclusion"], "run_started_at": r["started"]} if k == r["attempt"] else rest(f"repos/{repo}/actions/runs/{r['id']}/attempts/{k}")
            if a["conclusion"] != "action_required":
                second = a["run_started_at"]
                break
        r["asked"] = True
        for x in g:
            x["first"], x["second_started"] = first, second if x is r or r["attempt"] > 2 else x["started"]


def count_jobs(runs, closed):
    """The number of jobs of every failed or cancelled run of one attempt: none at all is the mark of a run that never began."""
    ask = [r for r in runs if r["attempt"] == 1 and r["conclusion"] in ("failure", "cancelled")]
    for k in range(0, len(ask), 50):
        part = ask[k:k + 50]
        q = "{nodes(ids:%s){...on CheckSuite{checkRuns(first:1){totalCount}}}}" % json.dumps([r["suite"] for r in part])
        for r, n in zip(part, graphql(q)["data"]["nodes"]):
            r["jobs"] = n["checkRuns"]["totalCount"] if n else None


def talk(repo, prs):
    """When anybody wrote under the pull request, and who ended it; kinds of accounts only."""
    o, n = repo.split("/")
    d = graphql('{repository(owner:"%s",name:"%s"){%s}}' % (o, n, "".join(TALK % (i, p["number"]) for i, p in enumerate(prs))))["data"]["repository"]
    out = []
    for i, p in enumerate(prs):
        x, a = d[f"a{i}"], p["author"]["login"]
        said = [[c["createdAt"], who(c["author"], a)] for c in x["comments"]["nodes"]] + [[c["submittedAt"], who(c["author"], a)] for c in x["reviews"]["nodes"] if c["submittedAt"]]
        ended = [who(e.get("actor"), a) for e in x["timelineItems"]["nodes"] if e]
        out.append((sorted(said), ended[-1] if ended else None))
    return out


def one(row, folder):
    f = folder / f"{row['databaseId']}.json"
    if f.exists():
        return "had"
    repo = row["nameWithOwner"]
    rec = {"id": row["databaseId"], "name": repo, "stars": row["stargazerCount"], "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "prs": []}
    try:
        total, prs = pulls(repo)
        people = [p for p in prs if p["isCrossRepository"] and p["author"] and p["author"]["__typename"] == "User"]
        rec.update(total=total, listed=len(prs), forks=sum(p["isCrossRepository"] for p in prs), people=len(people), no_account=sum(not p["author"] for p in prs))
        people.sort(key=lambda p: rank("pull", row["databaseId"], p["number"]))
        new, asked = [], 0
        while asked < len(people) and len(new) < CAP:
            batch = people[asked:asked + 20]
            asked += len(batch)
            new += [p for p, m in zip(batch, merged_before(repo, batch)) if m == 0]
        rec.update(asked=asked, newcomers=len(new))
        new, empty = new[:CAP], 0
        for p in new:
            if empty == 2 and not any(x["runs"] for x in rec["prs"]):  # does this repository run anything on pull requests at all?
                rec["no_workflows"] = rest(f"repos/{repo}/actions/runs?event=pull_request&created={FIRST[:10]}..{LAST[:10]}&per_page=1")["total_count"] == 0
            runs, narrowed, n = ([], False, 0) if rec.get("no_workflows") else runs_of(repo, p)
            empty += not runs
            first_attempts(repo, runs)
            count_jobs(runs, ts(p["closedAt"]))
            for r in runs:
                del r["suite"]
            x = {"number": p["number"], "created": p["createdAt"], "closed": p["closedAt"], "merged": p["mergedAt"], "draft": p["isDraft"], "fork_gone": p["headRepository"] is None,
                 "account": rank("account", p["author"]["login"])[:12], "narrowed": narrowed, "listed": n, "runs": runs}
            if judge(x, dt.datetime.now(dt.timezone.utc).timestamp())["kind"] == "held":
                x["committed"] = committed_before(repo, p)
            rec["prs"].append(x)
        want = [(x, p) for x, p in zip(rec["prs"], new) if x.get("committed") is False]
        if want:
            for (x, _), (said, ended_by) in zip(want, talk(repo, [p for _, p in want])):
                x.update(said=said, ended_by=ended_by)
    except Gone as e:
        rec["gone"] = str(e)[-80:].replace(repo, "")
    f.write_text(json.dumps(rec))
    return "gone" if "gone" in rec else "new"


def counts(rows):
    """How many pull requests each repository got in the window; those with none need no further question."""
    q = "".join(f'a{i}:search(type:ISSUE,first:1,query:{json.dumps(f"repo:{r["nameWithOwner"]} is:pr created:{FIRST}..{LAST}")}){{issueCount}} ' for i, r in enumerate(rows))
    d = graphql("{" + q + "}")["data"]
    return [(r, d[f"a{i}"]["issueCount"]) for i, r in enumerate(rows)]


def held_so_far(folder, rows, now):
    n = 0
    for r in rows:
        f = folder / f"{r['databaseId']}.json"
        n += sum(p.get("committed") is False and judge(p, now)["kind"] == "held" for p in json.loads(f.read_text())["prs"]) if f.exists() else 0
    return n


def take(rows, folder):
    """A block of repositories; returns how many could not be read this time."""
    rows, bad = [r for r in rows if not (folder / f"{r['databaseId']}.json").exists()], 0
    with ThreadPoolExecutor(4) as e:
        busy = []
        for part in e.map(counts, [rows[i:i + 20] for i in range(0, len(rows), 20)]):
            for r, n in part:
                if n:
                    busy.append(r)
                else:
                    (folder / f"{r['databaseId']}.json").write_text(json.dumps({"id": r["databaseId"], "name": r["nameWithOwner"], "stars": r["stargazerCount"], "total": 0, "prs": []}))
        jobs = {e.submit(one, r, folder): r for r in busy}
        for j in as_completed(jobs):
            try:
                j.result()
            except Exception as x:  # noqa: BLE001  tried again by the next start, and counted if it never works
                bad += 1
                print("failed", jobs[j]["databaseId"], type(x).__name__, str(x)[-160:].replace(jobs[j]["nameWithOwner"], "…"), flush=True)
    return bad


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pilot", action="store_true")
    a.add_argument("--held", type=int, default=0, help="stop after the block in which this many held pull requests are reached")
    a.add_argument("--block", type=int, default=100)
    a = a.parse_args()
    if a.pilot:
        folder = ROOT / "raw/pilot"
        rows = [{"databaseId": rest(f"repos/{r}")["id"], "nameWithOwner": r, "stargazerCount": 0} for r in PILOT]
        a.held, a.block = 10 ** 9, len(rows)
    else:
        folder, rows = ROOT / "raw/repos", drawn()
    folder.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).timestamp()
    for k in range(0, len(rows), a.block):
        bad = sum(take(rows[k:k + a.block], folder) for _ in range(1))
        bad = take(rows[k:k + a.block], folder) if bad else 0
        n = held_so_far(folder, rows[:k + a.block], now)
        print(dt.datetime.now().strftime("%H:%M:%S"), k + a.block, "repositories,", n, "held pull requests, not read:", bad, flush=True)
        if n >= a.held:
            break


if __name__ == "__main__":
    main()
