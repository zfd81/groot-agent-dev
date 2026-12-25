"""deploy.sh：预检、占位符渲染、增量同步与删除保护。"""

from __future__ import annotations

import os
from pathlib import Path

from conftest import run_script


def _setup_ws(ws: Path, fake_groot: dict[str, Path], extra: str = "") -> None:
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "LIMBS_BIN: /opt/limbs\n"
        f"API_DIR: {fake_groot['api_dir']}\n"
        f"CMD_ALLOWED_DIRS: {ws.resolve()}\n"
        f"{extra}",
        encoding="utf-8",
    )


def _make_agent(ws: Path, name: str = "demo-agent", extra_agent_md: str = "") -> Path:
    d = ws / name
    (d / "mcp").mkdir(parents=True)
    (d / "skills" / "demo-skill").mkdir(parents=True)
    (d / "agent.md").write_text(
        "---\ndescription: demo agent\nagents: []\n---\n\n"
        "链接模板: __GROOT_URL__\n" + extra_agent_md,
        encoding="utf-8",
    )
    (d / "README.md").write_text("# 使用手册\n仓库侧文档，不部署\n", encoding="utf-8")
    (d / "mcp" / "api-proxy.json").write_text(
        '{\n  "name": "api-proxy",\n  "command": "__LIMBS_BIN__",\n'
        '  "args": ["api-proxy", "--api-dir", "__API_DIR__"],\n'
        '  "env": {"GROOT_API_KEY": "__GROOT_API_KEY__", "SERVICE_KEY": "${SERVICE_KEY}", '
        '"KEEP_DOLLAR": "$${SERVICE_KEY}"}\n}\n',
        encoding="utf-8",
    )
    (d / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: demo\n---\n\n目录: __API_DIR__\n",
        encoding="utf-8",
    )
    (d / "skills" / "demo-skill" / "README.md").write_text("skill 说明\n", encoding="utf-8")
    return d


def _make_api(ws: Path, name: str = "demo_api") -> None:
    (ws / "apis").mkdir(exist_ok=True)
    (ws / "apis" / f"{name}.json").write_text(
        '{\n  "name": "demo_api",\n  "description": "demo",\n'
        '  "url": "__GROOT_URL__/plugins/demo",\n  "method": "POST",\n'
        '  "auth": {"type": "bearer", "token": "$${GROOT_API_KEY}"}\n}\n',
        encoding="utf-8",
    )


def _deploy(ws: Path, *args: str):
    return run_script("deploy.sh", *args, cwd=ws)


