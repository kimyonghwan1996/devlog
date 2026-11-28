import copy
import json
import os
import pathlib
import subprocess
import sys
import unicodedata

from devlog_tools import normalize, scan_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "devlog" / "scripts" / "devlog_tools.py"
GOOD = json.loads((ROOT / "skills" / "devlog" / "examples" / "config.example.json").read_text(encoding="utf-8"))

CFG = {"confidentiality": {"mode": "restricted", "banned_terms": ["가나은행", "ABC시스템"],
                           "default_rules": True, "allow": []}}


def make(**over):
    cfg = copy.deepcopy(CFG)
    cfg["confidentiality"].update(over)
    return cfg


def kinds(text, cfg=CFG):
    return [(h["line"], h["kind"]) for h in scan_text(text, cfg)]


def test_normalize():
    assert normalize("A B\tc\n 시스템") == "abc시스템"
    assert normalize(unicodedata.normalize("NFD", "가나")) == "가나"


def test_exact_term():            assert kinds("가나은행 프로젝트") == [(1, "banned")]
def test_spacing_variant():       assert kinds("가나 은행 프로젝트") == [(1, "banned")]
def test_case_variant():          assert kinds("abc 시스템 연동") == [(1, "banned")]
def test_spacing_and_case_term():
    cfg = make(banned_terms=["A B C 시스템"])
    assert kinds("abc시스템 도입", cfg) == [(1, "banned")]
    assert kinds("a b c 시 스 템", cfg) == [(1, "banned")]
def test_nfd_hangul():            assert kinds(unicodedata.normalize("NFD", "가나은행")) == [(1, "banned")]
def test_line_numbers():          assert kinds("a\nb\nABC시스템") == [(3, "banned")]
def test_clean_text():            assert kinds("금융권 고객사의 검색 파이프라인") == []
def test_api_key():               assert kinds("token = sk-" + "a" * 24) == [(1, "key")]
def test_private_ip():            assert kinds("curl http://10.20.30.40:9200") == [(1, "ip")]
def test_loopback_not_flagged():  assert kinds("127.0.0.1 0.0.0.0 localhost") == []
def test_example_email_ok():      assert kinds("user@example.com") == []
def test_real_email_flagged():    assert kinds("mail hong@gana-bank.co.kr") == [(1, "email")]
def test_phone():                 assert kinds("010-1234-5678") == [(1, "phone")]


def test_ip_ranges():
    assert kinds("172." + "16.0.1") == [(1, "ip")]
    assert kinds("172." + "31.255.1") == [(1, "ip")]
    assert kinds("192." + "168.0.10") == [(1, "ip")]
    assert kinds("172." + "32.0.1") == []
    assert kinds("172." + "15.0.1") == []
    assert kinds("8.8.8.8") == []


def test_empty_and_blank_terms_never_match():
    cfg = make(banned_terms=["", "   ", "\t"])
    assert kinds("금융권 고객사의 검색 파이프라인\n\n두번째 줄", cfg) == []


def test_match_is_configured_term():
    hits = scan_text("가나 은행 프로젝트", CFG)
    assert hits == [{"line": 1, "kind": "banned", "match": "가나은행"}]


def test_hit_order_on_one_line():
    line = "010-1234-5678 hong@gana-bank.co.kr 10.20.30.40 sk-" + "a" * 24 + " 가나은행"
    assert [h["kind"] for h in scan_text(line, CFG)] == ["banned", "key", "ip", "email", "phone"]


def test_allow_list():
    cfg = make(allow=["hong@gana-bank.co.kr"])
    assert kinds("hong@gana-bank.co.kr", cfg) == []


def test_default_rules_off():
    cfg = make(default_rules=False)
    assert kinds("010-1234-5678 가나은행", cfg) == [(1, "banned")]


def test_mode_none_skips_banned():
    cfg = make(mode="none")
    assert kinds("가나은행 010-1234-5678", cfg) == [(1, "phone")]


def run(args, home):
    env = dict(os.environ, DEVLOG_HOME=str(home))
    return subprocess.run([sys.executable, str(SCRIPT)] + args, env=env,
                          capture_output=True, text=True, encoding="utf-8")


