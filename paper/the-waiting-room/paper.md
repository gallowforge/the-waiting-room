::: abstract
When a newcomer opens a pull request on GitHub, its automatic checks may be held until a maintainer starts them. The gate stops strangers from running code on other people's machines. We drew {{n.drawn}} of {{n.frame}} public repositories by lot and took at most [ten]{.typed reason="cap fixed in the plan"} pull requests by newcomers from each; {{n.held}}, in {{n.repos}} repositories, were held. [Of these, within [30 days]{.typed reason="GitHub's limit for a held run"} {{started}} had their checks started, the middle case after {{wait.h}} hours; {{nobody}} stayed open and unstarted for all [30 days]{.typed reason="GitHub's limit for a held run"}; {{ended}} were closed or merged first. Checks take {{checks}} minutes in the middle case ({{checks:ci}})]{.claim holds="never.lo > 0.5 and checks.hi < 60 and wait.h.lo > 1"}. [Of those still held after a week, {{late7}} were started later]{.claim holds="late7.hi < 0.3"}. After a start, {{again}} of the newer pushes were held again. A small script lists the open pull requests that wait now. [We saw records, not reasons: a held check may have been left on purpose. The numbers are for newcomers in public repositories with [500]{.typed reason="threshold of the frame, fixed in the plan"} stars or more, in one month of [2026]{.typed reason="a year of the calendar"}.]{.limit}
:::

# The answer {#answer}

You fix a bug in a project that you use and open your first pull request there. A maintainer must approve the *checks*, the project's automatic tests, before they run. How long will that take?

![](figures/waiting.toml)

**The words.** A *newcomer* has no merged pull request and no commit in the project yet. Checks are *held* when GitHub refuses to run them until a person with write access has *started* them. The clock runs from the first hold to the first start, whichever push it belongs to.

**The finding.** [Of {{n.held}} held pull requests, within [30 days]{.typed reason="GitHub's limit for a held run"} {{started}} had their checks started, [half]{.typed reason="the median splits them in half"} of those within {{wait.h}} hours; {{nobody}} stayed open and unstarted for all [30 days]{.typed reason="GitHub's limit for a held run"}; {{ended}} were closed or merged first (@fig:waiting)]{.claim holds="never.lo > 0.5"}. {{by1}} of all were started within a day, {{by7}} within a week.

**Why the gate is there.** GitHub added it in [2021]{.typed reason="a year of the calendar"}, when pull requests were used to mine cryptocurrency on other people's accounts [@ghblog2021]. A check runs code that a stranger wrote. Holding it is right.

## What to do {#advice}

**If you maintain a project:**

1. *Once a week, see who waits.* The script `held` in the repository of this paper (`github.com/gallowforge/the-waiting-room`) prints the open pull requests whose newest commit waits for a start, the longest wait first. It needs GitHub's tool `gh`, and only reads:

    ```{.shell}
    bash held
    ```

    We compared it with GitHub's pages in {{trial.projects}} public projects: it was right for all {{trial.yes}} listed and {{trial.no}} unlisted pull requests that we opened. Without a command line, search the Actions tab for `is:action_required`; it lists runs, some of closed pull requests.

2. *Look, then start.* Read the changed files first, above all those in `.github/workflows/`; then press "Approve workflows to run" on the pull request [@ghapprove].
3. *Know whom you hold.* Settings, Actions, General, "Approval for running fork pull request workflows from contributors" has three levels: newcomers whose account is new too, all newcomers (the default), or everybody from outside [@ghsettings]. With the first two, one merged change ends the hold.
4. *Say it in `CONTRIBUTING.md`:* "Your first checks wait for one of us. If nothing has happened after a week, write a comment." A maintainer gave this advice before us [@achiya2026gate].

**If you are the newcomer:**

1. *Run the checks in your own fork first.* Open the Actions tab of your fork, switch workflows on [@ghevents], and push your branch. If the workflows start on pull requests only, open one inside your fork. Steps that need the project's secrets will fail there, and some workflows run only in the project itself.
2. *Push once, not five times.* An approval is for one commit [@ghblog2021]; after a start, {{again}} of the newer pushes were held again.
3. *After a week, ask, in one friendly sentence.* Of those still held by then, {{late7}} were started later.

# What was known {#known}

How long a pull request waits for a first answer is well studied [@hasan2023first; @khatoonabadi2023latency]. In all ten projects of one study, newcomers who got a first human answer within a day were more likely to contribute again [@hasan2023first]; answers and later contributions also go together in a study of [2.8 million]{.typed reason="number from the cited source, rounded"} first contributions [@assavakamhaenghan2023first]. Neither shows what comes from what. Kubernetes has had a gate of the same kind, with the words "ok to test", since before GitHub added its own [@kep2290]. We searched for a measurement of the wait at such a gate and found none.

# How we measured {#method}

