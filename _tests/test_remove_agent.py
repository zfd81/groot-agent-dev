"""remove-agent.sh：默认只打印，--yes 才删除。"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_script


def _setup(ws: Path, fake_groot: dict[str, Path], name: str = "demo-agent") -> Path:
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:9900\n",
        encoding="utf-8",
    )
    agent = ws / name
    (agent / "mcp").mkdir(parents=True)
    (agent / "agent.md").write_text("---\ndescription: demo\n---\n", encoding="utf-8")
    runtime = fake_groot["agents"] / name
    runtime.mkdir(parents=True)
    (runtime / "agent.md").write_text("deployed", encoding="utf-8")
    return agent


def _remove(ws: Path, *args: str):
    return run_script("remove-agent.sh", *args, cwd=ws)


def test_remove_default_only_prints(ws: Path, fake_groot):
    agent = _setup(ws, fake_groot)
    result = _remove(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    runtime = fake_groot["agents"] / "demo-agent"
    assert str(agent) in result.stdout
    assert str(runtime) in result.stdout
    assert "--yes" in result.stdout
    assert agent.is_dir()
    assert runtime.is_dir()


def test_remove_yes_deletes_workspace_and_runtime(ws: Path, fake_groot):
    agent = _setup(ws, fake_groot)
    (ws / "apis").mkdir()
    api = ws / "apis" / "demo_api.json"
    api.write_text("{}\n", encoding="utf-8")
    result = _remove(ws, "demo-agent", "--yes")
    assert result.returncode == 0, result.stderr
    assert not agent.exists()
    assert not (fake_groot["agents"] / "demo-agent").exists()
    assert api.is_file()
    assert "重启 Groot" in result.stdout


def test_remove_missing_runtime_ok(ws: Path, fake_groot):
    agent = _setup(ws, fake_groot)
    runtime = fake_groot["agents"] / "demo-agent"
    for f in runtime.iterdir():
        f.unlink()
    runtime.rmdir()
    result = _remove(ws, "demo-agent", "--yes")
    assert result.returncode == 0, result.stderr
    assert not agent.exists()


def test_remove_rejects_non_agent_dir(ws: Path, fake_groot):
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:9900\n",
        encoding="utf-8",
    )
    other = ws / "notes"
    other.mkdir()
    (other / "keep.txt").write_text("keep", encoding="utf-8")
    result = _remove(ws, "notes", "--yes")
    assert result.returncode != 0
    assert (other / "keep.txt").is_file()


@pytest.mark.parametrize("name", ["groot", "bad.name", "1abc"])
def test_remove_rejects_invalid_or_groot_name(ws: Path, fake_groot, name):
    _setup(ws, fake_groot)
    result = _remove(ws, name, "--yes")
    assert result.returncode != 0
    assert (fake_groot["agents"] / "demo-agent").is_dir()


def test_remove_unknown_option_errors(ws: Path, fake_groot):
    _setup(ws, fake_groot)
    result = _remove(ws, "demo-agent", "--bogus")
    assert result.returncode == 2