def test_cli_exit_codes(tmp_path):
    cfg = copy.deepcopy(GOOD)
    cfg["confidentiality"].update(mode="restricted", banned_terms=["가나은행"], default_rules=True)
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    clean = tmp_path / "clean.md"
    clean.write_text("검색 파이프라인 이야기\n", encoding="utf-8")
    dirty = tmp_path / "dirty.md"
    dirty.write_text("﻿첫 줄\n가나 은행\n", encoding="utf-8")

    p = run(["scan", str(clean)], home)
    assert p.returncode == 0
    assert json.loads(p.stdout) == {"clean": True, "hits": []}

    p = run(["scan", str(dirty)], home)
    assert p.returncode == 1
    assert json.loads(p.stdout) == {"clean": False,
                                    "hits": [{"line": 2, "kind": "banned", "match": "가나은행"}]}

    p = run(["scan", str(clean)], tmp_path / "nohome")
    assert p.returncode == 2
    out = json.loads(p.stdout)
    assert out["clean"] is False and out["hits"] == [] and out["errors"]

    p = run(["scan", str(tmp_path / "nope.md")], home)
    assert p.returncode == 2
    assert json.loads(p.stdout)["errors"]


def test_cli_invalid_config_exit_2(tmp_path):
    (tmp_path / "config.json").write_text("{}", encoding="utf-8")
    f = tmp_path / "a.md"
    f.write_text("x", encoding="utf-8")
    p = run(["scan", str(f)], tmp_path)
    assert p.returncode == 2
    assert json.loads(p.stdout)["errors"]


def test_hyphenated_slugs_not_flagged():
    assert kinds("task-oriented-dialogue-system-design") == []
    assert kinds("risk-assessment-for-the-pipeline") == []


def test_timestamp_not_phone():
    assert kinds("1700106123456") == []


def test_key_boundaries_still_flagged():
    key = "sk-" + "a" * 24
    for text in (key, "x " + key, "t=" + key, 'k="' + key + '"', "k='" + key):
        assert kinds(text) == [(1, "key")], text


def test_phone_forms_still_flagged():
    assert kinds("010-1234-5678") == [(1, "phone")]
    assert kinds("010" + "12345678") == [(1, "phone")]
    assert kinds("tel: 010" + "12345678.") == [(1, "phone")]


def test_format_chars_do_not_bypass_banned():
    for ch in ("​", "­", "⁠"):
        assert kinds("가나" + ch + "은행") == [(1, "banned")], repr(ch)


# --- banned-term matching: separators, line breaks, ASCII word boundaries ---

ACME = make(banned_terms=["Acme Corp"], default_rules=False)


def test_ascii_term_separator_variants():
    for text in ("Acme Corp", "acme-corp", "Acme_Corp", "Acme.Corp", "AcmeCorp",
                 "acme-corp-batch-fix", "ACME  CORP", "Acme Corp의 배치", "x AcmeCorp가 맡은"):
        assert kinds(text, ACME) == [(1, "banned")], text


def test_ascii_term_across_line_break():
    assert kinds("intro Acme\nCorp team", ACME) == [(1, "banned")]


def test_ascii_short_term_needs_word_boundary():
    cfg = make(banned_terms=["SK", "LG"], default_rules=False)
    assert kinds("task disk ask algorithm", cfg) == []
    assert kinds("SK 프로젝트", cfg) == [(1, "banned")]
    assert kinds("sk-batch", cfg) == [(1, "banned")]
    assert kinds("LG의 설비", cfg) == [(1, "banned")]


def test_fullwidth_term_variant():
    assert kinds("ＡＢＣ시스템 연동") == [(1, "banned")]


def test_non_ascii_term_punctuation_variants():
    for text in ("가나·은행", "가나-은행", "가나_은행", "가나.은행", "ABC_시스템", "abc-시스템"):
        assert kinds(text) == [(1, "banned")], text


def test_non_ascii_term_across_line_break():
    assert kinds("가나\n은행") == [(1, "banned")]
    assert kinds("첫 줄\n고객은 가나\n은행이다") == [(2, "banned")]