**The sample.** The frame is every public repository that GitHub's search lists with at least [500]{.typed reason="threshold of the frame, fixed in the plan"} stars and a push since [26 October 2026]{.typed reason="first day of the sample, fixed in the plan"}, without forks and archived ones: {{n.frame}}. We took them in blocks of [100]{.typed reason="size of a block, fixed in the plan"}, in an order fixed by a hash, until [1,000]{.typed reason="size fixed in the plan"} held pull requests were reached. We looked at pull requests opened from [26 October to 24 November 2026]{.typed reason="days of the sample, fixed in the plan"} from a fork, by accounts not marked as bots, at most [ten]{.typed reason="cap fixed in the plan"} by newcomers in each repository. Eight projects seen before the plan are left out by a rule.

**What a held check looks like.** A held run is recorded as `action_required`. GitHub changes that word later. A start adds a second attempt. A close or a merge turns the held run into a failure within seconds, and after [30 days]{.typed reason="GitHub's limit for a held run"} it expires, also as a failure [@ghapprove]. Such failures have no job in them, and their last change fits the close or the [30th]{.typed reason="GitHub's limit for a held run"} day. A pull request is held when its first push was.

**Who was counted.** Of {{n.taken}} pull requests by accounts without a merged one before, {{n.none}} had no run of a pull-request workflow, {{n.not}} had checks that ran at once, and {{n.commit}} were held but came from people with an earlier commit. The first push of {{n.unclear}} could not be read, {{n.late}} were held too late to be followed for [30 days]{.typed reason="GitHub's limit for a held run"}, and for {{n.unknown}} GitHub could not search the project's history. That leaves {{n.held}}.

**Checks of the tool.** Pull requests made up with a known fate came out right. Asked again, GitHub confirmed the first attempt in {{v.first:kn}} runs and the missing jobs in {{v.jobs:kn}}; the length of the checks was off by at most {{v.length}} minutes in all {{v.length:n}} cases.

**Counting.** All pull requests are older than [30 days]{.typed reason="GitHub's limit for a held run"}, so each had come to one of four ends. Brackets hold [95%]{.typed reason="level of the intervals, fixed in the plan"} intervals from [4,000]{.typed reason="number of draws, fixed in the plan"} draws of whole repositories. The length of the checks runs from the start to the last sign of the runs of the same push.

# Results {#results .results}

## How long {#soon}

Of the newcomers' pull requests that had checks, {{gate:kn}} had them held ({{gate}}, {{gate:ci}}). Of these, {{started:kn}} were started ({{started}}, {{started:ci}}), the fastest quarter within {{wait.q1}} hours, the slowest quarter after more than {{wait.q3}} days. {{through}} of the starts came with a newer push that was not held. The checks then took {{checks}} minutes in the middle case ({{checks:ci}}). [In the middle case a pull request waited over a hundred times as long as its own checks took: {{ratio.each}} times ({{ratio.each:ci}})]{.claim holds="ratio.each.v > 100"}. The middle wait divided by the middle length, the measure of the plan, gives {{ratio}}.

In {{repo.all:kn}} repositories none of the held pull requests was started; {{repo.single}} of these had only one. In {{repo.none:k}} all were started.

## Left alone, or answered without checks {#there}

The {{nobody:k}} that stayed open and unstarted for [30 days]{.typed reason="GitHub's limit for a held run"} were mostly met with silence: another person had commented or reviewed in {{seen.nobody:k}} ({{seen.nobody}}, {{seen.nobody:ci}}). After that day {{later}} of them were still started.

The {{closed:k}} that were closed first often had an answer: {{closed.person:k}} were closed by somebody else, {{closed.author:k}} by the newcomers, {{closed.bot}} by a program, and in {{seen.closed}} another person had written. The {{seen}} in @tab:predictions mixes all groups.

[{{merged:kn}} were merged before their held checks were started]{.claim holds="merged.k > 0"}. The same checks may have run elsewhere; we did not look.

## A new push waits again {#again}

In {{again.pulls}} pull requests the newcomer pushed again after the first start. Of these pushes {{again:kn}} ({{again}}, {{again:ci}}) were held once more.

## Counted in other ways {#other}

![](figures/choices.toml)

[The share not started within [30 days]{.typed reason="GitHub's limit for a held run"} stays between {{alt.low}} and {{alt.high}} under every other way to count (@fig:choices)]{.claim holds="alt.low.v > 0.5"}. Whichever single repository is left out, it is {{loo.lo}} to {{loo.hi}}, and with one pull request drawn from each repository {{one.lo}} to {{one.hi}}. Without the {{quick}} closed or merged within a day it is {{slow}} ({{slow:ci}}); we added this after seeing the results.

## What became of the predictions {#predictions}

The plan was fixed after a look at [76]{.typed reason="size of the first look, written in the plan"} held pull requests in the eight projects that are left out here (@tab:predictions). The directions were no surprise.

| The plan predicted | We found | Answer |
|:-----------------------------|:-----------------------------|:---------|
| More than one third of held pull requests are not started within [30 days]{.typed reason="GitHub's limit for a held run"} | {{never}} ({{never:ci}}) | [Held]{.claim holds="p1.held.v > 0"} |
| The middle wait is more than [50]{.typed reason="limit fixed in the plan"} times the middle length of the checks | {{ratio}} times ({{ratio:ci}}) | [Held]{.claim holds="p2.held.v > 0"} |
| After [7 days]{.typed reason="limit fixed in the plan"} of waiting, fewer than one in five are started by day [30]{.typed reason="GitHub's limit for a held run"} | {{late7}} ({{late7:ci}}) | [No answer]{.claim holds="p3.held.v < 1 and p3.wrong.v < 1"} |
| In more than one in four of those not started, another person had written before the end | {{seen}} ({{seen:ci}}) | [Held]{.claim holds="p4.held.v > 0"} |

