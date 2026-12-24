"""init.sh：工作区初始化、幂等与已有文件保护。"""

from __future__ import annotations

import os
from pathlib import Path

from conftest import run_script

GITIGNORE_ENTRIES = [
    "gagents.yaml",
    "__pycache__/",
    "*.py[cod]",
    ".pytest_cache/",
    ".env",
    ".DS_Store",
    ".superpowers/",
]


def _init(ws: Path, fake_groot: dict[str, Path], *extra: str):
    return run_script(
        "init.sh",
        "--groot-home",
        str(fake_groot["groot_home"]),
        "--url",
        "http://localhost:9999",
        "--api-key",
        "test-key",
        *extra,
        cwd=ws,
    )


def test_init_creates_workspace_files(ws: Path, fake_groot: dict[str, Path]) -> None:
    result = _init(ws, fake_groot)
    assert result.returncode == 0, result.stderr
    config = (ws / "gagents.yaml").read_text(encoding="utf-8")
    assert f"GROOT_HOME: {fake_groot['groot_home']}" in config
    assert "GROOT_URL: http://localhost:9999" in config
    assert 'GROOT_API_KEY: "test-key"' in config
    active = "\n".join(
        line for line in config.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    )
    for key in ("LIMBS_BIN", "API_DIR", "CMD_ALLOWED_DIRS"):
        assert f"# {key}:" in config, key
        assert key not in active, key
    assert not (ws / "gagents.yaml.example").exists()
    ga = ws / "ga"
    assert ga.is_file()
    assert os.access(ga, os.X_OK)
    assert str(Path(__file__).resolve().parent.parent / "skills" / "groot-agent-dev") in ga.read_text(encoding="utf-8")
    for name in ("AGENTS.md", "CLAUDE.md"):
        rules = (ws / name).read_text(encoding="utf-8")
        assert "<!-- groot-agent-dev:start -->" in rules, name
        assert "<!-- groot-agent-dev:end -->" in rules, name
    gitignore = (ws / ".gitignore").read_text(encoding="utf-8").splitlines()
    for entry in GITIGNORE_ENTRIES:
        assert entry in gitignore, entry
    assert not (ws / "apis").exists()
    assert not (ws / "demo").exists()


def test_init_existing_config_preserved_until_force(ws: Path, fake_groot: dict[str, Path]) -> None:
    assert _init(ws, fake_groot).returncode == 0
    before = (ws / "gagents.yaml").read_text(encoding="utf-8")
    result = _init(ws, fake_groot, "--url", "http://localhost:1234")
    assert result.returncode == 0, result.stderr
    assert "gagents.yaml" in result.stdout
    assert (ws / "gagents.yaml").read_text(encoding="utf-8") == before
    forced = _init(ws, fake_groot, "--url", "http://localhost:1234", "--force")
    assert forced.returncode == 0, forced.stderr
    assert "GROOT_URL: http://localhost:1234" in (ws / "gagents.yaml").read_text(encoding="utf-8")


def test_init_attaches_existing_workspace_and_adds_ga(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / "gagents.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\nGROOT_URL: http://localhost:7777\n",
        encoding="utf-8",
    )
    (ws / "CLAUDE.md").write_text("# 项目规则\n\n已有内容\n", encoding="utf-8")
    result = _init(ws, fake_groot)
    assert result.returncode == 0, result.stderr
    assert "GROOT_URL: http://localhost:7777" in (ws / "gagents.yaml").read_text(encoding="utf-8")
    assert (ws / "ga").is_file() and os.access(ws / "ga", os.X_OK)
    claude = (ws / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith("# 项目规则\n\n已有内容\n")
    assert claude.count("<!-- groot-agent-dev:start -->") == 1
    assert (ws / "AGENTS.md").is_file()


def test_init_preserves_existing_rules_and_gitignore(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / "CLAUDE.md").write_text("# 我的项目规则\n\n原有内容\n", encoding="utf-8")
    (ws / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
    assert _init(ws, fake_groot).returncode == 0
    claude = (ws / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith("# 我的项目规则\n\n原有内容\n")
    assert claude.count("<!-- groot-agent-dev:start -->") == 1
    assert "node_modules/" in (ws / ".gitignore").read_text(encoding="utf-8")
    # 已有配置时强制重跑：不重复追加规则与 gitignore 条目
    assert _init(ws, fake_groot, "--force").returncode == 0
    claude = (ws / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.count("<!-- groot-agent-dev:start -->") == 1
    assert (ws / ".gitignore").read_text(encoding="utf-8").count("gagents.yaml\n") == 1


def test_init_rejects_unknown_option(ws: Path) -> None:
    result = run_script("init.sh", "--no-such-option", cwd=ws)
    assert result.returncode == 2
    assert "未知参数" in result.stderr


def test_init_preserves_gitignore_without_trailing_newline(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / ".gitignore").write_text("# keep me", encoding="utf-8")
    assert _init(ws, fake_groot).returncode == 0
    lines = (ws / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# keep me"
    for entry in GITIGNORE_ENTRIES:
        assert entry in lines, entry


def test_init_without_limbs_flags_lists_optional_keys_as_comments(ws: Path, fake_groot: dict[str, Path]) -> None:
    result = run_script(
        "init.sh",
        "--groot-home", str(fake_groot["groot_home"]),
        "--url", "http://localhost:8080",
        "--api-key", "",
        cwd=ws,
    )
    assert result.returncode == 0, result.stderr
    config = (ws / "gagents.yaml").read_text(encoding="utf-8")
    active = "\n".join(
        line for line in config.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    )
    assert "GROOT_HOME:" in active
    assert "GROOT_URL: http://localhost:8080" in active
    for key in ("LIMBS_BIN", "API_DIR", "CMD_ALLOWED_DIRS"):
        assert f"# {key}:" in config, key
        assert key not in active, key


def test_init_rejects_removed_limbs_flags(ws: Path) -> None:
    result = run_script("init.sh", "--limbs-bin", "/opt/limbs", cwd=ws)
    assert result.returncode == 2
    assert "未知参数" in result.stderr
