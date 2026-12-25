"""smoke.sh：三层冒烟、凭证跳过与环境变量覆盖。"""

from __future__ import annotations

import os
from pathlib import Path

from conftest import run_script


def _setup_ws(ws: Path, fake_groot: dict[str, Path], api_key: str = "test-key", url: str = "http://localhost:8080") -> None:
    (ws / ".groot-agent.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        f"GROOT_URL: {url}\n"
        f'GROOT_API_KEY: "{api_key}"\n',
        encoding="utf-8",
    )


def _smoke(ws: Path, fake_curl: dict[str, Path], *args: str, extra_env: dict[str, str] | None = None):
    env = {
        "PATH": f"{fake_curl['bin']}:{os.environ['PATH']}",
        "FAKE_CURL_LOG": str(fake_curl["log"]),
    }
    if extra_env:
        env.update(extra_env)
    return run_script("smoke.sh", *args, cwd=ws, env=env)


def test_smoke_all_layers_pass(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot)
    result = _smoke(ws, fake_curl, "demo-agent", extra_env={"GROOT_SESSION": "session=abc"})
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout
    assert "跳过" not in result.stdout
    log = fake_curl["log"].read_text(encoding="utf-8")
    for path in ("/web/health", "/models", "/chat/completions", "/web/tools", "/web/skills"):
        assert path in log, path
    assert "Authorization: Bearer test-key" in log
    assert "Cookie: session=abc" in log
    assert "X-Agent-Name: demo-agent" in log
    assert "agent_name" in log and "demo-agent" in log


def test_smoke_skips_without_credentials(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot, api_key="")
    result = _smoke(ws, fake_curl)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "跳过" in result.stdout
    assert "部分通过" in result.stdout
    assert "结果: 通过" not in result.stdout
    log = fake_curl["log"].read_text(encoding="utf-8")
    assert "/web/health" in log
    assert "/models" not in log


def test_smoke_health_mcp_error_fails(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot)
    body = '{"status":"unhealthy","checks":{"mcp_servers":{"info":[{"name":"api-proxy","tools_count":0,"error":"exec failed"}]},"skills":{"info":{"count":0}}}}'
    result = _smoke(ws, fake_curl, extra_env={"FAKE_HEALTH_BODY": body})
    assert result.returncode != 0
    assert "MCP 连接异常" in result.stdout + result.stderr
    assert "结果: 失败" in result.stdout


def test_smoke_health_non_200_fails(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot)
    result = _smoke(ws, fake_curl, extra_env={"FAKE_HEALTH_CODE": "502"})
    assert result.returncode != 0
    assert "502" in result.stdout + result.stderr


def test_smoke_api_non_200_fails(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot)
    result = _smoke(ws, fake_curl, extra_env={"FAKE_MODELS_CODE": "401"})
    assert result.returncode != 0
    assert "401" in result.stdout + result.stderr


def test_smoke_chat_empty_content_fails(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot)
    body = '{"id":"c1","choices":[{"message":{"content":""}}]}'
    result = _smoke(ws, fake_curl, extra_env={"FAKE_CHAT_BODY": body})
    assert result.returncode != 0
    assert "对话响应没有内容" in result.stdout + result.stderr


def test_smoke_web_layer_non_200_fails(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot)
    result = _smoke(
        ws, fake_curl,
        extra_env={"GROOT_SESSION": "session=abc", "FAKE_TOOLS_CODE": "401"},
    )
    assert result.returncode != 0
    assert "401" in result.stdout + result.stderr


def test_smoke_env_overrides_config(ws, fake_groot, fake_curl):
    _setup_ws(ws, fake_groot, url="http://localhost:8080", api_key="config-key")
    result = _smoke(
        ws, fake_curl,
        extra_env={"GROOT_URL": "http://127.0.0.1:9999", "GROOT_API_KEY": "env-key"},
    )
    assert result.returncode == 0, result.stdout + result.stderr
    log = fake_curl["log"].read_text(encoding="utf-8")
    assert "http://127.0.0.1:9999/web/health" in log
    assert "Authorization: Bearer env-key" in log
    assert "config-key" not in log