def test_line_break_hit_not_duplicated():
    assert kinds("가나은행 가나\n은행") == [(1, "banned")]
    # each occurrence is reported on the line of its first character
    assert kinds("가나\n은행 가나은행") == [(1, "banned"), (2, "banned")]
    assert kinds("가나은행\n가나은행") == [(1, "banned"), (2, "banned")]


def test_normalize_drops_punctuation_and_nfkc():
    assert normalize("가나·은행") == "가나은행"
    assert normalize("ABC_시스템") == "abc시스템"
    assert normalize("ＡＢＣ") == "abc"


def test_punctuation_only_term_skipped():
    cfg = make(banned_terms=["--", "·"], default_rules=False)
    assert kinds("a -- b · c", cfg) == []


# --- default rules: email false positives ---

def test_version_pins_are_not_emails():
    for text in ("npm install react@18.2.0", "python@3.12", "node@20", "node@20.11.1"):
        assert kinds(text) == [], text


def test_example_subdomains_ok():
    assert kinds("a@mail.example.com b@x.example.org c@example.net") == []


def test_git_ssh_remote_not_email():
    assert kinds("git clone git@github.com:owner/repo.git") == []
    assert kinds("git@gitlab.com:group/repo.git") == []


def test_email_still_flagged():
    assert kinds("mail hong@gana-bank.co.kr.") == [(1, "email")]
    assert kinds("gitlab" + "@gana-bank.co.kr") == [(1, "email")]


# --- default rules: more key and phone shapes ---

def test_more_key_shapes():
    for key in ("gho_" + "a" * 36, "ghu_" + "B" * 36, "ghs_" + "1" * 36, "ghr_" + "c" * 36,
                "AI" + "za" + "x" * 35,
                "ey" + "J" + "a" * 12 + "." + "b" * 12 + "." + "c" * 12):
        assert kinds("token=" + key) == [(1, "key")], key
        assert kinds("x" + key) == [], key


def test_phone_spaced_and_country_code():
    for text in ("010 " + "1234 5678", "+82 10-" + "1234-5678", "+82-10-" + "1234-5678",
                 "+8210" + "12345678"):
        assert kinds(text) == [(1, "phone")], text
    assert kinds("1010 " + "1234 56789") == []


# --- correction round: long terms match on the text reduced to letters and digits ---

JOINED = make(banned_terms=["AcmeCorp", "ProjectX", "Acme Corp", "가나은행"], default_rules=False)


def banned_on(text, cfg=JOINED):
    return [(h["line"], h["match"]) for h in scan_text(text, cfg) if h["kind"] == "banned"]


def test_one_token_ascii_term_matches_joined_forms():
    cfg = make(banned_terms=["AcmeCorp"], default_rules=False)
    for text in ("Acme Corp", "acme-corp-batch-fix", "acme_corp", "Acme.Corp",
                 "AcmeCorpClient", "acmeCorpClient", "class AcmeCorpService:"):
        assert kinds(text, cfg) == [(1, "banned")], text
    cfg = make(banned_terms=["ProjectX"], default_rules=False)
    for text in ("Project X", "project-x", "PROJECT_X 배포"):
        assert kinds(text, cfg) == [(1, "banned")], text


def test_spaced_ascii_term_matches_inside_identifiers():
    for text in ("AcmeCorpClient()", "acmecorpdb", "Acme&nbsp;Corp", "Acme<br>Corp"):
        assert kinds(text, ACME) == [(1, "banned")], text


def test_non_ascii_term_symbols_between_syllables():
    for text in ("가나+은행", "가나~은행", "가나`은행", "가나🏦은행", "가나<b>은행</b>"):
        assert kinds(text) == [(1, "banned")], text


def test_wrapped_blockquote_and_three_lines():
    assert kinds("> 가나\n> 은행") == [(1, "banned")]
    assert kinds("앞\n가\n나\n은행") == [(2, "banned")]
    assert kinds("x Acme\n\nCorp", ACME) == [(1, "banned")]


