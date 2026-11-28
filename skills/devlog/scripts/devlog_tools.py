#!/usr/bin/env python3
"""devlog helper script (standard library only, Python 3.9+)."""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import html
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_MISSING = object()
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def home() -> Path:
    env = os.environ.get("DEVLOG_HOME")
    return Path(env) if env else Path.home() / ".devlog"


def config_path() -> Path:
    return home() / "config.json"


def load_config(path: Path) -> Tuple[Optional[dict], List[dict]]:
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return None, [{"key": "", "reason": "missing"}]
    except UnicodeDecodeError:
        return None, [{"key": "", "reason": "invalid json"}]
    except OSError:
        return None, [{"key": "", "reason": "unreadable"}]
    try:
        cfg = json.loads(text)
    except ValueError:
        return None, [{"key": "", "reason": "invalid json"}]
    if not isinstance(cfg, dict):
        return None, [{"key": "", "reason": "invalid json"}]
    return cfg, []


def _get(cfg: Any, dotted: str) -> Any:
    cur = cfg
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def _err(key: str, reason: str) -> dict:
    return {"key": key, "reason": reason}


def _is_str_list(v: Any) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _check(cfg: dict, key: str, ok, errors: List[dict], required: bool = True) -> Any:
    """Append missing/invalid for `key`; return the value if valid, else _MISSING."""
    v = _get(cfg, key)
    if v is _MISSING:
        if required:
            errors.append(_err(key, "missing"))
        return _MISSING
    if not ok(v):
        errors.append(_err(key, "invalid"))
        return _MISSING
    return v


def _nonempty_str(v: Any) -> bool:
    return isinstance(v, str) and v.strip() != ""


def _enum(*values: str):
    return lambda v: isinstance(v, str) and v in values


def _is_str_dict(v: Any) -> bool:
    return isinstance(v, dict) and all(isinstance(k, str) and isinstance(x, str) for k, x in v.items())


def _check_publisher(cfg: dict, errors: List[dict]) -> None:
    ptype = _check(cfg, "publisher.type", _enum("github", "notion", "paste"), errors)
    if ptype == "github":
        for k in ("repo", "path", "posts_dir"):
            _check(cfg, "publisher.github." + k, _nonempty_str, errors)
        _check(cfg, "publisher.github.format.front_matter", _is_str_list, errors, required=False)
        _check(cfg, "publisher.github.format.filename", lambda v: isinstance(v, str), errors, required=False)
    elif ptype == "notion":
        _check(cfg, "publisher.notion.parent", _nonempty_str, errors)


def _check_writing(cfg: dict, errors: List[dict]) -> None:
    _check(cfg, "writing.default_type", _enum("study", "career", "ask"), errors)
    _check(cfg, "writing.reader", _nonempty_str, errors)
    _check(cfg, "writing.tone", _nonempty_str, errors)
    _check(cfg, "writing.length", _enum("short", "medium", "long"), errors)
    _check(cfg, "writing.include_code", lambda v: isinstance(v, bool), errors)
    _check(cfg, "writing.taxonomy", _nonempty_str, errors, required=False)


def _check_confidentiality(cfg: dict, errors: List[dict]) -> None:
    _check(cfg, "confidentiality.mode", _enum("restricted", "none"), errors)
    _check(cfg, "confidentiality.banned_terms", _is_str_list, errors, required=False)
    _check(cfg, "confidentiality.allow", _is_str_list, errors, required=False)
    _check(cfg, "confidentiality.whole_word_terms", _is_str_list, errors, required=False)
    _check(cfg, "confidentiality.replacements", _is_str_dict, errors, required=False)
    _check(cfg, "confidentiality.default_rules", lambda v: isinstance(v, bool), errors)


def _check_schedule(cfg: dict, errors: List[dict]) -> None:
    cadence = _check(cfg, "schedule.cadence", _enum("none", "daily", "weekly", "monthly"), errors)
    if cadence == "weekly":
        _check(cfg, "schedule.day", _enum(*DAYS), errors)
    if cadence == "monthly":
        _check(cfg, "schedule.day_of_month",
               lambda v: isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 31, errors)
    if cadence is not _MISSING and cadence != "none":
        _check(cfg, "schedule.time", lambda v: isinstance(v, str) and bool(TIME_RE.match(v)), errors)
    _check(cfg, "schedule.runner", _enum("claude", "os", "manual"), errors)


