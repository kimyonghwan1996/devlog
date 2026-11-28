import copy
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys

from devlog_tools import ack_state, is_due, last_due, record_run

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "devlog" / "scripts" / "devlog_tools.py"
GOOD = json.loads((ROOT / "skills" / "devlog" / "examples" / "config.example.json").read_text(encoding="utf-8"))

# 2026-11-27 is a Friday
W = {"cadence": "weekly", "day": "fri", "time": "18:00", "runner": "os"}


def cfg(schedule):
    return {"schedule": schedule}


def dtm(*a):
    return dt.datetime(*a)


def test_weekly_before_time():
    assert last_due(W, dtm(2026, 11, 27, 17, 59)) == dtm(2026, 11, 20, 18, 0)


def test_weekly_at_time():
    assert last_due(W, dtm(2026, 11, 27, 18, 0)) == dtm(2026, 11, 27, 18, 0)


def test_weekly_other_weekday():
    assert last_due(W, dtm(2026, 11, 30, 10, 0)) == dtm(2026, 11, 27, 18, 0)


def test_daily_before_time():
    assert last_due({**W, "cadence": "daily"}, dtm(2026, 11, 27, 9, 0)) == dtm(2026, 11, 26, 18, 0)


def test_daily_after_time():
    assert last_due({**W, "cadence": "daily"}, dtm(2026, 11, 27, 19, 0)) == dtm(2026, 11, 27, 18, 0)


def test_monthly_normal():
    s = {**W, "cadence": "monthly", "day_of_month": 1}
    assert last_due(s, dtm(2026, 11, 27, 9, 0)) == dtm(2026, 11, 1, 18, 0)


def test_monthly_before_this_months_day_uses_last_month():
    s = {**W, "cadence": "monthly", "day_of_month": 15}
    assert last_due(s, dtm(2026, 11, 10, 9, 0)) == dtm(2026, 10, 15, 18, 0)


def test_monthly_clamps():
    s = {**W, "cadence": "monthly", "day_of_month": 31}
    assert last_due(s, dtm(2026, 12, 1, 0, 0)) == dtm(2026, 11, 30, 18, 0)


def test_monthly_across_year_boundary():
    s = {**W, "cadence": "monthly", "day_of_month": 31}
    assert last_due(s, dtm(2027, 1, 15, 9, 0)) == dtm(2026, 12, 31, 18, 0)


def test_monthly_leap_february_clamp():
    s = {**W, "cadence": "monthly", "day_of_month": 31}
    assert last_due(s, dtm(2028, 3, 1, 0, 0)) == dtm(2028, 2, 29, 18, 0)


def test_none_cadence():
    assert last_due({**W, "cadence": "none"}, dtm(2026, 11, 27, 19, 0)) is None


def test_due_when_never_ran():
    r = is_due(cfg(W), {}, dtm(2026, 11, 27, 19, 0))
    assert r == {"due": True, "scheduled_for": "2026-11-27T18:00:00"}


def test_not_due_after_run():
    state = {"last_run": "2026-11-27T18:05:00", "last_result": "published"}
    assert is_due(cfg(W), state, dtm(2026, 11, 28, 9, 0))["due"] is False


def test_due_when_last_run_before_scheduled():
    state = {"last_run": "2026-11-20T18:05:00", "last_result": "published"}
    assert is_due(cfg(W), state, dtm(2026, 11, 27, 19, 0))["due"] is True


def test_failed_run_still_due():
    state = {"last_run": "2026-11-27T18:05:00", "last_result": "failed"}
    assert is_due(cfg(W), state, dtm(2026, 11, 28, 9, 0))["due"] is True


def test_manual_never_due():
    assert is_due(cfg({**W, "runner": "manual"}), {}, dtm(2026, 11, 27, 19, 0))["due"] is False


def test_none_cadence_never_due():
    r = is_due(cfg({**W, "cadence": "none"}), {}, dtm(2026, 11, 27, 19, 0))
    assert r == {"due": False, "scheduled_for": None}


def test_garbage_last_run_counts_as_never():
    assert is_due(cfg(W), {"last_run": "yesterday"}, dtm(2026, 11, 27, 19, 0))["due"] is True


def test_record_run_roundtrip(tmp_path):
    record_run(tmp_path, "draft", "https://example.com/d", dtm(2026, 11, 27, 18, 5, 3))
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st == {"last_run": "2026-11-27T18:05:03", "last_result": "draft",
                  "last_url": "https://example.com/d", "notified": False,
                  "notice": {"result": "draft", "url": "https://example.com/d",
                             "at": "2026-11-27T18:05:03"}}
    assert [p.name for p in tmp_path.iterdir()] == ["state.json"]


def test_record_run_overwrites_and_allows_no_url(tmp_path):
    record_run(tmp_path, "draft", "https://example.com/d", dtm(2026, 11, 27, 18, 5))
    record_run(tmp_path, "empty", None, dtm(2026, 11, 28, 18, 5))
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["last_result"] == "empty" and st["last_run"] == "2026-11-28T18:05:00"
    assert st["last_url"] == "https://example.com/d"  # empty leaves the notice fields alone


def test_empty_keeps_unreported_notice(tmp_path):
    record_run(tmp_path, "draft", "d.md", dtm(2026, 11, 27, 18, 5))
    record_run(tmp_path, "empty", None, dtm(2026, 11, 28, 18, 5))
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["notified"] is False
    assert st["notice"] == {"result": "draft", "url": "d.md", "at": "2026-11-27T18:05:00"}


