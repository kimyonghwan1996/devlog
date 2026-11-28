import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "privacy_scan.py"
GIT = ["git", "-c", "user.name=tester", "-c", "user.email=tester@example.com"]


def make_repo(tmp_path, files, terms=None):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for name, content in files.items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    if terms is not None:
        (tmp_path / ".privacy-terms.local").write_text(terms, encoding="utf-8")
    subprocess.run(["git", "add", "--"] + list(files), cwd=tmp_path, check=True)
    subprocess.run(GIT + ["commit", "-q", "-m", "init"], cwd=tmp_path, check=True)


def run(tmp_path):
    return subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)],
                          capture_output=True, text=True, encoding="utf-8")


def test_phone_flagged(tmp_path):
    make_repo(tmp_path, {"notes.md": "call 010-" + "9876-5432\n"})
    p = run(tmp_path)
    assert p.returncode == 1
    assert "notes.md:1" in p.stdout


def test_local_terms_flagged(tmp_path):
    make_repo(tmp_path, {"a.md": "ok\n비밀 고객 이야기\n"}, terms="비밀고객\n\n")
    p = run(tmp_path)
    assert p.returncode == 1
    assert "a.md:2" in p.stdout and "banned" in p.stdout


def test_clean_repo(tmp_path):
    make_repo(tmp_path, {"a.md": "검색 파이프라인\n"}, terms="비밀고객\n")
    assert run(tmp_path).returncode == 0


def test_allow_file_entries_pass(tmp_path):
    make_repo(tmp_path, {"a.md": "010-1234-5678 hong@gana-bank.co.kr 10.20.30.40\n"})
    assert run(tmp_path).returncode == 0


def test_binary_file_skipped(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "b.bin").write_bytes(b"\xff\xfe\x00\x80")
    subprocess.run(["git", "add", "b.bin"], cwd=tmp_path, check=True)
    assert run(tmp_path).returncode == 0


def test_this_repo_is_clean():
    p = subprocess.run([sys.executable, str(SCRIPT), str(ROOT)], capture_output=True,
                       text=True, encoding="utf-8")
    assert p.returncode == 0, p.stdout


def test_unreadable_terms_file_exits_2(tmp_path):
    make_repo(tmp_path, {"a.md": "ok\n"})
    (tmp_path / ".privacy-terms.local").write_bytes(b"\xff\xfe\x80\x81")
    p = run(tmp_path)
    assert p.returncode == 2
    assert "Traceback" not in p.stderr and p.stderr.strip()


def test_terms_file_comments_skipped(tmp_path):
    make_repo(tmp_path, {"a.md": "# 비밀고객\n"}, terms="# 비밀고객\n")
    assert run(tmp_path).returncode == 0


def test_key_match_is_masked(tmp_path):
    key = "sk-" + "Z" * 24
    make_repo(tmp_path, {"a.md": "token " + key + "\n"})
    p = run(tmp_path)
    assert p.returncode == 1
    assert "a.md:1: key sk-Z…" in p.stdout and key not in p.stdout