def check_config(cfg: dict) -> List[dict]:
    errors: List[dict] = []
    _check(cfg, "owner.job", _nonempty_str, errors)
    _check_publisher(cfg, errors)
    _check_writing(cfg, errors)
    _check_confidentiality(cfg, errors)
    _check(cfg, "publish.mode", _enum("draft", "direct"), errors)
    _check_schedule(cfg, errors)
    return errors


_NB = r"(?<![A-Za-z0-9])"
KEY_RES = [re.compile(p) for p in (
    _NB + r"sk-[A-Za-z0-9_-]{20,}",
    _NB + r"ghp_[A-Za-z0-9]{36}",
    _NB + r"gh[osur]_[A-Za-z0-9]{36}",
    _NB + r"github_pat_[A-Za-z0-9_]{20,}",
    _NB + r"AKIA[0-9A-Z]{16}",
    _NB + r"AIza[0-9A-Za-z_-]{35}",
    _NB + r"xox[baprs]-[A-Za-z0-9-]{10,}",
    _NB + r"ntn_[A-Za-z0-9]{20,}",
    _NB + r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
)]
IP_RE = re.compile(
    r"(?<![\d.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
    r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}"
    r"|192\.168\.\d{1,3}\.\d{1,3})(?!\d)")
# the domain must end in an alphabetic TLD, so version pins such as react@18.2.0 are not emails
# the local part starts at a boundary and is capped at 64 characters (the RFC limit), so a very
# long run of letters and digits cannot make the search quadratic
EMAIL_RE = re.compile(r"(?<![A-Za-z0-9._%+-])([A-Za-z0-9._%+-]{1,64})"
                      r"@((?:[A-Za-z0-9-]{1,63}\.){1,10}[A-Za-z]{2,24})(?![A-Za-z0-9_-])")
PHONE_RE = re.compile(r"(?<![\d+])(?:\+82[ -]?1[016789]|01[016789])[ -]?\d{3,4}[ -]?\d{4}(?!\d)")
EXAMPLE_DOMAINS = ("example.com", "example.org", "example.net")
_ASCII_CHUNK_RE = re.compile(r"[A-Za-z0-9]+")
_TAG_RE = re.compile(r"<[^<>\n]*>")
SHORT_TERM_MAX = 3  # pure-ASCII terms with at most this many letters/digits match as whole words


def _prepare(s: str) -> str:
    """NFKC and drop format (Cf) characters such as zero-width spaces."""
    s = unicodedata.normalize("NFKC", s)
    return "".join(ch for ch in s if unicodedata.category(ch) != "Cf")


def normalize(s: str, strip_tags: bool = True) -> str:
    """Reduce text to letters and digits: HTML entities decoded, <tags> removed, NFKC,
    format (Cf) characters removed, casefolded, then every non-alphanumeric character dropped."""
    s = html.unescape(s)
    if strip_tags:
        s = _TAG_RE.sub("", s)
    return "".join(ch for ch in _prepare(s).casefold() if ch.isalnum())


def _word_matcher(term: str, whole_word: bool = False):
    """Whole-word regex for a pure-ASCII term, or None when the term is matched as a substring.

    Short terms always match as whole words (so "SK" does not hit "task"). A longer term does
    so only when the user listed it in confidentiality.whole_word_terms (so "LINE" does not
    hit "pipeline"). Terms with non-ASCII letters are always matched as substrings."""
    prepared = _prepare(term)
    chunks = _ASCII_CHUNK_RE.findall(prepared)
    if not prepared.isascii() or not chunks:
        return None
    if not whole_word and sum(len(c) for c in chunks) > SHORT_TERM_MAX:
        return None
    return re.compile(_NB + r"[\W_]*".join(re.escape(c) for c in chunks) + r"(?![A-Za-z0-9])",
                      re.IGNORECASE)


def _reduced_document(lines: List[str], strip_tags: bool) -> Tuple[str, List[int]]:
    """The whole text reduced by normalize(), with the source line index of each kept character."""
    parts: List[str] = []
    owners: List[int] = []
    for i, line in enumerate(lines):
        r = normalize(line, strip_tags)
        parts.append(r)
        owners.extend([i] * len(r))
    return "".join(parts), owners


def _is_example_domain(domain: str) -> bool:
    d = domain.casefold()
    return any(d == e or d.endswith("." + e) for e in EXAMPLE_DOMAINS)