def test_deploy_renders_mcp_agent_and_skills(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    target = fake_groot["agents"] / "demo-agent"
    agent_md = (target / "agent.md").read_text(encoding="utf-8")
    assert "链接模板: http://localhost:8080" in agent_md
    assert "__GROOT_URL__" in (ws / "demo-agent" / "agent.md").read_text(encoding="utf-8")
    mcp = (target / "mcp" / "api-proxy.json").read_text(encoding="utf-8")
    assert '"command": "/opt/limbs"' in mcp
    assert str(fake_groot["api_dir"]) in mcp
    assert '"GROOT_API_KEY": "test-key"' in mcp
    assert "${SERVICE_KEY}" in mcp
    assert "$${SERVICE_KEY}" in mcp
    skill = (target / "skills" / "demo-skill" / "SKILL.md").read_text(encoding="utf-8")
    assert str(fake_groot["api_dir"]) in skill
    assert "__API_DIR__" in (ws / "demo-agent" / "skills" / "demo-skill" / "SKILL.md").read_text(encoding="utf-8")
    assert "已部署 Agent: demo-agent" in result.stdout
    assert "重启 Groot" in result.stdout


def test_deploy_excludes_root_readme_but_keeps_skill_readme(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    assert _deploy(ws, "demo-agent").returncode == 0
    target = fake_groot["agents"] / "demo-agent"
    assert not (target / "README.md").exists()
    assert (target / "skills" / "demo-skill" / "README.md").is_file()


def test_deploy_only_selected_agent(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws, "agent-a")
    _make_agent(ws, "agent-b")
    result = _deploy(ws, "agent-b")
    assert result.returncode == 0, result.stderr
    assert (fake_groot["agents"] / "agent-b" / "agent.md").is_file()
    assert not (fake_groot["agents"] / "agent-a").exists()


def test_deploy_all_when_no_targets(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws, "agent-a")
    _make_agent(ws, "agent-b")
    result = _deploy(ws)
    assert result.returncode == 0, result.stderr
    assert (fake_groot["agents"] / "agent-a" / "agent.md").is_file()
    assert (fake_groot["agents"] / "agent-b" / "agent.md").is_file()


def test_deploy_apis_requires_flag_and_renders(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    _make_api(ws)
    assert _deploy(ws, "demo-agent").returncode == 0
    assert not (fake_groot["api_dir"] / "demo_api.json").exists()
    result = _deploy(ws, "demo-agent", "apis")
    assert result.returncode == 0, result.stderr
    target_api = fake_groot["api_dir"] / "demo_api.json"
    assert target_api.is_file()
    text = target_api.read_text(encoding="utf-8")
    assert "http://localhost:8080/plugins/demo" in text
    assert "$${GROOT_API_KEY}" in text
    assert "__GROOT_URL__" in (ws / "apis" / "demo_api.json").read_text(encoding="utf-8")
    assert "已同步 apis" in result.stdout


def test_deploy_missing_var_aborts_without_writes(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws, extra_agent_md="缺失: __MISSING_VAR__\n")
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "未定义的配置变量: MISSING_VAR" in result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()


def test_deploy_empty_var_aborts(ws, fake_groot):
    _setup_ws(ws, fake_groot, 'EMPTY_VAR: ""\n')
    _make_agent(ws, extra_agent_md="空值: __EMPTY_VAR__\n")
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "配置变量为空: EMPTY_VAR" in result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()


def test_deploy_preserves_ampersand(ws, fake_groot):
    _setup_ws(ws, fake_groot, 'DOC_URL: "https://example.com/x?a=1&b=2"\n')
    _make_agent(ws, extra_agent_md="下载: __DOC_URL__\n")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    text = (fake_groot["agents"] / "demo-agent" / "agent.md").read_text(encoding="utf-8")
    assert "https://example.com/x?a=1&b=2" in text


def test_deploy_dry_run_writes_nothing(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    _make_api(ws)
    result = _deploy(ws, "--dry-run", "demo-agent", "apis")
    assert result.returncode == 0, result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()
    assert not (fake_groot["api_dir"] / "demo_api.json").exists()
    assert "[dry-run]" in result.stdout


def test_deploy_rejects_cmd_allowed_dirs_outside_workspace(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        f"API_DIR: {fake_groot['api_dir']}\n"
        "CMD_ALLOWED_DIRS: /etc\n",
        encoding="utf-8",
    )
    _make_agent(ws)
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "CMD_ALLOWED_DIRS" in result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()


def test_deploy_unknown_target_errors(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    result = _deploy(ws, "no-such-agent")
    assert result.returncode != 0
    assert "no-such-agent" in result.stderr


def test_deploy_missing_groot_home_errors(ws, fake_groot):
    (ws / ".groot-agent.yaml").write_text(
        "GROOT_HOME: /nonexistent/groot-home\n"
        "GROOT_URL: http://localhost:8080\n",
        encoding="utf-8",
    )
    _make_agent(ws)
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "GROOT_HOME" in result.stderr


def test_deploy_rejects_unsafe_target_names(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    outside = ws.parent / "evil"
    outside.mkdir()
    (outside / "agent.md").write_text("---\ndescription: evil\n---\n", encoding="utf-8")
    for bad in ("../evil", "foo/bar", "groot", "../"):
        result = _deploy(ws, bad)
        assert result.returncode != 0, bad
    assert not (fake_groot["groot_home"] / "evil").exists()
    assert not (fake_groot["agents"] / "foo").exists()


def test_deploy_rejects_cmd_allowed_dirs_dotdot_and_symlink(ws, fake_groot):
    import os

    _make_agent(ws)
    outside = ws.parent / "outside"
    outside.mkdir()
    base = (
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        f"API_DIR: {fake_groot['api_dir']}\n"
    )
    (ws / ".groot-agent.yaml").write_text(base + f"CMD_ALLOWED_DIRS: {ws}/../outside\n", encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "CMD_ALLOWED_DIRS" in result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()

    link = ws / "link"
    os.symlink(outside, link)
    (ws / ".groot-agent.yaml").write_text(base + f"CMD_ALLOWED_DIRS: {link}\n", encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "CMD_ALLOWED_DIRS" in result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()


def test_deploy_ignores_stale_target_files(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    stale_dir = fake_groot["agents"] / "demo-agent" / "mcp"
    stale_dir.mkdir(parents=True)
    stale = stale_dir / "stale.json"
    stale.write_text('{"name":"stale","command":"__OLD_VAR__"}\n', encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    assert "http://localhost:8080" in (fake_groot["agents"] / "demo-agent" / "agent.md").read_text(encoding="utf-8")
    assert "__OLD_VAR__" in stale.read_text(encoding="utf-8")


def test_deploy_apis_does_not_touch_other_api_dir_files(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    _make_api(ws)
    other_dir = fake_groot["api_dir"]
    other_dir.mkdir(parents=True)
    other = other_dir / "other_api.json"
    other_text = '{"name":"other","description":"d","url":"__GROOT_URL__/x","method":"GET"}\n'
    other.write_text(other_text, encoding="utf-8")
    result = _deploy(ws, "demo-agent", "apis")
    assert result.returncode == 0, result.stderr
    assert (other_dir / "demo_api.json").is_file()
    assert "http://localhost:8080/plugins/demo" in (other_dir / "demo_api.json").read_text(encoding="utf-8")
    assert other.read_text(encoding="utf-8") == other_text


def test_deploy_preserves_file_mode(ws, fake_groot):
    import stat

    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    os.chmod(ws / "demo-agent" / "agent.md", 0o640)
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    mode = stat.S_IMODE((fake_groot["agents"] / "demo-agent" / "agent.md").stat().st_mode)
    assert mode == 0o640


def test_deploy_warns_stale_target_files(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    dst = fake_groot["agents"] / "demo-agent"
    (dst / "mcp").mkdir(parents=True)
    (dst / "mcp" / "stale.json").write_text('{"name":"stale"}\n', encoding="utf-8")
    (dst / "skills" / "old-skill").mkdir(parents=True)
    (dst / "README.md").write_text("old\n", encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    assert "旧文件" in result.stdout
    assert "stale.json" in result.stdout
    assert "old-skill" in result.stdout
    assert "README.md" in result.stdout


def test_deploy_accepts_relative_cmd_allowed_dirs(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    (ws / "docs").mkdir()
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "LIMBS_BIN: /opt/limbs\n"
        f"API_DIR: {fake_groot['api_dir']}\n"
        "CMD_ALLOWED_DIRS: docs\n",
        encoding="utf-8",
    )
    _make_agent(ws)
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr


def test_deploy_apis_defaults_api_dir_when_unset(ws, fake_groot):
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "LIMBS_BIN: /opt/limbs\n",
        encoding="utf-8",
    )
    _make_agent(ws)
    for f in (
        ws / "demo-agent" / "mcp" / "api-proxy.json",
        ws / "demo-agent" / "skills" / "demo-skill" / "SKILL.md",
    ):
        f.write_text(f.read_text(encoding="utf-8").replace("__API_DIR__", "/opt/api"), encoding="utf-8")
    _make_api(ws)
    result = _deploy(ws, "demo-agent", "apis")
    assert result.returncode == 0, result.stderr
    default_api = fake_groot["groot_home"] / "api" / "demo_api.json"
    assert default_api.is_file()
    assert "http://localhost:8080/plugins/demo" in default_api.read_text(encoding="utf-8")
