"""check.sh：静态校验 Agent 资产、使用手册与 API 定义。"""

from __future__ import annotations

import json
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


def _valid_readme() -> str:
    return "# demo-agent — 使用手册\n\n" + "\n\n".join(
        f"{s}\n内容示例，使用 `<your-groot-api-key>` 占位。" for s in README_SECTIONS
    ) + "\n"


def _valid_agent_md() -> str:
    return "---\ndescription: demo agent 用途\nagents: []\n---\n\n# 角色\n\n示例\n"


def _valid_mcp() -> dict:
    return {
        "name": "api-proxy",
        "type": "stdio",
        "description": "HTTP API 代理",
        "isActive": True,
        "command": "__LIMBS_BIN__",
        "args": ["api-proxy", "--api-dir", "__API_DIR__"],
        "env": {"GROOT_API_KEY": "__GROOT_API_KEY__"},
    }


def _valid_api() -> dict:
    return {
        "name": "demo_api",
        "description": "demo API",
        "url": "__GROOT_URL__/plugins/demo?q=${q}",
        "method": "GET",
        "auth": {"type": "bearer", "token": "$${GROOT_API_KEY}"},
        "parameters": [
            {"name": "q", "type": "string", "required": True, "description": "查询词"}
        ],
    }


def _setup_valid(ws: Path, fake_groot: dict[str, Path], name: str = "demo-agent") -> Path:
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "LIMBS_BIN: /opt/limbs\n"
        f"API_DIR: {fake_groot['api_dir']}\n",
        encoding="utf-8",
    )
    agent = ws / name
    (agent / "mcp").mkdir(parents=True)
    (agent / "skills" / "demo-skill").mkdir(parents=True)
    (agent / "agent.md").write_text(_valid_agent_md(), encoding="utf-8")
    (agent / "README.md").write_text(_valid_readme(), encoding="utf-8")
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(_valid_mcp()), encoding="utf-8")
    (agent / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: demo skill 触发场景\n---\n\n步骤\n",
        encoding="utf-8",
    )
    (ws / "apis").mkdir(exist_ok=True)
    (ws / "apis" / "demo_api.json").write_text(json.dumps(_valid_api()), encoding="utf-8")
    return agent


def _check(ws: Path, *args: str):
    return run_script("check.sh", *args, cwd=ws)


def test_check_valid_workspace_passes(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout
    assert "[PASS]" in result.stdout


def test_check_selected_agent_only(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    # 另一个坏 Agent 不影响只校验 demo-agent
    bad = ws / "other-bad"
    bad.mkdir()
    (bad / "agent.md").write_text("---\ndescription: x\n---\n", encoding="utf-8")
    result = _check(ws, "demo-agent")
    assert result.returncode == 0, result.stdout + result.stderr
    result = _check(ws, "other-bad")
    assert result.returncode != 0


def test_check_missing_readme_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "README.md").unlink()
    result = _check(ws)
    assert result.returncode != 0
    assert "README.md" in result.stdout


def test_check_missing_section_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    text = _valid_readme().replace("## 4. 配置", "## 4. 其他")
    (agent / "README.md").write_text(text, encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "缺少章节" in result.stdout


def test_check_readme_with_extra_sections_passes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    alt = """# demo-agent — 使用手册

## 1. 这是什么 / 什么时候用
说明。

## 2. 前置依赖
依赖。

## 3. 包含的资产
资产。

## 4. 配置
配置。

## 5. 安装外部工具
安装步骤。

## 6. 部署
部署步骤。

## 7. 验证
验证步骤。

## 8. 排错
排错表。

## 9. 运维
运维说明。

## 10. 安全
安全说明。
"""
    (agent / "README.md").write_text(alt, encoding="utf-8")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout


@pytest.mark.parametrize(
    "needle, marker",
    [
        ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.payload.sig", "疑似含密钥"),
        ("sk-abcdefghijklmnopqrstuvwx", "疑似含密钥"),
        ("0123456789abcdef0123456789abcdef", "疑似含密钥"),
        ("/Users/someone/secret", "机器绝对路径"),
        ("/home/someone/secret", "机器绝对路径"),
    ],
)
def test_check_readme_secret_or_machine_path_fails(ws: Path, fake_groot, needle, marker):
    agent = _setup_valid(ws, fake_groot)
    with (agent / "README.md").open("a", encoding="utf-8") as fh:
        fh.write(f"\n示例: {needle}\n")
    result = _check(ws)
    assert result.returncode != 0
    assert marker in result.stdout


def test_check_agent_asset_machine_path_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    with (agent / "agent.md").open("a", encoding="utf-8") as fh:
        fh.write("\n路径: /Volumes/ZFD/data\n")
    result = _check(ws)
    assert result.returncode != 0
    assert "机器绝对路径" in result.stdout


def test_check_invalid_agent_name_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot, "bad.name")
    result = _check(ws)
    assert result.returncode != 0
    assert "命名" in result.stdout


def test_check_missing_description_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text("---\nagents: []\n---\n\n正文\n", encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "description" in result.stdout


def test_check_agents_self_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text(
        "---\ndescription: demo\nagents: [demo-agent]\n---\n\n正文\n", encoding="utf-8"
    )
    result = _check(ws)
    assert result.returncode != 0
    assert "agents" in result.stdout


def test_check_skill_name_mismatch_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: other-name\ndescription: demo\n---\n", encoding="utf-8"
    )
    result = _check(ws)
    assert result.returncode != 0
    assert "name" in result.stdout


def test_check_skill_missing_skill_md_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "skills" / "empty-skill").mkdir()
    result = _check(ws)
    assert result.returncode != 0
    assert "SKILL.md" in result.stdout


