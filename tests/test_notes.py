import json
import os
import pathlib
import subprocess
import sys

import pytest

from devlog_tools import mark_published, note_path, pending_notes

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "devlog" / "scripts" / "devlog_tools.py"


def write_note(home, name, date="2026-11-27", published="false", body="## 요약\n본문\n", type_="study"):
    d = home / "notes"
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text("---\ndate: {}\ntype: {}\ntopics: [a, b]\npublished: {}\n---\n{}".format(
        date, type_, published, body), encoding="utf-8")
    return p


def run_cli(home, *args):
    env = dict(os.environ, DEVLOG_HOME=str(home))
    r = subprocess.run([sys.executable, str(SCRIPT)] + list(args), capture_output=True, env=env)
    out = r.stdout.decode("utf-8").strip()
    return r.returncode, json.loads(out) if out else None


def test_note_path_is_unique(tmp_path):
    p1 = note_path(tmp_path, "2026-11-27", "airflow-retry")
    p1.write_text("x")
    assert p1.name == "2026-11-27-airflow-retry.md"
    p2 = note_path(tmp_path, "2026-11-27", "airflow-retry")
    assert p2.name == "2026-11-27-airflow-retry-2.md"
    p2.write_text("x")
    assert note_path(tmp_path, "2026-11-27", "airflow-retry").name == "2026-11-27-airflow-retry-3.md"


def test_note_path_does_not_create_file(tmp_path):
    p = note_path(tmp_path, "2026-11-27", "x")
    assert p.parent.is_dir() and not p.exists()


def test_note_path_sanitizes_slug(tmp_path):
    assert note_path(tmp_path, "2026-11-27", "  Airflow Retry/설정 변경!! ").name == \
        "2026-11-27-Airflow-Retry-설정-변경.md"
    assert note_path(tmp_path, "2026-11-27", "a---b__c").name == "2026-11-27-a-b-c.md"
    assert note_path(tmp_path, "2026-11-27", "../../x").name == "2026-11-27-x.md"
    assert note_path(tmp_path, "2026-11-27", "!!!").name == "2026-11-27-note.md"
    assert note_path(tmp_path, "2026-11-27", "").name == "2026-11-27-note.md"


def test_note_path_cli_rejects_bad_date(tmp_path):
    for bad in ("2026-13-01", "2026-02-30", "26-11-27", "abc"):
        code, out = run_cli(tmp_path, "note-path", "--date", bad, "--slug", "x")
        assert code == 2 and out["errors"]


def test_note_path_cli(tmp_path):
    code, out = run_cli(tmp_path, "note-path", "--date", "2026-11-27", "--slug", "x y")
    assert code == 0
    assert out["path"] == str(tmp_path / "notes" / "2026-11-27-x-y.md")


def test_pending_lists_only_unpublished_sorted(tmp_path):
    write_note(tmp_path, "2026-11-27-c.md", date="2026-11-27")
    write_note(tmp_path, "2026-11-26-b.md", date="2026-11-26", published="true")
    write_note(tmp_path, "2026-11-25-a.md", date="2026-11-25")
    r = pending_notes(tmp_path)
    assert [n["date"] for n in r["notes"]] == ["2026-11-25", "2026-11-27"]
    assert r["notes"][0]["type"] == "study" and r["notes"][0]["topics"] == ["a", "b"]
    assert pathlib.Path(r["notes"][0]["path"]).is_absolute()


def test_pending_sorts_same_date_by_name(tmp_path):
    write_note(tmp_path, "2026-11-27-b.md")
    write_note(tmp_path, "2026-11-27-a.md")
    names = [pathlib.Path(n["path"]).name for n in pending_notes(tmp_path)["notes"]]
    assert names == ["2026-11-27-a.md", "2026-11-27-b.md"]


def test_pending_ignores_non_md_and_subdirs(tmp_path):
    write_note(tmp_path, "2026-11-27-a.md")
    (tmp_path / "notes" / "x.txt").write_text("x")
    (tmp_path / "notes" / "sub").mkdir()
    write_note(tmp_path / "notes" / "sub", "2026-11-27-z.md")
    assert len(pending_notes(tmp_path)["notes"]) == 1


def test_broken_frontmatter_reported_not_raised(tmp_path):
    write_note(tmp_path, "2026-11-27-ok.md")
    (tmp_path / "notes" / "2026-11-26-bad.md").write_text("그냥 본문\n", encoding="utf-8")
    r = pending_notes(tmp_path)
    assert len(r["notes"]) == 1 and len(r["broken"]) == 1
    assert r["broken"][0].endswith("2026-11-26-bad.md")


def test_each_broken_variant_is_broken(tmp_path):
    d = tmp_path / "notes"
    d.mkdir()
    variants = {
        "nodate": "---\ntype: study\npublished: false\n---\nx\n",
        "baddate": "---\ndate: 2026-02-30\ntype: study\npublished: false\n---\nx\n",
        "badtype": "---\ndate: 2026-11-27\ntype: misc\npublished: false\n---\nx\n",
        "badpub": "---\ndate: 2026-11-27\ntype: study\npublished: maybe\n---\nx\n",
        "unclosed": "---\ndate: 2026-11-27\ntype: study\npublished: false\n",
    }
    for name, text in variants.items():
        (d / (name + ".md")).write_text(text, encoding="utf-8")
    r = pending_notes(tmp_path)
    assert r["notes"] == [] and len(r["broken"]) == len(variants)