def _rule_hits(line: str) -> List[Tuple[str, str]]:
    found: List[Tuple[str, str]] = []
    for rx in KEY_RES:
        found.extend(("key", m.group(0)) for m in rx.finditer(line))
    found.extend(("ip", m.group(0)) for m in IP_RE.finditer(line))
    found.extend(("email", m.group(0)) for m in EMAIL_RE.finditer(line)
                 if m.group(1) != "git" and not _is_example_domain(m.group(2)))
    found.extend(("phone", m.group(0)) for m in PHONE_RE.finditer(line))
    return found


def scan_text(text: str, cfg: dict) -> List[dict]:
    conf = cfg.get("confidentiality") if isinstance(cfg, dict) else None
    conf = conf if isinstance(conf, dict) else {}
    terms = conf.get("banned_terms") or [] if conf.get("mode") != "none" else []
    default_rules = conf.get("default_rules") is True
    allow = set(conf.get("allow") or [])  # applies to rule hits only, never to banned terms
    whole = conf.get("whole_word_terms")
    whole_words = set(whole) if isinstance(whole, list) else set()
    lines = text.splitlines()
    banned: List[List[str]] = [[] for _ in lines]
    reduced: Optional[List[Tuple[str, List[int]]]] = None
    for term in terms:
        if not isinstance(term, str):
            continue
        rx = _word_matcher(term, term in whole_words)
        if rx is not None:
            found = {i for i, line in enumerate(lines) if rx.search(_prepare(line))}
            # a short term split by a line break is reported on the line where it starts
            found |= {i for i in range(len(lines) - 1)
                      if i not in found and i + 1 not in found
                      and rx.search(_prepare(lines[i] + " " + lines[i + 1]))}
        else:
            nterm = normalize(term)
            if not nterm:
                continue
            if reduced is None:
                # with tags removed (catches Acme<br>Corp) and kept (catches Map<AcmeCorp>)
                reduced = [_reduced_document(lines, True), _reduced_document(lines, False)]
            found = set()
            for doc, owners in reduced:
                pos = doc.find(nterm)
                while pos != -1:
                    found.add(owners[pos])
                    pos = doc.find(nterm, pos + 1)
        for i in found:
            if term not in banned[i]:
                banned[i].append(term)
    hits: List[dict] = []
    for i, line in enumerate(lines):
        for term in banned[i]:
            hits.append({"line": i + 1, "kind": "banned", "match": term})
        if default_rules:
            for kind, match in _rule_hits(line):
                if match not in allow:
                    hits.append({"line": i + 1, "kind": kind, "match": match})
    return hits


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RESULTS = ("published", "draft", "blocked", "empty", "failed")


def _valid_date(s: Any) -> bool:
    if not isinstance(s, str) or not DATE_RE.match(s):
        return False
    try:
        dt.datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        return False
    return True


SLUG_MAX = 60


def notes_dir(h: Path) -> Path:
    return Path(h) / "notes"


def _slugify(slug: str) -> str:
    s = unicodedata.normalize("NFC", slug)
    s = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in s)
    # capped so the note path stays short on Windows (MAX_PATH)
    return re.sub(r"-{2,}", "-", s).strip("-")[:SLUG_MAX].rstrip("-") or "note"


def note_path(h: Path, date: str, slug: str) -> Path:
    """Return a free notes/<date>-<slug>[-N].md path; creates notes/ but not the file."""
    if not _valid_date(date):
        raise ValueError("invalid date: " + str(date))
    d = notes_dir(h)
    d.mkdir(parents=True, exist_ok=True)
    base = date + "-" + _slugify(slug)
    p = d / (base + ".md")
    n = 2
    while p.exists():
        p = d / "{}-{}.md".format(base, n)
        n += 1
    return p


def _split_frontmatter(lines: List[str]) -> Optional[Tuple[int, int]]:
    """Indexes (open, close) of the --- fences, or None."""
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return 0, i
    return None


def _parse_note(text: str) -> Optional[dict]:
    """Parsed frontmatter {date, type, topics, published} or None when broken."""
    lines = text.splitlines()
    span = _split_frontmatter(lines)
    if span is None:
        return None
    kv: Dict[str, str] = {}
    for line in lines[span[0] + 1:span[1]]:
        if ":" in line:
            k, v = line.split(":", 1)
            kv[k.strip()] = v.strip()
    if not _valid_date(kv.get("date")) or kv.get("type") not in ("study", "career") \
            or kv.get("published") not in ("true", "false"):
        return None
    topics: List[str] = []
    raw = kv.get("topics", "")
    if raw.startswith("[") and raw.endswith("]"):
        topics = [t.strip() for t in raw[1:-1].split(",") if t.strip()]
    return {"date": kv["date"], "type": kv["type"], "topics": topics,
            "published": kv["published"] == "true"}