@pytest.mark.parametrize("value", [None, False])
def test_check_mcp_isactive_must_be_true(ws: Path, fake_groot, value):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    if value is None:
        data.pop("isActive")
    else:
        data["isActive"] = False
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "isActive" in result.stdout


def test_check_mcp_duplicate_name_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "mcp" / "copy.json").write_text(json.dumps(_valid_mcp()), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "重复" in result.stdout


def test_check_mcp_command_machine_path_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    data["command"] = "/opt/limbs/bin/limbs"
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "command" in result.stdout


def test_check_mcp_command_standard_binary_passes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    data["name"] = "sh-wrapper"
    data["command"] = "/bin/sh"
    data["args"] = ["-c", "exec \"__MY_MCP_BIN__\" --serve"]
    data["env"] = {}
    (agent / "mcp" / "api-proxy.json").unlink()
    (agent / "mcp" / "sh-wrapper.json").write_text(json.dumps(data), encoding="utf-8")
    with (ws / ".groot-agent.yaml").open("a", encoding="utf-8") as fh:
        fh.write("MY_MCP_BIN: /usr/local/bin/my-mcp\n")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr


def test_check_remote_mcp_requires_base_url(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    remote = {
        "name": "remote-tools",
        "type": "streamable_http",
        "description": "远程 MCP",
        "isActive": True,
        "baseUrl": "__REMOTE_MCP_URL__",
        "headers": {"Authorization": "Bearer ${REMOTE_MCP_TOKEN}"},
    }
    (agent / "mcp" / "remote.json").write_text(json.dumps(remote), encoding="utf-8")
    with (ws / ".groot-agent.yaml").open("a", encoding="utf-8") as fh:
        fh.write("REMOTE_MCP_URL: https://example.com/mcp\n")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    remote.pop("baseUrl")
    (agent / "mcp" / "remote.json").write_text(json.dumps(remote), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "baseUrl" in result.stdout


def test_check_mcp_undefined_placeholder_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    data["args"] = ["api-proxy", "--api-dir", "__NO_SUCH_VAR__"]
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "NO_SUCH_VAR" in result.stdout


def test_check_api_param_undeclared_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    data = _valid_api()
    data["url"] = "__GROOT_URL__/plugins/demo?q=${q}&page=${page}"
    (ws / "apis" / "demo_api.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "page" in result.stdout


def test_check_api_required_and_default_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    data = _valid_api()
    data["parameters"] = [
        {"name": "q", "type": "string", "required": True, "default": "x"}
    ]
    (ws / "apis" / "demo_api.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "required" in result.stdout and "default" in result.stdout


def test_check_api_description_too_long_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    data = _valid_api()
    data["description"] = "x" * 1025
    (ws / "apis" / "demo_api.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "1024" in result.stdout


def test_check_api_bad_json_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    (ws / "apis" / "broken.json").write_text("{", encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "JSON" in result.stdout


def test_check_api_auth_single_dollar_param_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    data = _valid_api()
    data["auth"] = {"type": "api_key", "key": "key", "value": "${q}", "position": "query"}
    (ws / "apis" / "demo_api.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "auth" in result.stdout


def test_check_unknown_agent_arg_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    result = _check(ws, "no-such-agent")
    assert result.returncode != 0
    assert "no-such-agent" in result.stderr


def test_check_unfilled_scaffold_fails(ws: Path, fake_groot):
    from conftest import run_script as _run

    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        "LIMBS_BIN: /opt/limbs\n",
        encoding="utf-8",
    )
    created = _run("new-agent.sh", "demo-agent", cwd=ws)
    assert created.returncode == 0, created.stderr
    result = _check(ws, "demo-agent")
    assert result.returncode != 0
    assert "TODO" in result.stdout or "占位" in result.stdout
    agent = ws / "demo-agent"
    agent_md = (agent / "agent.md").read_text(encoding="utf-8")
    agent_md = agent_md.replace(
        [l for l in agent_md.splitlines() if l.startswith("description:")][0],
        "description: 演示用途",
    )
    (agent / "agent.md").write_text(agent_md, encoding="utf-8")
    readme = (agent / "README.md").read_text(encoding="utf-8").replace("TODO", "示例")
    (agent / "README.md").write_text(readme, encoding="utf-8")
    result = _check(ws, "demo-agent")
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("target", ["mcp", "api"])
def test_check_non_object_json_fails(ws: Path, fake_groot, target):
    _setup_valid(ws, fake_groot)
    if target == "mcp":
        (ws / "demo-agent" / "mcp" / "bad.json").write_text("[]\n", encoding="utf-8")
    else:
        (ws / "apis" / "bad.json").write_text('"x"\n', encoding="utf-8")
    result = _check(ws)
    assert result.returncode == 1
    assert "顶层必须是 JSON 对象" in result.stdout
    assert "结果: 失败" in result.stdout


def test_check_accepts_custom_mcp_var_without_limbs(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "MY_MCP_BIN: /opt/my-mcp\n",
        encoding="utf-8",
    )
    data = _valid_mcp()
    data["name"] = "my-mcp"
    data["command"] = "__MY_MCP_BIN__"
    data["args"] = ["serve"]
    (agent / "mcp" / "api-proxy.json").unlink()
    (agent / "mcp" / "my-mcp.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout
