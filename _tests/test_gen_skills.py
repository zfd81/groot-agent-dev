"""gen-skills.sh：渲染占位符、API 名过滤与调用 limbs gen-skills。"""

from __future__ import annotations

from pathlib import Path

from conftest import run_script


def _setup_ws(ws: Path, fake_groot: dict[str, Path], limbs_bin: str, extra: str = "") -> None:
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        f"API_DIR: {fake_groot['api_dir']}\n"
        f"LIMBS_BIN: {limbs_bin}\n"
        f"{extra}",
        encoding="utf-8",
    )


def _make_agent(ws: Path, name: str = "demo-agent") -> None:
    d = ws / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "agent.md").write_text("---\ndescription: demo\n---\n\n示例\n", encoding="utf-8")


def _make_apis(ws: Path) -> None:
    (ws / "apis").mkdir(exist_ok=True)
    (ws / "apis" / "a.json").write_text(
        '{"name": "api_a", "description": "demo api a", "url": "__GROOT_URL__/plugins/demo", "method": "GET"}\n',
        encoding="utf-8",
    )
    (ws / "apis" / "b.json").write_text(
        '{"name": "api_b", "description": "demo api b", "url": "https://example.com/b", "method": "GET"}\n',
        encoding="utf-8",
    )


def _gen(ws: Path, fake_limbs: dict[str, Path], *args: str):
    return run_script(
        "gen-skills.sh",
        *args,
        cwd=ws,
        env={
            "FAKE_LIMBS_LOG": str(fake_limbs["log"]),
            "FAKE_LIMBS_CAPTURE": str(fake_limbs["capture"]),
        },
    )


def test_gen_skills_filter_only_named(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    _make_agent(ws)
    _make_apis(ws)
    result = _gen(ws, fake_limbs, "demo-agent", "api_a")
    assert result.returncode == 0, result.stderr
    skills = ws / "demo-agent" / "skills"
    assert (skills / "api-a" / "SKILL.md").is_file()
    assert not (skills / "api-b").exists()
    log = fake_limbs["log"].read_text(encoding="utf-8")
    assert "--server-name api-proxy" in log
    assert (fake_limbs["capture"] / "a.json").is_file()
    assert not (fake_limbs["capture"] / "b.json").exists()


def test_gen_skills_all_when_no_filter(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    _make_agent(ws)
    _make_apis(ws)
    result = _gen(ws, fake_limbs, "demo-agent")
    assert result.returncode == 0, result.stderr
    skills = ws / "demo-agent" / "skills"
    assert (skills / "api-a" / "SKILL.md").is_file()
    assert (skills / "api-b" / "SKILL.md").is_file()


def test_gen_skills_unknown_api_fails(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    _make_agent(ws)
    _make_apis(ws)
    result = _gen(ws, fake_limbs, "demo-agent", "no_such_api")
    assert result.returncode != 0
    assert "no_such_api" in result.stderr
    assert not (ws / "demo-agent" / "skills" / "api-a").exists()
    assert not fake_limbs["log"].exists()


def test_gen_skills_partial_unknown_fails(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    _make_agent(ws)
    _make_apis(ws)
    result = _gen(ws, fake_limbs, "demo-agent", "api_a", "no_such_api")
    assert result.returncode != 0
    assert not (ws / "demo-agent" / "skills" / "api-a").exists()
    assert not fake_limbs["log"].exists()


def test_gen_skills_renders_placeholders_before_limbs(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    _make_agent(ws)
    _make_apis(ws)
    result = _gen(ws, fake_limbs, "demo-agent", "api_a")
    assert result.returncode == 0, result.stderr
    captured = (fake_limbs["capture"] / "a.json").read_text(encoding="utf-8")
    assert "http://localhost:8080/plugins/demo" in captured
    assert "__GROOT_URL__" in (ws / "apis" / "a.json").read_text(encoding="utf-8")


def test_gen_skills_missing_limbs_errors(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, "")
    _make_agent(ws)
    _make_apis(ws)
    result = _gen(ws, fake_limbs, "demo-agent")
    assert result.returncode != 0
    assert "LIMBS_BIN" in result.stderr
    assert not (ws / "demo-agent" / "skills").exists()


def test_gen_skills_missing_var_errors(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    _make_agent(ws)
    (ws / "apis").mkdir()
    (ws / "apis" / "a.json").write_text(
        '{"name": "api_a", "description": "demo", "url": "__MISSING_VAR__/x"}\n',
        encoding="utf-8",
    )
    result = _gen(ws, fake_limbs, "demo-agent")
    assert result.returncode != 0
    assert "未定义的配置变量: MISSING_VAR" in result.stderr
    assert not fake_limbs["log"].exists()


def test_gen_skills_requires_agent(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    result = _gen(ws, fake_limbs)
    assert result.returncode != 0


def test_gen_skills_filter_skips_unrelated_missing_var_and_bad_json(ws, fake_groot, fake_limbs):
    _setup_ws(ws, fake_groot, str(fake_limbs["bin"]))
    _make_agent(ws)
    _make_apis(ws)
    (ws / "apis" / "b.json").write_text(
        '{"name": "api_b", "description": "demo", "url": "__SOME_OTHER_VAR__/b"}\n',
        encoding="utf-8",
    )
    (ws / "apis" / "c.json").write_text("{ not json\n", encoding="utf-8")
    result = _gen(ws, fake_limbs, "demo-agent", "api_a")
    assert result.returncode == 0, result.stderr
    assert (ws / "demo-agent" / "skills" / "api-a" / "SKILL.md").is_file()
    assert (fake_limbs["capture"] / "a.json").is_file()
    assert not (fake_limbs["capture"] / "b.json").exists()
