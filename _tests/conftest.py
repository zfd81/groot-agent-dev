"""技能仓库测试夹具：定位技能目录并运行脚本。"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "groot-agent-dev"
SCRIPTS_DIR = SKILL_DIR / "scripts"
TEMPLATES_DIR = SKILL_DIR / "templates"


def run_script(
    script: str,
    *args: str,
    cwd: Path,
    env: dict[str, str] | None = None,
    base_dir: Path | None = None,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    scripts = (base_dir / "scripts") if base_dir else SCRIPTS_DIR
    full_env = os.environ.copy()
    full_env.pop("GAGENTS_WORKSPACE", None)
    full_env.pop("GROOT_AGENT_DEV_SKILL", None)
    full_env.pop("GROOT_URL", None)
    full_env.pop("GROOT_API_KEY", None)
    full_env.pop("GROOT_SESSION", None)
    if env:
        full_env.update(env)
    return subprocess.run(
        ["bash", str(scripts / script), *args],
        cwd=str(cwd),
        env=full_env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


@pytest.fixture
def skill_dir() -> Path:
    return SKILL_DIR


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def fake_groot(tmp_path: Path) -> dict[str, Path]:
    groot_home = tmp_path / "groot_home"
    agents = groot_home / "agents"
    agents.mkdir(parents=True)
    api_dir = groot_home / "api"
    return {"groot_home": groot_home, "agents": agents, "api_dir": api_dir}


@pytest.fixture
def ws(tmp_path: Path) -> Path:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    return workspace