: All predictions of the plan {#tab:predictions .page note="A program gave the answers in the wording of the plan. Held: the whole interval lies on the predicted side. No answer: the limit lies inside it."}

# The strongest objection {#objection}

"Nobody owes a stranger a start. Many of these pull requests are spam or machine-made, and leaving them held is the gate doing its work." We cannot refute this. We did not judge any pull request, and an account run by a program looks like a person unless it is marked as a bot. But {{merged:k}} pull requests that were good enough to be merged had not been started either.

# What these numbers do not say {#limits .limits}

- *Why* a check was not started. The records name no reason.
- Whether newcomers who wait give up. We did not follow them.
- Anything about private or smaller projects, or about regular contributors.
- Runs may be missing. {{hidden.fork_gone}} of the pull requests whose fork is deleted have no run on record, against {{hidden.fork_there}} of the others.
- GitHub's list of runs, which we read, is not complete: when we tried the script, {{trial.missing}} of {{trial.waiting}} waiting pull requests had a held run that the list left out.
- GitHub also holds runs that it takes for malicious, since July [2026]{.typed reason="a year of the calendar"} [@ghchange2026]. The records do not mark them.

# Changes from the plan {#deviations .deviations}

**A repair.** A review of the first draft by another language-model agent found an error in our rule. Checks posted into held runs from outside made [six]{.typed reason="found by the review, repeated by us"} held pull requests look as if they had run. We repaired the rule and asked GitHub the plan's remaining questions for these six only. We had also counted {{n.laterpush}} whose first push cannot be read, because a later one was held; by the plan they are unclear. Held pull requests went from [1,095]{.typed reason="number of the first draft"} to {{n.held}}, those started from [424]{.typed reason="number of the first draft"} to {{started:k}}, and those not started within [30 days]{.typed reason="GitHub's limit for a held run"} from [671 (61%)]{.typed reason="number of the first draft"} to {{never:k}} ({{never}}). With the {{n.laterpush}} it is {{alt.later}}.

**Other changes.** Whether an author had a commit before was asked only for held pull requests, so among those not held a few may have one. For one repository GitHub could not answer; its {{n.unknown}} held pull requests are left out. GitHub's limit on requests stopped a first attempt after [36]{.typed reason="files of the stopped attempt, kept apart"} repositories; it was not analysed. Not in the plan are the pushes after a start, the split by stars, the numbers after one day, the split of who had written, the wait against each one's own checks, and the counts without quick ends and with later pushes.

# What follows {#conclusion .conclusion}

[Of newcomers' pull requests whose checks were held, within [30 days]{.typed reason="GitHub's limit for a held run"} {{started}} had their checks started, [half]{.typed reason="the median splits them in half"} of those within {{wait.h}} hours; {{nobody}} stayed open and unstarted for all [30 days]{.typed reason="GitHub's limit for a held run"}; {{ended}} were closed or merged first. The checks take minutes]{.claim holds="never.lo > 0.5 and checks.hi < 60"}. The gate is right; it needs somebody who looks at who waits behind it, and a newcomer who asks. [This describes one month in public repositories with [500]{.typed reason="threshold of the frame, fixed in the plan"} stars or more. We did not test whether the advice shortens the wait.]{.limit}

# Statements {#statements .unnumbered}

**Data and code.** The programs and one row for each held pull request are public. Rows carry no names, but somebody who collects the same data can recognise many of them, and the public pages of the pull requests alone would tell {{told}} of the {{n.repos}} repositories. What would tell more is coarser or left out; the numbers that need it were computed before (`counts.json`). No project is named here as slow or fast. **Interests:** the author has pull requests of his own that waited in such queues. **Time stamp:** the hash of the plan was sent to public time-stamp servers on [25 December 2026 at 17:52 UTC]{.typed reason="time in the log of the stamp"} and is in a Bitcoin block of [18:19]{.typed reason="time of block 981584"}. The first attempt began seconds after sending, the collection used here at [17:58]{.typed reason="time in the log of the collector"}. That the plan came first therefore rests on our own log. **Use of AI:** The author set the goals and the quality standard, directed and supervised the work through an agent harness, followed the runs and results throughout, and decided what was kept, changed or dropped. Language-model agents wrote code, ran the experiments, made labels and reviewed drafts, as stated in each section. Here no labels were made. Claude Opus 5.6 searched the literature, wrote the plan, the programs and this text, and ran them. Claude Sonnet 5.6 reviewed the first draft: it counted the main numbers from the records with a program of its own, and compared [25]{.typed reason="number from the report of the review"} held pull requests with GitHub, with the same end for each. The repairs after that were not reviewed again. As far as our records show, no person has read the programs line by line or compared each citation with its source.
