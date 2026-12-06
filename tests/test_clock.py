"""Offline tests for the outside clock (lab/clock.py): cron matching, due slots, no double starts."""
from datetime import datetime, timezone

from lab import clock


def utc(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


MON = "2026-12-07"   # a Monday
SAT = "2026-12-12"   # a Saturday


def test_field_values():
    assert clock.field_values("*/15", 0, 59) == {0, 15, 30, 45}
    assert clock.field_values("20,38", 0, 59) == {20, 38}
    assert clock.field_values("13-20", 0, 23) == set(range(13, 21))
    assert clock.field_values("1-5", 0, 7) == {1, 2, 3, 4, 5}
    assert clock.field_values("1,2,3,4,5", 0, 7) == {1, 2, 3, 4, 5}
    assert clock.field_values("0-59/5", 0, 59) == set(range(0, 60, 5))


def test_matches_weekdays_only():
    assert clock.matches("20,38 20 * * 1-5", utc(f"{MON} 20:38"))
    assert not clock.matches("20,38 20 * * 1-5", utc(f"{MON} 20:39"))
    assert not clock.matches("20,38 20 * * 1-5", utc(f"{SAT} 20:38"))
    assert clock.matches("13 10 * * 6", utc(f"{SAT} 10:13"))


def test_due_slot_window():
    crons = ["20,38 20 * * 1-5"]
    # tick at 20:40 sees the 20:38 slot; tick at 20:45 (window 7 -> back to 20:39) does not
    assert clock.due_slots(crons, utc(f"{MON} 20:40")) == utc(f"{MON} 20:38")
    assert clock.due_slots(crons, utc(f"{MON} 20:45")) is None
    assert clock.due_slots(crons, utc(f"{MON} 20:44")) == utc(f"{MON} 20:38")   # late tick still covered
    assert clock.due_slots(crons, utc(f"{SAT} 20:40")) is None


def test_real_workflow_files_parse():
    for wf in clock.WORKFLOWS:
        crons = clock.crons_in(f".github/workflows/{wf}")
        assert crons, wf
        for c in crons:
            clock.matches(c, utc(f"{MON} 13:00"))    # raises if a cron can't be read


class FakeGH:
    def __init__(self, started=None):
        self.started = started or {}
        self.dispatched = []

    def runs_since(self, wf, since):
        return [r for r in self.started.get(wf, []) if r["created"] >= since]

    def dispatch(self, wf, inputs):
        self.dispatched.append((wf, inputs))


def test_tick_starts_due_and_skips_already_started():
    # Monday 20:40 UTC: trader slot 20:38 and wild slots (*/15 -> 20:30 is outside 7 min; 50,55 not yet)
    gh = FakeGH()
    lines = clock.tick(gh, utc(f"{MON} 20:40"))
    assert ("trade.yml", {"dry_run_now": "false"}) in gh.dispatched
    assert all(wf != "wild.yml" for wf, _ in gh.dispatched)
    assert any(l.startswith("started: trade.yml") for l in lines)

    # GitHub's own timer already started the trader for that slot -> skip
    gh2 = FakeGH({"trade.yml": [{"created": utc(f"{MON} 20:39"), "event": "schedule"}]})
    lines2 = clock.tick(gh2, utc(f"{MON} 20:40"))
    assert gh2.dispatched == []
    assert any(l.startswith("skip: trade.yml") for l in lines2)


def test_tick_wild_and_morning_and_nothing_on_weekend():
    gh = FakeGH()
    clock.tick(gh, utc(f"{MON} 13:20"))      # morning 13:20 and wild 13:15 (inside 7 min)
    started = {wf for wf, _ in gh.dispatched}
    assert {"morning.yml", "wild.yml"} <= started
    gh3 = FakeGH()
    assert clock.tick(gh3, utc(f"{SAT} 13:20")) == ["nothing due"]
    assert gh3.dispatched == []


def test_dry_run_makes_no_calls():
    lines = clock.tick(None, utc(f"{MON} 22:05"), dry=True)
    assert lines == ["due: refresh-data.yml (slot 22:05 UTC)"]