def test_each_occurrence_reported_on_its_first_line():
    assert banned_on("가나은행\n다른 줄\n가나\n은행", make(banned_terms=["가나은행"])) == \
        [(1, "가나은행"), (3, "가나은행")]
    assert banned_on("가나은행 가나은행", make(banned_terms=["가나은행"])) == [(1, "가나은행")]


def test_short_ascii_terms_keep_word_boundaries():
    cfg = make(banned_terms=["SK", "LG", "NC", "ABC"], default_rules=False)
    assert kinds("task disk sketch algorithm function async abcd", cfg) == []
    assert kinds("SK\n하이닉스", cfg) == [(1, "banned")]
    assert kinds("worked at NC", cfg) == [(1, "banned")]
    assert kinds("ABC 연동", cfg) == [(1, "banned")]


def test_allow_never_suppresses_banned():
    cfg = make(allow=["가나은행", "ABC시스템", "hong@gana-bank.co.kr"])
    assert kinds("가나은행 hong@gana-bank.co.kr") == [(1, "banned"), (1, "email")]
    assert kinds("가나은행 hong@gana-bank.co.kr", cfg) == [(1, "banned")]


def test_term_inside_angle_brackets_still_hits():
    cfg = make(banned_terms=["AcmeCorp", "가나은행"], default_rules=False)
    for text in ("Map<AcmeCorpClient> m", "<가나은행>", "<span>Acme Corp</span>"):
        assert kinds(text, cfg) == [(1, "banned")], text


# --- whole-word terms and long lines ---

def _cfg_with(terms, whole=None, **extra):
    conf = {"mode": "restricted", "banned_terms": terms, "default_rules": True, "allow": []}
    if whole is not None:
        conf["whole_word_terms"] = whole
    conf.update(extra)
    return {"confidentiality": conf}


def test_long_ascii_term_matches_inside_words_by_default():
    assert kinds("data pipeline 구축", _cfg_with(["LINE"])) == [(1, "banned")]


def test_whole_word_term_does_not_match_inside_words():
    cfg = _cfg_with(["LINE", "Meta"], whole=["LINE", "Meta"])
    assert kinds("data pipeline 구축, metadata 정리", cfg) == []


def test_whole_word_term_still_matches_as_a_word():
    cfg = _cfg_with(["LINE"], whole=["LINE"])
    for text in ("LINE 메신저 연동", "line에서 받은 요청", "our-line-bot", "(Line)", "LINE"):
        assert kinds(text, cfg) == [(1, "banned")], text


def test_whole_word_multi_chunk_term_allows_separators():
    cfg = _cfg_with(["Acme Corp"], whole=["Acme Corp"])
    assert kinds("acme-corp 배치", cfg) == [(1, "banned")]
    assert kinds("acme_corp", cfg) == [(1, "banned")]
    assert kinds("macmecorporate", cfg) == []


def test_whole_word_applies_only_to_listed_terms():
    cfg = _cfg_with(["LINE", "AcmeCorp"], whole=["LINE"])
    assert kinds("pipeline", cfg) == []
    assert kinds("AcmeCorpClient", cfg) == [(1, "banned")]


def test_whole_word_is_ignored_for_non_ascii_terms():
    cfg = _cfg_with(["가나은행"], whole=["가나은행"])
    assert kinds("가나 은행에서", cfg) == [(1, "banned")]


def test_whole_word_term_split_by_line_break():
    cfg = _cfg_with(["Acme Corp"], whole=["Acme Corp"])
    assert kinds("Acme\nCorp", cfg) == [(1, "banned")]


def test_very_long_line_scans_quickly():
    import time
    line = "a1" * 500_000
    start = time.perf_counter()
    assert kinds(line + "\n" + line + "@" + "\n", _cfg_with([])) == []
    assert time.perf_counter() - start < 5


def test_email_after_long_run_still_found():
    assert kinds("x" * 30 + " hong@gana-bank.co.kr", _cfg_with([])) == [(1, "email")]


def test_email_with_local_part_at_the_limit():
    local = "a" * 64
    assert kinds(local + "@gana-bank.co.kr", _cfg_with([])) == [(1, "email")]