def test_ack_then_empty_stays_notified(tmp_path):
    record_run(tmp_path, "blocked", "d.md", dtm(2026, 11, 27, 18, 5))
    ack_state(tmp_path)
    record_run(tmp_path, "empty", None, dtm(2026, 11, 28, 18, 5))
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["notified"] is True and st["notice"]["result"] == "blocked"


def test_empty_without_state_has_nothing_to_report(tmp_path):
    record_run(tmp_path, "empty", None, dtm(2026, 11, 27, 18, 5))
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["last_result"] == "empty" and st["notified"] is True and "notice" not in st


def test_is_due_empty_counts_as_run_failed_does_not():
    now = dtm(2026, 11, 27, 19, 0)
    assert is_due(cfg(W), {"last_run": "2026-11-27T18:05:00", "last_result": "empty"}, now)["due"] is False
    assert is_due(cfg(W), {"last_run": "2026-11-27T18:05:00", "last_result": "failed"}, now)["due"] is True


def test_record_run_rejects_unknown_result(tmp_path):
    try:
        record_run(tmp_path, "bogus", None, dtm(2026, 11, 27, 18, 5))
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
    assert not (tmp_path / "state.json").exists()


# ---- CLI ----

def setup_home(tmp_path, schedule=None):
    c = copy.deepcopy(GOOD)
    if schedule:
        c["schedule"] = schedule
    (tmp_path / "config.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    return tmp_path


def run_cli(home, *args):
    env = dict(os.environ, DEVLOG_HOME=str(home))
    r = subprocess.run([sys.executable, str(SCRIPT)] + list(args), capture_output=True, env=env)
    out = r.stdout.decode("utf-8").strip()
    return r.returncode, json.loads(out) if out else None


def test_cli_due_and_record_run(tmp_path):
    setup_home(tmp_path)
    code, out = run_cli(tmp_path, "due", "--now", "2026-11-27T19:00")
    assert code == 0 and out == {"due": True, "scheduled_for": "2026-11-27T18:00:00"}
    code, out = run_cli(tmp_path, "record-run", "--result", "published", "--url", "https://example.com/1")
    assert code == 0
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["last_result"] == "published"
    code, out = run_cli(tmp_path, "due", "--now", "2099-01-01T00:00:00")
    assert code == 0 and out["due"] is True  # a new schedule slot has passed since the run


def test_cli_due_not_due_after_run(tmp_path):
    setup_home(tmp_path)
    (tmp_path / "state.json").write_text(
        json.dumps({"last_run": "2026-11-27T18:05:00", "last_result": "published"}), encoding="utf-8")
    code, out = run_cli(tmp_path, "due", "--now", "2026-11-28T09:00")
    assert code == 0 and out["due"] is False


def test_cli_corrupt_state_is_empty(tmp_path):
    setup_home(tmp_path)
    (tmp_path / "state.json").write_text("{not json", encoding="utf-8")
    code, out = run_cli(tmp_path, "due", "--now", "2026-11-27T19:00")
    assert code == 0 and out["due"] is True


def test_cli_missing_or_invalid_config_exits_2(tmp_path):
    code, out = run_cli(tmp_path, "due")
    assert code == 2 and out["errors"]
    code, out = run_cli(tmp_path, "record-run", "--result", "draft")
    assert code == 2 and out["errors"]
    assert not (tmp_path / "state.json").exists()
    (tmp_path / "config.json").write_text("{}", encoding="utf-8")
    code, out = run_cli(tmp_path, "due")
    assert code == 2 and out["errors"]


def test_cli_bad_now_exits_2(tmp_path):
    setup_home(tmp_path)
    code, out = run_cli(tmp_path, "due", "--now", "not-a-time")
    assert code == 2 and out["errors"]


def test_cli_record_run_rejects_bad_result(tmp_path):
    setup_home(tmp_path)
    code, _ = run_cli(tmp_path, "record-run", "--result", "bogus")
    assert code == 2


def test_ack_sets_notified_and_keeps_rest(tmp_path):
    record_run(tmp_path, "blocked", None, dtm(2026, 11, 27, 18, 5))
    ack_state(tmp_path)
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st == {"last_run": "2026-11-27T18:05:00", "last_result": "blocked",
                  "last_url": None, "notified": True,
                  "notice": {"result": "blocked", "url": None, "at": "2026-11-27T18:05:00"}}
    assert [p.name for p in tmp_path.iterdir()] == ["state.json"]


def test_record_run_resets_notified(tmp_path):
    record_run(tmp_path, "blocked", None, dtm(2026, 11, 27, 18, 5))
    ack_state(tmp_path)
    record_run(tmp_path, "draft", None, dtm(2026, 11, 28, 18, 5))
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["notified"] is False


def test_cli_ack(tmp_path):
    setup_home(tmp_path)
    code, out = run_cli(tmp_path, "ack")
    assert code == 0 and not (tmp_path / "state.json").exists()  # no state: no-op
    run_cli(tmp_path, "record-run", "--result", "failed")
    code, out = run_cli(tmp_path, "ack")
    assert code == 0
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["notified"] is True and st["last_result"] == "failed"


def test_cli_setup_baseline_is_not_overdue(tmp_path):
    # setup records an "empty" run so slots before the schedule existed are not asked about
    setup_home(tmp_path)
    code, _ = run_cli(tmp_path, "record-run", "--result", "empty")
    assert code == 0
    code, out = run_cli(tmp_path, "due")
    assert code == 0 and out["due"] is False
    st = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert st["notified"] is True and "notice" not in st
