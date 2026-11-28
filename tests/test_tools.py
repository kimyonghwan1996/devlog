import datetime as dt
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "devlog" / "scripts" / "devlog_tools.py"


def run_cli(home, *args):
    env = dict(os.environ, DEVLOG_HOME=str(home))
    r = subprocess.run([sys.executable, str(SCRIPT)] + list(args), capture_output=True, env=env)
    out = r.stdout.decode("utf-8").strip()
    return r.returncode, json.loads(out) if out else None


def test_now_reports_local_clock(tmp_path):
    before = dt.datetime.now().replace(microsecond=0)
    code, out = run_cli(tmp_path, "now")
    after = dt.datetime.now()
    assert code == 0 and set(out) == {"date", "datetime", "utc_offset"}
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", out["date"])
    assert re.fullmatch(r"[+-]\d{4}", out["utc_offset"])
    stamp = dt.datetime.strptime(out["datetime"], "%Y-%m-%dT%H:%M:%S")
    assert before <= stamp <= after and out["datetime"].startswith(out["date"])
    assert out["utc_offset"] == dt.datetime.now().astimezone().strftime("%z")


def test_clean_tmp_removes_files_and_folders(tmp_path):
    home = tmp_path / "home"
    t = home / "tmp"
    (t / "wt" / "_posts").mkdir(parents=True)
    (t / "wt" / "_posts" / "a.md").write_text("x", encoding="utf-8")
    (t / "meta.txt").write_text("x", encoding="utf-8")
    ro = t / "ro.txt"
    ro.write_text("x", encoding="utf-8")
    ro.chmod(0o444)
    (home / "config.json").write_text("{}", encoding="utf-8")
    (home / "notes").mkdir()
    code, out = run_cli(home, "clean-tmp")
    assert code == 0 and out == {"removed": 3}
    assert t.is_dir() and list(t.iterdir()) == []
    assert (home / "config.json").exists() and (home / "notes").is_dir()


def test_clean_tmp_without_folder_creates_it(tmp_path):
    code, out = run_cli(tmp_path, "clean-tmp")
    assert code == 0 and out == {"removed": 0}
    assert (tmp_path / "tmp").is_dir() and list((tmp_path / "tmp").iterdir()) == []


def test_clean_tmp_does_not_follow_inner_symlink(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("x", encoding="utf-8")
    home = tmp_path / "home"
    (home / "tmp").mkdir(parents=True)
    try:
        (home / "tmp" / "link").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    code, out = run_cli(home, "clean-tmp")
    assert code == 0 and out == {"removed": 1}
    assert (outside / "keep.txt").exists()


def test_clean_tmp_refuses_tmp_outside_home(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("x", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    try:
        (home / "tmp").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    code, out = run_cli(home, "clean-tmp")
    assert code == 2 and out["errors"]
    assert (outside / "keep.txt").exists()


def test_clean_tmp_refuses_symlinked_tmp_inside_home(tmp_path):
    home = tmp_path / "home"
    (home / "notes").mkdir(parents=True)
    (home / "notes" / "keep.md").write_text("x", encoding="utf-8")
    try:
        (home / "tmp").symlink_to(home / "notes", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    code, out = run_cli(home, "clean-tmp")
    assert code == 2 and out["errors"]
    assert (home / "notes" / "keep.md").exists()


# --- save-note ---

GOOD = json.loads((ROOT / "skills" / "devlog" / "examples" / "config.example.json").read_text(encoding="utf-8"))
NOTE = "---\ndate: 2026-11-27\ntype: study\ntopics: [airflow]\npublished: false\n---\n## 요약\n{}\n"


def note_home(tmp_path, body="재시도 설정을 정리했다"):
    home = tmp_path / "home"
    (home / "tmp").mkdir(parents=True)
    (home / "config.json").write_text(json.dumps(GOOD, ensure_ascii=False), encoding="utf-8")
    src = home / "tmp" / "note.md"
    src.write_text(NOTE.format(body), encoding="utf-8")
    return home, src


def test_save_note_clean_moves_to_free_path(tmp_path):
    home, src = note_home(tmp_path)
    text = src.read_text(encoding="utf-8")
    code, out = run_cli(home, "save-note", "--from", str(src), "--date", "2026-11-27", "--slug", "airflow-retry")
    assert code == 0 and out["saved"] is True
    dest = pathlib.Path(out["path"])
    assert dest == home / "notes" / "2026-11-27-airflow-retry.md"
    assert dest.read_text(encoding="utf-8") == text and not src.exists()


def test_save_note_name_collision(tmp_path):
    home, src = note_home(tmp_path)
    (home / "notes").mkdir()
    (home / "notes" / "2026-11-27-airflow-retry.md").write_text("old", encoding="utf-8")
    code, out = run_cli(home, "save-note", "--from", str(src), "--date", "2026-11-27", "--slug", "airflow-retry")
    assert code == 0 and out["path"].endswith("2026-11-27-airflow-retry-2.md")
    assert (home / "notes" / "2026-11-27-airflow-retry.md").read_text(encoding="utf-8") == "old"


def test_save_note_hit_keeps_source(tmp_path):
    home, src = note_home(tmp_path, body="가나 은행 배치")
    code, out = run_cli(home, "save-note", "--from", str(src), "--date", "2026-11-27", "--slug", "x")
    assert code == 1 and out["saved"] is False and out["hits"][0]["kind"] == "banned"
    assert src.exists() and not (home / "notes").exists()


def test_save_note_broken_front_matter(tmp_path):
    home, src = note_home(tmp_path)
    src.write_text("그냥 본문\n", encoding="utf-8")
    code, out = run_cli(home, "save-note", "--from", str(src), "--date", "2026-11-27", "--slug", "x")
    assert code == 2 and out["saved"] is False and out["errors"]
    assert src.exists() and not (home / "notes").exists()
