import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]

def test_plugin_manifest():
    m = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert m["name"] == "devlog"
    assert m["description"]

def test_marketplace_lists_plugin():
    m = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    assert [p["name"] for p in m["plugins"]] == ["devlog"]
    assert m["plugins"][0]["source"] == "./"

def test_skill_frontmatter():
    text = (ROOT / "skills/devlog/SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: devlog\ndescription: ")

REFS = ["setup", "note", "write", "digest", "redact", "publish-github", "publish-notion", "publish-paste", "schedule", "learn-style"]

def test_all_references_exist_and_are_linked():
    skill = (ROOT / "skills/devlog/SKILL.md").read_text(encoding="utf-8")
    for r in REFS:
        assert (ROOT / f"skills/devlog/references/{r}.md").exists()
    for r in ["setup", "note", "write", "digest", "redact"]:
        assert f"references/{r}.md" in skill

def test_readme_has_install_sections():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for heading in ["## 설치", "## 처음 실행", "## 대외비 보호", "## 예약 실행", "## 자주 묻는 질문"]:
        assert heading in readme


def _skill_docs():
    base = ROOT / "skills/devlog"
    return [base / "SKILL.md"] + sorted((base / "references").glob("*.md"))


def test_documented_subcommands_exist():
    import argparse
    import re
    from devlog_tools import build_parser
    action = next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction))
    known = set(action.choices)
    used = set()
    for doc in _skill_docs() + [ROOT / "README.md"]:
        used |= set(re.findall(r"devlog_tools\.py\s+([a-z][a-z-]*)", doc.read_text(encoding="utf-8")))
    assert {"save-note", "clean-tmp", "now", "scan"} <= used, sorted(used)
    assert used <= known, sorted(used - known)


def test_referenced_documents_exist():
    import re
    for doc in _skill_docs():
        for ref in re.findall(r"references/([A-Za-z0-9_-]+)\.md", doc.read_text(encoding="utf-8")):
            assert (ROOT / "skills/devlog/references" / (ref + ".md")).exists(), (doc.name, ref)
        for ex in re.findall(r"examples/([A-Za-z0-9_.-]+\.(?:md|json))", doc.read_text(encoding="utf-8")):
            assert (ROOT / "skills/devlog/examples" / ex).exists(), (doc.name, ex)
