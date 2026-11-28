import copy
import json
import os
import pathlib
import subprocess
import sys

from devlog_tools import check_config, load_config

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "devlog" / "scripts" / "devlog_tools.py"
GOOD = json.loads((ROOT / "skills" / "devlog" / "examples" / "config.example.json").read_text(encoding="utf-8"))


def keys(errors):
    return [e["key"] for e in errors]


def test_example_config_is_valid():
    assert check_config(GOOD) == []


def test_missing_confidentiality_mode():
    cfg = copy.deepcopy(GOOD)
    del cfg["confidentiality"]["mode"]
    assert {"key": "confidentiality.mode", "reason": "missing"} in check_config(cfg)


def test_bad_enum_names_key():
    cfg = copy.deepcopy(GOOD)
    cfg["publisher"]["type"] = "velog"
    assert keys(check_config(cfg)) == ["publisher.type"]


def test_github_requires_repo():
    cfg = copy.deepcopy(GOOD)
    del cfg["publisher"]["github"]["repo"]
    assert "publisher.github.repo" in keys(check_config(cfg))


def test_notion_does_not_require_github():
    cfg = copy.deepcopy(GOOD)
    cfg["publisher"]["type"] = "notion"
    del cfg["publisher"]["github"]
    assert check_config(cfg) == []


def test_weekly_needs_day_and_time():
    cfg = copy.deepcopy(GOOD)
    cfg["schedule"]["day"] = "friday"
    cfg["schedule"]["time"] = "25:00"
    assert set(keys(check_config(cfg))) == {"schedule.day", "schedule.time"}


def test_broken_json_does_not_raise(tmp_path):
    p = tmp_path / "config.json"
    p.write_text('{"owner": ', encoding="utf-8")
    cfg, errors = load_config(p)
    assert cfg is None and errors == [{"key": "", "reason": "invalid json"}]


def test_cli_missing_file_exits_2(tmp_path):
    env = dict(os.environ, DEVLOG_HOME=str(tmp_path))
    proc = subprocess.run([sys.executable, str(SCRIPT), "check-config"],
                          capture_output=True, text=True, encoding="utf-8", env=env)
    assert proc.returncode == 2
    assert json.loads(proc.stdout)["errors"][0]["reason"] == "missing"


def test_non_utf8_bytes_do_not_raise(tmp_path):
    p = tmp_path / "config.json"
    p.write_bytes(b"\xff\xfe{\xb0\xa1}")
    cfg, errors = load_config(p)
    assert cfg is None and errors == [{"key": "", "reason": "invalid json"}]


def test_directory_as_config_is_unreadable(tmp_path):
    p = tmp_path / "config.json"
    p.mkdir()
    cfg, errors = load_config(p)
    assert cfg is None and errors == [{"key": "", "reason": "unreadable"}]


def test_bom_config_loads(tmp_path):
    p = tmp_path / "config.json"
    p.write_bytes(b"\xef\xbb\xbf" + json.dumps(GOOD, ensure_ascii=False).encode("utf-8"))
    cfg, errors = load_config(p)
    assert errors == [] and check_config(cfg) == []


def test_taxonomy_valid_passes():
    cfg = copy.deepcopy(GOOD)
    cfg["writing"]["taxonomy"] = "카테고리는 학습·경력 중 하나, 태그는 소문자 영어"
    assert check_config(cfg) == []


def test_taxonomy_absent_passes():
    cfg = copy.deepcopy(GOOD)
    cfg["writing"].pop("taxonomy", None)
    assert check_config(cfg) == []


def test_taxonomy_empty_or_non_string_invalid():
    for bad in ["", "   ", 3, ["a"]]:
        cfg = copy.deepcopy(GOOD)
        cfg["writing"]["taxonomy"] = bad
        assert keys(check_config(cfg)) == ["writing.taxonomy"], bad


def test_monthly_day_of_month_validation():
    for bad, reason in ((None, "missing"), (0, "invalid"), (32, "invalid"), ("1", "invalid"), (True, "invalid")):
        cfg = copy.deepcopy(GOOD)
        cfg["schedule"].update(cadence="monthly")
        if bad is None:
            cfg["schedule"].pop("day_of_month", None)
        else:
            cfg["schedule"]["day_of_month"] = bad
        assert check_config(cfg) == [{"key": "schedule.day_of_month", "reason": reason}], bad
    cfg = copy.deepcopy(GOOD)
    cfg["schedule"].update(cadence="monthly", day_of_month=31)
    assert check_config(cfg) == []


def test_cadence_none_needs_no_time():
    cfg = copy.deepcopy(GOOD)
    cfg["schedule"] = {"cadence": "none", "runner": "manual"}
    assert check_config(cfg) == []


def test_cli_broken_json_exits_1(tmp_path):
    (tmp_path / "config.json").write_text('{"owner": ', encoding="utf-8")
    env = dict(os.environ, DEVLOG_HOME=str(tmp_path))
    proc = subprocess.run([sys.executable, str(SCRIPT), "check-config"],
                          capture_output=True, text=True, encoding="utf-8", env=env)
    assert proc.returncode == 1
    assert json.loads(proc.stdout) == {"ok": False, "errors": [{"key": "", "reason": "invalid json"}]}


def test_optional_key_with_wrong_type_is_invalid():
    for key, bad in (("allow", "hong@gana-bank.co.kr"), ("banned_terms", "가나은행"), ("replacements", ["a"])):
        cfg = copy.deepcopy(GOOD)
        cfg["confidentiality"][key] = bad
        assert check_config(cfg) == [{"key": "confidentiality." + key, "reason": "invalid"}], key


def test_whole_word_terms_is_optional_list_of_strings():
    cfg = copy.deepcopy(GOOD)
    cfg["confidentiality"]["whole_word_terms"] = ["LINE"]
    assert check_config(cfg) == []
    cfg["confidentiality"]["whole_word_terms"] = "LINE"
    assert [e["key"] for e in check_config(cfg)] == ["confidentiality.whole_word_terms"]
    del cfg["confidentiality"]["whole_word_terms"]
    assert check_config(cfg) == []