def pending_notes(h: Path) -> dict:
    notes: List[dict] = []
    broken: List[str] = []
    d = notes_dir(h)
    files = sorted(p for p in d.glob("*.md") if p.is_file()) if d.is_dir() else []
    for p in files:
        try:
            meta = _parse_note(p.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError):
            meta = None
        if meta is None:
            broken.append(str(p.resolve()))
        elif not meta["published"]:
            notes.append({"path": str(p.resolve()), "date": meta["date"],
                          "type": meta["type"], "topics": meta["topics"], "_name": p.name})
    notes.sort(key=lambda n: (n["date"], n.pop("_name")))
    return {"notes": notes, "broken": broken}


def _eol(line: str) -> str:
    return line[len(line.rstrip("\r\n")):] or "\n"


def _mark_text(text: str, url: Optional[str]) -> Optional[str]:
    """Return the updated text, or None if the frontmatter is broken."""
    if _parse_note(text) is None:
        return None
    lines = text.splitlines(keepends=True)
    close = _split_frontmatter(lines)[1]
    head = lines[1:close]
    pub = next(i for i, l in enumerate(head) if l.split(":", 1)[0].strip() == "published")
    head[pub] = "published: true" + _eol(head[pub])
    if url is not None:
        urls = [i for i, l in enumerate(head) if l.split(":", 1)[0].strip() == "published_url"]
        new = "published_url: " + url
        if urls:
            head[urls[0]] = new + _eol(head[urls[0]])
            for i in reversed(urls[1:]):
                del head[i]
        else:
            head.insert(pub + 1, new + _eol(head[pub]))
    return "".join([lines[0]] + head + lines[close:])


def mark_published(paths: List[Path], url: Optional[str] = None) -> List[dict]:
    """Mark notes published; returns errors for notes left untouched."""
    errors: List[dict] = []
    for p in paths:
        p = Path(p)
        try:
            with open(p, encoding="utf-8-sig", newline="") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            errors.append({"path": str(p), "reason": "unreadable: " + type(e).__name__})
            continue
        new = _mark_text(text, url)
        if new is None:
            errors.append({"path": str(p), "reason": "broken frontmatter"})
        elif new != text:
            _atomic_write(p, new)
    return errors


def _month_day(year: int, month: int, day: int) -> dt.date:
    return dt.date(year, month, min(day, calendar.monthrange(year, month)[1]))


def last_due(schedule: dict, now: dt.datetime) -> Optional[dt.datetime]:
    cadence = schedule.get("cadence")
    if cadence not in ("daily", "weekly", "monthly"):
        return None
    hh, mm = (int(x) for x in schedule["time"].split(":"))
    t = dt.time(hh, mm)
    if cadence == "daily":
        cand = dt.datetime.combine(now.date(), t)
        return cand if cand <= now else cand - dt.timedelta(days=1)
    if cadence == "weekly":
        back = (now.weekday() - DAYS.index(schedule["day"])) % 7
        cand = dt.datetime.combine(now.date() - dt.timedelta(days=back), t)
        return cand if cand <= now else cand - dt.timedelta(days=7)
    dom = schedule["day_of_month"]
    cand = dt.datetime.combine(_month_day(now.year, now.month, dom), t)
    if cand <= now:
        return cand
    y, m = (now.year - 1, 12) if now.month == 1 else (now.year, now.month - 1)
    return dt.datetime.combine(_month_day(y, m, dom), t)


def _naive(d: dt.datetime) -> dt.datetime:
    return d.astimezone().replace(tzinfo=None) if d.tzinfo else d


def is_due(cfg: dict, state: dict, now: dt.datetime) -> dict:
    schedule = cfg.get("schedule") or {}
    ld = last_due(schedule, now)
    scheduled = ld.isoformat(timespec="seconds") if ld else None
    if schedule.get("runner") == "manual" or ld is None:
        return {"due": False, "scheduled_for": scheduled}
    last_run = None
    if isinstance(state, dict) and state.get("last_result") != "failed":
        try:
            last_run = _naive(dt.datetime.fromisoformat(str(state.get("last_run"))))
        except ValueError:
            last_run = None
    return {"due": last_run is None or last_run < ld, "scheduled_for": scheduled}


