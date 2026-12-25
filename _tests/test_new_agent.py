"""new-agent.sh：Agent 骨架生成与命名校验。"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_script

README_SECTIONS = [
    "## 1. 这是什么 / 什么时候用",
    "## 2. 前置依赖",
    "## 3. 包含的资产",
    "## 4. 配置",
    "## 5. 部署步骤",
    "## 6. 验证",
    "## 7. 生效方式与常见故障",
]


def _setup_ws(ws: Path) -> None:
    (ws / ".groot-agent.yaml").write_text(
        "GROOT_HOME: ~/.groot\nGROOT_URL: http://localhost:8080\n",
        encoding="utf-8",
    )


def test_new_creates_skeleton(ws: Path) -> None:
    _setup_ws(ws)
    result = run_script("new-agent.sh", "demo-agent", cwd=ws)
    assert result.returncode == 0, result.stderr
    agent = ws / "demo-agent"
    assert (agent / "agent.md").is_file()
    assert (agent / "README.md").is_file()
    assert (agent / "mcp").is_dir()
    assert (agent / "skills").is_dir()
    agent_md = (agent / "agent.md").read_text(encoding="utf-8")
    assert agent_md.startswith("---\n")
    assert "description:" in agent_md
    assert "demo-agent" in agent_md
    assert "@AGENT_NAME@" not in agent_md
    readme = (agent / "README.md").read_text(encoding="utf-8")
    assert "demo-agent" in readme
    assert "@AGENT_NAME@" not in readme
    for section in README_SECTIONS:
        assert section in readme, section


@pytest.mark.parametrize("name", ["1abc", "groot", "has.dot", "a" * 32, "中文名", "a b"])
def test_new_rejects_invalid_names(ws: Path, name: str) -> None:
    _setup_ws(ws)
    result = run_script("new-agent.sh", name, cwd=ws)
    assert result.returncode != 0
    assert not (ws / name).exists()


def test_new_rejects_existing_dir(ws: Path) -> None:
    _setup_ws(ws)
    (ws / "demo-agent").mkdir()
    (ws / "demo-agent" / "keep.txt").write_text("keep", encoding="utf-8")
    result = run_script("new-agent.sh", "demo-agent", cwd=ws)
    assert result.returncode != 0
    assert (ws / "demo-agent" / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_new_accepts_max_length_and_uppercase(ws: Path) -> None:
    _setup_ws(ws)
    name = "A" + "a" * 30
    result = run_script("new-agent.sh", name, cwd=ws)
    assert result.returncode == 0, result.stderr
    assert (ws / name / "agent.md").is_file()


def test_new_rejects_reserved_apis_name(ws: Path) -> None:
    _setup_ws(ws)
    result = run_script("new-agent.sh", "apis", cwd=ws)
    assert result.returncode != 0
    assert not (ws / "apis" / "agent.md").exists()
