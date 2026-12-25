# The waiting room

When a newcomer opens a pull request on GitHub, its checks may be held until a maintainer starts them. How long do they wait, and how often does nobody start them? We drew 800 of 46,520 public repositories by lot and followed 1,096 held pull requests.

**Read the paper:** [4 pages](public/the-waiting-room.pdf). Preprint, not peer reviewed.

![The checks take minutes; most were not started within 30 days](public/social.png)

## The answer

1. Within 30 days, the time after which GitHub lets held checks expire, **38% had their checks started**, half of those within 23 hours.
2. **32% stayed open and unstarted** for all 30 days. 30% were closed or merged first.
3. The checks themselves take 6.5 minutes in the middle case.

**If you maintain a project,** see once a week which open pull requests wait for you to start their checks. The script [`held`](held) needs GitHub's command-line tool `gh`, signed in, and only reads:

```
bash held                    # in a copy of your project
bash held OWNER/PROJECT      # or by name
```

It prints the day since when the newest commit is held, and the address, the longest wait first. We compared it with GitHub's pages in 11 public projects: right for all 23 listed and 32 unlisted pull requests that we opened. Without a command line, search the Actions tab for `is:action_required`; it lists runs, some of closed pull requests.

**If you are the newcomer,** run the checks in your own fork first, and ask in one friendly sentence after a week.

**The limits.** The records show what happened, not why: a held check may have been left on purpose, and the gate itself is right. One month, public repositories with 500 stars or more.

## Build it

```
bash make.sh       # tests, every number, figure and page again, from the released rows
```

Needs Linux with `poppler` and [`uv`](https://docs.astral.sh/uv/). The first build fetches the pinned tools of the paper kit. A new collection (`src/frame.py`, `src/collect.py`, `src/complete.py`, `src/release.py`) needs a GitHub token and some hours; the state of a pull request changes, so its numbers will differ.

## Where things are

| | |
|---|---|
| `PLAN.md`, `PLAN.md.ots` | the plan, fixed before the collection, and its time stamp (`ots verify`) |
| `held` | which open pull requests wait for a maintainer now |
| `src/` | frame, collector, the rules that tell a held check, estimates, release |
| `paper/the-waiting-room/data/` | the released rows |
| `tests/` | made-up pull requests with a known fate, and what the released rows may not tell |
| `paper/`, `paper-kit/` | text and figures; the program that sets the paper and checks it |
| `SHA256SUMS` | the hash of every file here: `sha256sum -c SHA256SUMS` |

## The released rows

`data/pulls.csv`, one row for each held pull request:

| column | meaning |
|---|---|
| `code`, `repo` | codes; they follow a private lot |
| `stars` | the band of stars of the repository |
| `outcome` | what came first after the hold: `started`, `closed`, `merged`, `nobody` (30 days passed) |
| `days` | from the first hold to that end, rounded up. Started: steps of 0.1 hours in the first two days, then whole hours. Closed or merged: 1, 7 or 30 |
| `checks_min` | minutes from the start of the checks to their end, two digits |
| `seen` | 1 when a person other than the author had commented or reviewed before the end |
| `pushes_after`, `pushes_after_held` | pushes after the first start; of these, held again |

`data/ends.csv`: the closed and merged ones once more, in finer steps (1 hour, 6 hours, whole days, rounded up) and with who ended them, but without a code. `data/counts.json`: totals, and under "before release" the shares that need drafts, deleted forks, accounts or weights; those columns would tell repositories, so these numbers cannot be made again from the rows. `data/validation.json`: the repeat questions to GitHub. `data/trial.json`: the trial of `held`.

Rows carry no names, but somebody who collects the same data can recognise many of them. No repository can be told by its counts (`tests/test_release.py`): at least 10 drawn ones fit each. With the public pages of the pull requests 32 of the 274 can be told.

## Who

By Ali Husain, [gallowforge.dev](https://gallowforge.dev/), who has had pull requests of his own in such queues. The author set the goals and directed the study; language models wrote the programs and the text. The paper says which model did what.

Code: MIT (`LICENSE-CODE.txt`). Text, data and figures: CC BY 4.0 (`LICENSE-TEXT.txt`). To cite: `CITATION.cff`.
