"""技能打包完整性：SKILL.md、references、scripts、templates 与 README。"""

from __future__ import annotations

import os
from pathlib import Path

from conftest import REPO_ROOT, SCRIPTS_DIR, SKILL_DIR, TEMPLATES_DIR


def test_skill_md_frontmatter_and_key_content() -> None:
    skill_md = SKILL_DIR / "SKILL.md"
    assert skill_md.is_file()
    text = skill_md.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    front = text.split("---\n", 2)[1]
    assert "name: groot-agent-dev" in front
    desc_line = next(l for l in front.splitlines() if l.startswith("description:"))
    assert len(desc_line.split(":", 1)[1].strip()) >= 20
    for needle in (
        "superpowers:brainstorming",
        "superpowers:writing-plans",
        "superpowers:test-driven-development",
        "init.sh",
        "./ga",
        ".groot-agent.yaml",
        "GROOT_HOME",
        "GROOT_URL",
        "README.md",
    ):
        assert needle in text, needle


def test_references_complete() -> None:
    expected = [
        "agent-contract.md",
        "config.md",
        "workflow.md",
        "readme-spec.md",
        "mcp-cookbook.md",
    ]
    refs = SKILL_DIR / "references"
    for name in expected:
        path = refs / name
        assert path.is_file(), name
        assert len(path.read_text(encoding="utf-8").strip()) > 200, name


def test_scripts_present_and_executable() -> None:
    scripts = [
        "_common.sh",
        "init.sh",
        "new-agent.sh",
        "deploy.sh",
        "gen-skills.sh",
        "check.sh",
        "smoke.sh",
        "remove-agent.sh",
        "env.sh",
    ]
    for name in scripts:
        path = SCRIPTS_DIR / name
        assert path.is_file(), name
        if name != "_common.sh":
            assert os.access(path, os.X_OK), name


def test_templates_present() -> None:
    expected = [
        "ga",
        "groot-agent.example.yaml",
        "workspace-rules.md",
        "agent.md",
        "agent-readme.md",
        "skill.md",
        "mcp-generic.json",
        "mcp-remote.json",
        "mcp-api-proxy.json",
        "mcp-cmd-exec.json",
        "mcp-file-system.json",
        "mcp-web-fetch.json",
    ]
    for name in expected:
        assert (TEMPLATES_DIR / name).is_file(), name
    assert "GROOT_HOME" in (TEMPLATES_DIR / "groot-agent.example.yaml").read_text(encoding="utf-8")
    assert "GROOT_URL" in (TEMPLATES_DIR / "groot-agent.example.yaml").read_text(encoding="utf-8")
    import json

    api_proxy = json.loads((TEMPLATES_DIR / "mcp-api-proxy.json").read_text(encoding="utf-8"))
    assert api_proxy["env"].get("GROOT_API_KEY") == "__GROOT_API_KEY__"
    generic = json.loads((TEMPLATES_DIR / "mcp-generic.json").read_text(encoding="utf-8"))
    assert generic["isActive"] is True
    assert generic["command"] == "__MCP_COMMAND__"
    assert "limbs" not in json.dumps(generic, ensure_ascii=False).lower()
    remote = json.loads((TEMPLATES_DIR / "mcp-remote.json").read_text(encoding="utf-8"))
    assert remote["type"] in ("sse", "streamable_http")
    assert remote["baseUrl"] == "__REMOTE_MCP_URL__"
    assert "limbs" not in json.dumps(remote, ensure_ascii=False).lower()


def test_readme_install_and_layout() -> None:
    readme = REPO_ROOT / "README.md"
    assert readme.is_file()
    text = readme.read_text(encoding="utf-8")
    assert "npx skills add zfd81/groot-agent-dev" in text
    assert "skills/groot-agent-dev/SKILL.md" in text
    assert "python3 -m pytest _tests" not in text
    assert "开发与测试（本仓库）" not in text
    for needle in ("安装、升级与卸载", "npx skills update", "npx skills remove", "使用流程与典型对话", "删除 Agent", "常见问题"):
        assert needle in text, needle


def test_skill_forbids_delegation_mechanics_in_agent_body() -> None:
    files = [
        SKILL_DIR / "SKILL.md",
        SKILL_DIR / "references" / "agent-contract.md",
        SKILL_DIR / "references" / "workflow.md",
        TEMPLATES_DIR / "workspace-rules.md",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "正文禁止写委派内容" in text, path
    contract = (SKILL_DIR / "references" / "agent-contract.md").read_text(encoding="utf-8")
    for needle in ("不要写 `call_agent`", "`agent_name`/`task`", "可委派名单", "路由说明", "「委派要求」"):
        assert needle in contract, needle
    contract = (SKILL_DIR / "references" / "agent-contract.md").read_text(encoding="utf-8")
    for needle in ("省略 `agents`", "显式写 `agents: []`"):
        assert needle in contract, needle
    template = (TEMPLATES_DIR / "agent.md").read_text(encoding="utf-8")
    assert "\nagents: []\n" in template
    assert "不需要委派" in template
    body = template.split("---\n", 2)[2]
    for needle in ("call_agent", "agent_name", "task", "委派要求"):
        assert needle not in body, needle


def test_superpowers_mandatory_and_no_arbitrary_changes_stated() -> None:
    files = [
        REPO_ROOT / "CLAUDE.md",
        REPO_ROOT / "README.md",
        SKILL_DIR / "SKILL.md",
        SKILL_DIR / "references" / "workflow.md",
        TEMPLATES_DIR / "workspace-rules.md",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "Superpowers" in text, path
        assert "凡能用 Superpowers 的必须" in text, path
        assert "不得随意添加或修改" in text, path


def test_skill_has_no_project_specific_traces_or_secrets() -> None:
    forbidden = [
        "/Users/",
        "/Volumes/",
        "eyJ",
        "sk-",
        "researcher",
        "weather",
        "office-worker",
    ]
    files = [p for p in SKILL_DIR.rglob("*") if p.is_file()]
    assert files
    for path in files:
        text = path.read_text(encoding="utf-8")
        needles = forbidden
        if path.name == "check.sh":
            needles = ["researcher", "weather", "office-worker"]
        for needle in needles:
            assert needle not in text, f"{needle} found in {path}"
            assert needle not in path.name, f"{needle} found in {path.name}"
