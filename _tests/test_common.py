"""_common.sh 与 env.sh：工作区发现与扁平 YAML 配置解析。"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def _bash(skill_dir: Path, cwd: Path, code: str, env: dict[str, str] | None = None):
    script = f'. "{skill_dir}/scripts/_common.sh"\n{code}\n'
    full_env = os.environ.copy()
    full_env.pop("GAGENTS_WORKSPACE", None)
    full_env.pop("GROOT_URL", None)
    full_env.pop("GROOT_API_KEY", None)
    if env:
        full_env.update(env)
    return subprocess.run(
        ["bash", "-c", script],
        cwd=str(cwd),
        env=full_env,
        capture_output=True,
        text=True,
    )


def _write_config(ws: Path, text: str) -> None:
    (ws / "gagents.yaml").write_text(text, encoding="utf-8")


def _basic_config(groot_home: str = "~/.groot") -> str:
    return (
        f"GROOT_HOME: {groot_home}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "secret"\n'
    )


def test_finds_workspace_upward(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "a" / "b" / "c"
    ws.mkdir(parents=True)
    _write_config(ws, _basic_config())
    deep = ws / "d" / "e"
    deep.mkdir(parents=True)
    result = _bash(skill_dir, deep, 'printf "%s" "$workspace_root"')
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout).resolve() == ws.resolve()


def test_gagents_workspace_env_overrides(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, _basic_config())
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    result = _bash(
        skill_dir, elsewhere, 'printf "%s" "$workspace_root"',
        {"GAGENTS_WORKSPACE": str(ws)},
    )
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout).resolve() == ws.resolve()


def test_missing_config_errors(skill_dir: Path, tmp_path: Path) -> None:
    result = _bash(skill_dir, tmp_path, "true")
    assert result.returncode != 0
    assert "gagents.yaml" in result.stderr


def test_config_expands_home_quotes_and_strips_inline_comment(
    skill_dir: Path, tmp_path: Path
) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        'GROOT_HOME: "~/groot"\n'
        "GROOT_URL: http://localhost:8080\n"
        "GROOT_API_KEY: abc # 注释\n",
    )
    result = _bash(skill_dir, ws, 'printf "%s|%s" "$GROOT_HOME" "$GROOT_API_KEY"')
    assert result.returncode == 0, result.stderr
    home = os.environ["HOME"]
    assert result.stdout == f"{home}/groot|abc"


def test_missing_required_keys_errors(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, 'GROOT_HOME: "~/.groot"\n')
    result = _bash(skill_dir, ws, "true")
    assert result.returncode != 0
    assert "GROOT_URL" in result.stderr


def test_api_dir_defaults_to_groot_home_api(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, _basic_config())
    result = _bash(skill_dir, ws, 'printf "%s" "$API_DIR"')
    assert result.returncode == 0, result.stderr
    home = os.environ["HOME"]
    assert result.stdout == f"{home}/.groot/api"


def test_env_sh_outputs_exports_and_hides_key_on_tty(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        "GROOT_HOME: ~/.groot\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "secret-key"\n'
        "LIMBS_BIN: /opt/limbs\n",
    )
    result = subprocess.run(
        ["bash", str(skill_dir / "scripts" / "env.sh")],
        cwd=str(ws),
        capture_output=True,
        text=True,
        env={**os.environ, "GAGENTS_WORKSPACE": str(ws)},
    )
    assert result.returncode == 0, result.stderr
    assert "export GROOT_HOME=" in result.stdout
    assert "export GROOT_URL=" in result.stdout
    assert "export API_DIR=" in result.stdout
    assert "export LIMBS_BIN=" in result.stdout
    assert any(
        line.startswith("export GROOT_API_KEY=") and "secret-key" in line
        for line in result.stdout.splitlines()
    )

    if shutil.which("script"):
        tty = subprocess.run(
            ["script", "-q", "/dev/null", "bash", str(skill_dir / "scripts" / "env.sh")],
            cwd=str(ws),
            capture_output=True,
            text=True,
            env={**os.environ, "GAGENTS_WORKSPACE": str(ws)},
        )
        assert tty.returncode == 0, tty.stderr
        assert "secret-key" not in tty.stdout


def test_gagents_workspace_without_config_errors_clearly(skill_dir: Path, tmp_path: Path) -> None:
    empty = tmp_path / "empty-ws"
    empty.mkdir()
    result = _bash(skill_dir, tmp_path, "true", {"GAGENTS_WORKSPACE": str(empty)})
    assert result.returncode != 0
    assert "不是工作区" in result.stderr
    assert "No such file" not in result.stderr


def test_relative_limbs_bin_and_api_dir_resolve_to_workspace(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        "GROOT_HOME: ~/.groot\n"
        "GROOT_URL: http://localhost:8080\n"
        "LIMBS_BIN: ./bin/limbs\n"
        "API_DIR: ./api-defs\n",
    )
    result = _bash(
        skill_dir, tmp_path, 'printf "%s|%s" "$LIMBS_BIN" "$API_DIR"',
        {"GAGENTS_WORKSPACE": str(ws)},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"{ws.resolve()}/bin/limbs|{ws.resolve()}/api-defs"