def test_mark_published_then_not_pending(tmp_path):
    p = write_note(tmp_path, "2026-11-27-a.md")
    assert mark_published([p], "https://example.com/pr/1") == []
    assert pending_notes(tmp_path)["notes"] == []
    text = p.read_text(encoding="utf-8")
    assert "published: true" in text and "published_url: https://example.com/pr/1" in text


def test_mark_keeps_body(tmp_path):
    body = "## 요약\n한 줄\n\n## 코드\n```py\npublished: false\n```\n"
    p = write_note(tmp_path, "2026-11-27-a.md", body=body)
    mark_published([p], "https://example.com/1")
    assert p.read_text(encoding="utf-8").split("\n---\n", 1)[1] == body


def test_mark_twice_does_not_duplicate(tmp_path):
    p = write_note(tmp_path, "2026-11-27-a.md")
    mark_published([p], "https://example.com/1")
    once = p.read_text(encoding="utf-8")
    mark_published([p], "https://example.com/1")
    assert p.read_text(encoding="utf-8") == once
    mark_published([p], "https://example.com/2")
    text = p.read_text(encoding="utf-8")
    assert text.count("published: true") == 1 and text.count("published_url:") == 1
    assert "published_url: https://example.com/2" in text


def test_mark_without_url_writes_no_url_line(tmp_path):
    p = write_note(tmp_path, "2026-11-27-a.md")
    mark_published([p], None)
    text = p.read_text(encoding="utf-8")
    assert "published: true" in text and "published_url" not in text
    mark_published([p], "https://example.com/1")
    assert text != p.read_text(encoding="utf-8")
    assert p.read_text(encoding="utf-8").count("published_url:") == 1


def test_mark_preserves_crlf(tmp_path):
    p = tmp_path / "n.md"
    p.write_bytes("---\r\ndate: 2026-11-27\r\ntype: career\r\npublished: false\r\n---\r\n본문\r\n".encode("utf-8"))
    mark_published([p], "https://example.com/1")
    raw = p.read_bytes().decode("utf-8")
    assert "\n" not in raw.replace("\r\n", "")
    assert "published: true\r\npublished_url: https://example.com/1\r\n" in raw


def test_mark_broken_note_untouched_and_reported(tmp_path):
    bad = tmp_path / "bad.md"
    bad.write_text("본문만\n", encoding="utf-8")
    good = write_note(tmp_path, "2026-11-27-a.md")
    errors = mark_published([bad, good], "https://example.com/1")
    assert [e["path"] for e in errors] == [str(bad)]
    assert bad.read_text(encoding="utf-8") == "본문만\n"
    assert "published: true" in good.read_text(encoding="utf-8")


def test_mark_cli_reports_broken(tmp_path):
    bad = tmp_path / "bad.md"
    bad.write_text("본문만\n", encoding="utf-8")
    code, out = run_cli(tmp_path, "mark", str(bad), "--url", "https://example.com/1")
    assert code == 1 and out["errors"][0]["path"] == str(bad)
    good = write_note(tmp_path, "2026-11-27-a.md")
    code, out = run_cli(tmp_path, "mark", str(good))
    assert code == 0 and out["errors"] == []


def test_pending_cli(tmp_path):
    write_note(tmp_path, "2026-11-27-a.md")
    code, out = run_cli(tmp_path, "pending")
    assert code == 0 and len(out["notes"]) == 1


def test_empty_notes_dir(tmp_path):
    assert pending_notes(tmp_path) == {"notes": [], "broken": []}
    (tmp_path / "notes").mkdir()
    assert pending_notes(tmp_path) == {"notes": [], "broken": []}


def test_example_note_is_valid(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "n.md").write_bytes((ROOT / "skills" / "devlog" / "examples" / "note.example.md").read_bytes())
    r = pending_notes(tmp_path)
    assert len(r["notes"]) == 1 and r["broken"] == []


def test_note_path_caps_long_slug(tmp_path):
    p = note_path(tmp_path, "2026-11-27", "a" * 59 + "-" + "b" * 40)
    assert p.name == "2026-11-27-" + "a" * 59 + ".md"
    p = note_path(tmp_path, "2026-11-27", "c" * 100)
    assert p.name == "2026-11-27-" + "c" * 60 + ".md"


def test_mark_is_atomic(tmp_path, monkeypatch):
    import devlog_tools
    p = write_note(tmp_path, "2026-11-27-a.md")
    before = p.read_text(encoding="utf-8")

    def boom(src, dst):
        raise OSError("disk full")
    monkeypatch.setattr(devlog_tools.os, "replace", boom)
    with pytest.raises(OSError):
        mark_published([p], "https://example.com/1")
    assert p.read_text(encoding="utf-8") == before
    assert sorted(x.name for x in p.parent.iterdir()) == ["2026-11-27-a.md"]


def test_mark_keeps_file_mode(tmp_path):
    p = write_note(tmp_path, "2026-11-27-a.md")
    p.chmod(0o640)
    mark_published([p])
    if os.name != "nt":
        assert (p.stat().st_mode & 0o777) == 0o640
