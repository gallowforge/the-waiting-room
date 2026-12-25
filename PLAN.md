# Plan: the waiting room

**Question.** When a newcomer's pull request on GitHub is held until a maintainer approves its checks, how long does it wait, and how often does nobody start them?

**Population.** Pull requests opened from 26 October to 24 November 2026 (UTC) from a fork, by an account that is no bot and had no merged pull request and no
commit in the default branch of that repository before (a *newcomer*), in public repositories with at least 500 stars that are no fork, not archived and were pushed to since
26 October. Frame: 46,520 repositories from GitHub's search. Order: SHA-256 of a fixed seed and the repository's number. We take blocks of 100 in that order until 1,000 held pull
requests are reached; the block is finished. Of each repository at most 10 newcomers' pull requests, in the order of a hash. A stop at a number of held cases does not look at their outcome.

**Size.** 1,000 held pull requests give an interval of about 5 points to each side at a share of 50%, if the likeness inside repositories makes the sample worth 2.5 times less.

**Held** is read from the run record alone: the first attempt of a `pull_request` run ended with `action_required`, or the run is a `failure` without any job that was rewritten within 30 seconds
after the close or in the two hours after its 30th day (what GitHub does to held runs). A pull request is held when its first push was. What cannot be read is counted as *unclear* and shown.

**Measures.** The clock starts at the first held run. Within 30 days (GitHub's own limit for a held run) one of four things comes first: checks of any push were *started*; the pull request was *merged*;
it was *closed*; *nobody* did any of these. All are at least 30 days old, so nothing is censored. *Length of the checks*: from the start to the last change of the runs of the push that was started first.

**Predictions** (95% intervals from 4,000 draws of whole repositories; *held*: the whole interval on the predicted side; *wrong*: the whole interval on the other side; else *no answer*).
1. The checks of more than one third of held pull requests are not started within 30 days. Wrong if the interval lies below one third.
2. Where checks are started, the median wait is more than 50 times the median length of the checks. Wrong if the interval lies below 50.
3. Of those still held and open after 7 days, fewer than one in five are started by day 30. Wrong if the interval lies above one fifth.
4. Of those not started, in more than one in four a person other than the author had commented or reviewed before the end. Wrong if the interval lies below one quarter.

**Analysis.** Each held pull request counts the same. Beside it: each repository counts the same; each pull request weighted by how many it stands for; one per account; without deleted forks; without each single
repository in turn; without drafts; ten draws of one pull request per repository. A finding that one repository overturns is reported as an observation.

**What the records can hide** is measured: pull requests without any run, by age and by whether the fork still exists; runs started again that were never held.

**Left out by rule.** Eight projects looked at before this plan (`PILOT` in `src/collect.py`), bots, branches of the repository itself, first holds less than 30 days old.

**Pilot, never counted.** 76 held pull requests of those projects: 24 started, 15 closed, 37 nobody; median wait 26 hours; checks 12 minutes; 4 of 44 started after day 7; a person had written in 21 of 52.
The predictions were written knowing this. From the drawn repositories we had seen only how many pull requests 160 of them have, no outcome.

**Interest.** The author has pull requests of his own that waited in such queues.
