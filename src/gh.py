"""A thin client over `gh api` that is gentle with GitHub: REST calls keep a distance and stay under the hourly number agreed
for this study (a ledger survives a stop); GraphQL requests go one at a time, each followed by a rest as long as half its own
duration; when GitHub asks for a pause, every thread pauses. It never sees or stores the token."""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "raw/core-calls.log"
CORE_PER_HOUR, APART = 3500, .5
_lock, _one = threading.Lock(), threading.Lock()
_calls: list[float] | None = None
_next, _quiet_until, _pauses, _asked = 0.0, 0.0, 0, 0


class Gone(Exception):
    """404, 410, 451 or 403 on one address: the thing is not there for us."""


class Stop(BaseException):
    """GitHub asked for a pause again and again: end the program, nothing is lost."""


def _pause():
    global _quiet_until, _pauses
    with _lock:
        if time.time() < _quiet_until:
            return
        _pauses += 1
        _quiet_until = time.time() + 180 * _pauses
        print(f"GitHub asks for a pause, number {_pauses}", flush=True)
    if _pauses > 3:
        raise Stop


def _room(core):
    global _calls, _next
    while True:
        with _lock:
            now = time.time()
            rest = _quiet_until - now
            if rest <= 0 and not core:
                return
            if rest <= 0:
                if _calls is None:
                    LEDGER.parent.mkdir(exist_ok=True)
                    _calls = [float(x) for x in LEDGER.read_text().split()] if LEDGER.exists() else []
                _calls[:] = [t for t in _calls if now - t < 3600]
                rest = max(_next - now, 0 if len(_calls) < CORE_PER_HOUR else 3601 - (now - _calls[0]))
                if rest <= 0:
                    _calls.append(now)
                    _next = now + APART
                    with LEDGER.open("a") as f:
                        f.write(f"{now:.1f}\n")
                    return
        time.sleep(min(rest + .01, 30))


def _run(args, core):
    err = ""
    for k in range(5):
        _room(core)
        try:
            r = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            err = "no answer in 60 s"
            continue
        err = r.stderr
        if r.returncode == 0:
            return r.stdout
        if any(s in err for s in ("HTTP 404", "HTTP 410", "HTTP 451")):
            raise Gone(err.strip()[-200:])
        if "rate limit" in err.lower() or "abuse" in err.lower() or "HTTP 429" in err:
            _pause()
            continue
        if "HTTP 403" in err:
            raise Gone(err.strip()[-200:])
        time.sleep(2 ** k)
    raise RuntimeError(f"{args[0][:60]}: {err[-300:]}")


def rest(path: str):
    return json.loads(_run([path], True))


def graphql(query: str, **vars) -> dict:
    global _asked
    a = ["graphql", "-f", f"query={query}"]
    for k, v in vars.items():
        a += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    with _one:
        t = time.time()
        d = json.loads(_run(a, False))
        time.sleep(.2 + (time.time() - t) / 2)
        _asked += 1
        if _asked % 25 == 0:  # another study uses the same account: leave it room
            r = json.loads(_run(["graphql", "-f", "query={rateLimit{remaining resetAt}}"], False))["data"]["rateLimit"]
            if r["remaining"] < 900:
                end = dt.datetime.fromisoformat(r["resetAt"].replace("Z", "+00:00")).timestamp()
                print("GraphQL budget: waiting until", r["resetAt"], flush=True)
                time.sleep(max(5, end - time.time() + 5))
    if d.get("data") is None:
        raise RuntimeError(str(d.get("errors"))[:300])
    return d
