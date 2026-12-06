"""Outside clock: starts the lab's scheduled workflows on time (GitHub Actions, no AI).

GitHub's own cron timer barely fires for this repo (3 runs of a 5-minute test in a day, Dec 5), so a free outside
timer (cron-job.org) starts `clock.yml` every 5 minutes on weekdays. This script reads the `- cron:` lines of the
workflows below, finds the ones whose time fell in the last WINDOW minutes, and starts each with
workflow_dispatch. If a run of that workflow was already created at or after its slot (GitHub's timer did fire,
or an earlier clock tick covered it), it is skipped, so nothing runs twice for the same slot.

The workflow files stay the one place where times are set. Standard library only (no pip install).

    python -m lab.clock            # start what is due (needs GITHUB_TOKEN, GITHUB_REPOSITORY)
    python -m lab.clock --dry      # only print what is due
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

WORKFLOWS = {
    # file: inputs for workflow_dispatch. The trader's manual default is a forced dry run, so the clock
    # must say dry_run_now=false to get the normal (scheduled-style) run.
    "trade.yml": {"dry_run_now": "false"},
    "wild.yml": {},
    "research-e.yml": {},
    "morning.yml": {},
    "refresh-data.yml": {},
}
WINDOW = 7          # minutes looked back on each tick (ticks are 5 minutes apart; 2 spare for late ticks)
API = "https://api.github.com"
CRON_RE = re.compile(r'^\s*-\s*cron:\s*["\']([^"\']+)["\']', re.M)
RANGES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]


def crons_in(path):
    with open(path) as f:
        return CRON_RE.findall(f.read())


def field_values(field, lo, hi):
    """Values allowed by one cron field: *, */n, a, a-b, a-b/n, and comma lists of those."""
    out = set()
    for part in field.split(","):
        step = 1
        if "/" in part:
            part, s = part.split("/")
            step = int(s)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = (int(x) for x in part.split("-"))
        else:
            a = int(part)
            b = hi if step > 1 else a
        out.update(range(a, b + 1, step))
    return out


def matches(cron, t):
    """True if the 5-field cron (UTC) fires at minute t."""
    fields = cron.split()
    if len(fields) != 5:
        raise ValueError(f"not a 5-field cron: {cron!r}")
    minute, hour, dom, month, dow = (field_values(f, lo, hi) for f, (lo, hi) in zip(fields, RANGES))
    if 7 in dow:
        dow.add(0)
    cron_dow = (t.weekday() + 1) % 7          # Python Mon=0 -> cron Mon=1, Sun=0
    return (t.minute in minute and t.hour in hour and t.day in dom and t.month in month
            and cron_dow in dow)


def due_slots(crons, now, window=WINDOW):
    """Latest minute in (now - window, now] at which any of the crons fires, or None."""
    t = now.replace(second=0, microsecond=0)
    for i in range(window):
        slot = t - timedelta(minutes=i)
        if any(matches(c, slot) for c in crons):
            return slot
    return None


class GitHub:
    def __init__(self, repo, token):
        self.repo, self.token = repo, token

    def _req(self, method, path, body=None):
        req = urllib.request.Request(
            f"{API}/repos/{self.repo}{path}", method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "trading-lab-clock"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}

    def runs_since(self, workflow, since):
        q = since.strftime("%Y-%m-%dT%H:%M:%SZ")
        data = self._req("GET", f"/actions/workflows/{workflow}/runs?created=%3E%3D{q}&per_page=20")
        return data.get("workflow_runs", [])

    def dispatch(self, workflow, inputs):
        body = {"ref": "main"}
        if inputs:
            body["inputs"] = inputs
        self._req("POST", f"/actions/workflows/{workflow}/dispatches", body)


def tick(gh, now, workflows_dir=".github/workflows", dry=False, window=WINDOW):
    """Start every workflow that is due and not already started for its slot. Returns report lines."""
    lines = []
    for wf, inputs in WORKFLOWS.items():
        slot = due_slots(crons_in(os.path.join(workflows_dir, wf)), now, window)
        if slot is None:
            continue
        label = f"{wf} (slot {slot:%H:%M} UTC)"
        if dry:
            lines.append(f"due: {label}")
            continue
        try:
            started = gh.runs_since(wf, slot)
            if started:
                lines.append(f"skip: {label}, already started ({started[0].get('event')})")
                continue
            gh.dispatch(wf, inputs)
            lines.append(f"started: {label}")
        except (urllib.error.URLError, OSError, ValueError) as e:
            lines.append(f"ERROR: {label}: {e}")
    return lines or ["nothing due"]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dry", action="store_true", help="only print what is due")
    p.add_argument("--now", help="pretend it is this UTC time (YYYY-MM-DDTHH:MM), for testing")
    a = p.parse_args(argv)
    now = (datetime.strptime(a.now, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc) if a.now
           else datetime.now(timezone.utc))
    gh = None
    if not a.dry:
        repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
        if not (repo and token):
            print("GITHUB_REPOSITORY and GITHUB_TOKEN are needed (or use --dry)")
            return 2
        gh = GitHub(repo, token)
    lines = tick(gh, now, dry=a.dry)
    print(f"clock {now:%Y-%m-%d %H:%M} UTC")
    print("\n".join(lines))
    return 1 if any(l.startswith("ERROR") for l in lines) else 0


if __name__ == "__main__":
    sys.exit(main())