def state_path(h: Path) -> Path:
    return Path(h) / "state.json"


def load_state(h: Path) -> dict:
    try:
        st = json.loads(state_path(h).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return st if isinstance(st, dict) else {}


def _atomic_write(path: Path, text: str) -> None:
    """Write text (newlines as given) through a temp file and os.replace, keeping the file mode."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        try:
            os.chmod(tmp, stat.S_IMODE(os.stat(str(path)).st_mode))
        except OSError:
            pass
        os.replace(tmp, str(path))
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _write_state(h: Path, data: dict) -> None:
    h = Path(h)
    h.mkdir(parents=True, exist_ok=True)
    _atomic_write(state_path(h), json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def record_run(h: Path, result: str, url: Optional[str], now: dt.datetime) -> None:
    if result not in RESULTS:
        raise ValueError("invalid result: " + str(result))
    at = now.isoformat(timespec="seconds")
    if result == "empty":
        # nothing happened, so an earlier unreported result must stay reportable
        st = load_state(h)
        st.setdefault("last_url", None)
        st.setdefault("notified", True)
        st["last_run"], st["last_result"] = at, result
        _write_state(h, st)
        return
    _write_state(h, {"last_run": at, "last_result": result, "last_url": url, "notified": False,
                     "notice": {"result": result, "url": url, "at": at}})


def ack_state(h: Path) -> None:
    if not state_path(Path(h)).exists():
        return
    st = load_state(Path(h))
    st["notified"] = True
    _write_state(h, st)


def _remove(p: Path) -> None:
    """Delete a file, link or folder tree without following links."""
    if p.is_dir() and not p.is_symlink():
        for child in p.iterdir():
            _remove(child)
        p.rmdir()
        return
    try:
        p.unlink()
    except PermissionError:
        os.chmod(str(p), stat.S_IWRITE)  # read-only files on Windows
        p.unlink()


def clean_tmp(h: Path) -> int:
    """Empty <home>/tmp (creating it when missing); return the number of top-level entries removed."""
    t = Path(h) / "tmp"
    if t.is_symlink():
        raise ValueError("tmp is a symlink: " + str(t))
    if not t.exists():
        t.mkdir(parents=True)
        return 0
    if t.resolve() != Path(h).resolve() / "tmp":
        raise ValueError("tmp resolves elsewhere: " + str(t.resolve()))
    entries = list(t.iterdir())
    for e in entries:
        _remove(e)
    return len(entries)


def save_note(h: Path, src: Path, date: str, slug: str, cfg: dict) -> Tuple[Optional[Path], List[dict]]:
    """Scan a finished note and move it to a free notes/ path; returns (path, hits)."""
    text = Path(src).read_text(encoding="utf-8-sig")
    if _parse_note(text) is None:
        raise ValueError("broken frontmatter")
    hits = scan_text(text, cfg)
    if hits:
        return None, hits
    dest = note_path(h, date, slug)
    shutil.move(str(src), str(dest))
    return dest, []


def emit(obj: Dict[str, Any]) -> None:
    sys.stdout.buffer.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))


def cmd_check_config(_args: argparse.Namespace) -> int:
    cfg, errors = load_config(config_path())
    if cfg is not None:
        errors = check_config(cfg)
    emit({"ok": not errors, "errors": errors})
    if errors and errors[0] == {"key": "", "reason": "missing"}:
        return 2
    return 1 if errors else 0


def cmd_scan(args: argparse.Namespace) -> int:
    cfg, errors = load_config(config_path())
    if cfg is not None:
        errors = check_config(cfg)
    text = ""
    if not errors:
        try:
            text = Path(args.file).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            errors = [{"key": str(args.file), "reason": "unreadable: " + type(e).__name__}]
    if errors:
        emit({"clean": False, "hits": [], "errors": errors})
        return 2
    hits = scan_text(text, cfg)
    emit({"clean": not hits, "hits": hits})
    return 1 if hits else 0


def _valid_config() -> Tuple[Optional[dict], List[dict]]:
    cfg, errors = load_config(config_path())
    if cfg is not None:
        errors = check_config(cfg)
    return cfg, errors


def _parse_now(s: Optional[str]) -> dt.datetime:
    return _naive(dt.datetime.fromisoformat(s)) if s else dt.datetime.now()


def cmd_note_path(args: argparse.Namespace) -> int:
    if not _valid_date(args.date):
        emit({"errors": [{"key": "date", "reason": "invalid"}]})
        return 2
    emit({"path": str(note_path(home(), args.date, args.slug))})
    return 0


def cmd_pending(_args: argparse.Namespace) -> int:
    emit(pending_notes(home()))
    return 0


def cmd_mark(args: argparse.Namespace) -> int:
    errors = mark_published([Path(p) for p in args.paths], args.url)
    bad = {e["path"] for e in errors}
    emit({"marked": [p for p in args.paths if str(Path(p)) not in bad], "errors": errors})
    return 1 if errors else 0


def cmd_due(args: argparse.Namespace) -> int:
    cfg, errors = _valid_config()
    now = None
    if not errors:
        try:
            now = _parse_now(args.now)
        except ValueError:
            errors = [{"key": "now", "reason": "invalid"}]
    if errors:
        emit({"due": False, "scheduled_for": None, "errors": errors})
        return 2
    emit(is_due(cfg, load_state(home()), now))
    return 0


def cmd_record_run(args: argparse.Namespace) -> int:
    _cfg, errors = _valid_config()
    if errors:
        emit({"ok": False, "errors": errors})
        return 2
    record_run(home(), args.result, args.url, dt.datetime.now())
    emit({"ok": True})
    return 0


def cmd_ack(_args: argparse.Namespace) -> int:
    ack_state(home())
    emit({"ok": True})
    return 0


def cmd_now(_args: argparse.Namespace) -> int:
    now = dt.datetime.now().astimezone()
    emit({"date": now.strftime("%Y-%m-%d"), "datetime": now.strftime("%Y-%m-%dT%H:%M:%S"),
          "utc_offset": now.strftime("%z")})
    return 0


def cmd_clean_tmp(_args: argparse.Namespace) -> int:
    try:
        removed = clean_tmp(home())
    except (ValueError, OSError) as e:
        emit({"removed": 0, "errors": [{"key": "tmp", "reason": str(e)}]})
        return 2
    emit({"removed": removed})
    return 0


def cmd_save_note(args: argparse.Namespace) -> int:
    cfg, errors = _valid_config()
    if not errors and not _valid_date(args.date):
        errors = [{"key": "date", "reason": "invalid"}]
    if not errors:
        try:
            dest, hits = save_note(home(), Path(args.src), args.date, args.slug, cfg)
        except (OSError, UnicodeDecodeError, ValueError) as e:
            errors = [{"key": str(args.src), "reason": str(e) if isinstance(e, ValueError)
                       else "unreadable: " + type(e).__name__}]
    if errors:
        emit({"saved": False, "errors": errors})
        return 2
    if hits:
        emit({"saved": False, "hits": hits})
        return 1
    emit({"saved": True, "path": str(dest)})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="devlog_tools")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check-config", help="validate config.json")
    p.set_defaults(func=cmd_check_config)
    p = sub.add_parser("scan", help="scan a file for confidential terms and secrets")
    p.add_argument("file")
    p.set_defaults(func=cmd_scan)
    p = sub.add_parser("note-path", help="compute a free path for a new note")
    p.add_argument("--date", required=True)
    p.add_argument("--slug", required=True)
    p.set_defaults(func=cmd_note_path)
    p = sub.add_parser("pending", help="list unpublished notes")
    p.set_defaults(func=cmd_pending)
    p = sub.add_parser("mark", help="mark notes as published")
    p.add_argument("paths", nargs="+")
    p.add_argument("--url")
    p.set_defaults(func=cmd_mark)
    p = sub.add_parser("due", help="is a scheduled run overdue")
    p.add_argument("--now")
    p.set_defaults(func=cmd_due)
    p = sub.add_parser("record-run", help="record the result of a run")
    p.add_argument("--result", required=True, choices=RESULTS)
    p.add_argument("--url")
    p.set_defaults(func=cmd_record_run)
    p = sub.add_parser("ack", help="mark the last run result as shown to the user")
    p.set_defaults(func=cmd_ack)
    p = sub.add_parser("now", help="local date, time and UTC offset")
    p.set_defaults(func=cmd_now)
    p = sub.add_parser("clean-tmp", help="empty <home>/tmp, creating it when missing")
    p.set_defaults(func=cmd_clean_tmp)
    p = sub.add_parser("save-note", help="scan a finished note and move it into notes/")
    p.add_argument("--from", dest="src", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--slug", required=True)
    p.set_defaults(func=cmd_save_note)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
