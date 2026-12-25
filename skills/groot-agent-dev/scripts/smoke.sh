#!/usr/bin/env bash
# Groot Agent 冒烟测试：健康检查（免认证）→ API 层 → Web 层；缺凭证的层跳过。
#
# 用法：
#   smoke.sh [agent-name]
#   GROOT_API_KEY=<key> GROOT_SESSION=<cookie> smoke.sh <agent-name>
# 凭证优先级：进程环境变量 > .groot-agent.yaml。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: smoke.sh [agent-name]

三层冒烟（凭证优先级：环境变量 > .groot-agent.yaml）：
  1. 健康检查（免认证）：GET /web/health，MCP 无 error 才算通过
  2. API 层（GROOT_API_KEY）：GET /models、一次 POST /chat/completions
  3. Web 层（GROOT_SESSION，Web 登录 Cookie）：GET /web/tools、/web/skills
缺凭证的层明确标注跳过（跳过不等于通过）；任一层失败退出 1。
USAGE
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac
if [ $# -gt 1 ]; then
  echo "错误: 只能指定一个 Agent 名" >&2
  usage >&2
  exit 2
fi
AGENT="${1:-}"

ENV_URL="${GROOT_URL:-}"
ENV_KEY="${GROOT_API_KEY:-}"
ENV_SESSION="${GROOT_SESSION:-}"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_common.sh"

for tool in curl jq; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "错误: 找不到 $tool 命令" >&2
    exit 1
  fi
done

BASE="${ENV_URL:-$GROOT_URL}"
KEY="${ENV_KEY:-$GROOT_API_KEY}"
SESSION="${ENV_SESSION:-}"
fail=0
skipped=0
skipped_names=""

http() { # http METHOD PATH [EXTRA_CURL_ARGS...]
  local method="$1" path="$2"
  shift 2
  curl -sS -m 120 -X "$method" -w $'\n%{http_code}' "$@" "${BASE}${path}"
}

split_response() { # sets RESP_BODY / RESP_CODE
  RESP_BODY="${1%$'\n'*}"
  RESP_CODE="${1##*$'\n'}"
}

skip_layer() {
  skipped=$((skipped + 1))
  if [ -n "$skipped_names" ]; then
    skipped_names="${skipped_names}、$1"
  else
    skipped_names="$1"
  fi
}

echo "== 1. 健康检查 =="
split_response "$(http GET /web/health || true)"
if [ "$RESP_CODE" != "200" ]; then
  echo "失败: /web/health 返回 HTTP ${RESP_CODE:-无响应}" >&2
  if [ -n "$RESP_BODY" ]; then
    echo "$RESP_BODY" >&2
  fi
  exit 1
fi
if ! printf '%s\n' "$RESP_BODY" | jq empty >/dev/null 2>&1; then
  echo "失败: /web/health 返回的不是合法 JSON" >&2
  exit 1
fi
echo "服务状态: $(printf '%s\n' "$RESP_BODY" | jq -r '.status' 2>/dev/null || true)"
printf '%s\n' "$RESP_BODY" | jq -r '.checks.mcp_servers.info[]? | "  MCP \(.name): tools=\(.tools_count)\(if .error then " error=\(.error)" else "" end)"' 2>/dev/null || true
echo "  Skills: $(printf '%s\n' "$RESP_BODY" | jq -r '.checks.skills.info.count // "?"' 2>/dev/null || true) 个"

mcp_errors="$(printf '%s\n' "$RESP_BODY" | jq '[.checks.mcp_servers.info[]? | select(.error != null)] | length' 2>/dev/null || echo 0)"
if [ "$mcp_errors" -gt 0 ]; then
  echo "失败: ${mcp_errors} 个 MCP 连接异常（看上面的 error，或重启 Groot 后复查）" >&2
  fail=1
fi

if [ -z "$KEY" ]; then
  echo
  echo "== 2. API 层：跳过（未设置 GROOT_API_KEY）=="
  skip_layer "API 层"
else
  echo
  echo "== 2. API 层 =="
  split_response "$(http GET /models -H "Authorization: Bearer ${KEY}" || true)"
  if [ "$RESP_CODE" != "200" ]; then
    echo "失败: /models 返回 HTTP ${RESP_CODE}" >&2
    if [ -n "$RESP_BODY" ]; then
      echo "$RESP_BODY" >&2
    fi
    fail=1
  else
    echo "模型数量: $(printf '%s\n' "$RESP_BODY" | jq -r '.data | length' 2>/dev/null || echo "?")"
  fi

  payload="$(jq -n --arg user "smoke" --arg content "请只回复两个字：正常" --arg agent "$AGENT" \
    '{user: $user, messages: [{role: "user", content: $content}]} + (if $agent == "" then {} else {agent_name: $agent} end)')"
  split_response "$(http POST /chat/completions -H "Authorization: Bearer ${KEY}" -H 'Content-Type: application/json' -d "$payload" || true)"
  if [ "$RESP_CODE" != "200" ]; then
    echo "失败: /chat/completions 返回 HTTP ${RESP_CODE}" >&2
    if [ -n "$RESP_BODY" ]; then
      echo "$RESP_BODY" >&2
    fi
    fail=1
  else
    content="$(printf '%s\n' "$RESP_BODY" | jq -r '.choices[0].message.content // ""' 2>/dev/null || true)"
    if [ -z "$content" ]; then
      echo "失败: 对话响应没有内容" >&2
      echo "$RESP_BODY" >&2
      fail=1
    else
      echo "对话: session_id=$(printf '%s\n' "$RESP_BODY" | jq -r '.session_id // "-"' 2>/dev/null || true) chat_id=$(printf '%s\n' "$RESP_BODY" | jq -r '.id // "-"' 2>/dev/null || true)"
      echo "回复: ${content:0:80}"
    fi
  fi
fi

if [ -z "$SESSION" ]; then
  echo
  echo "== 3. Web 层：跳过（未设置 GROOT_SESSION）=="
  skip_layer "Web 层"
else
  echo
  echo "== 3. Web 层 =="
  if [ -n "$AGENT" ]; then
    split_response "$(http GET /web/tools -H "Cookie: ${SESSION}" -H "X-Agent-Name: ${AGENT}" || true)"
  else
    split_response "$(http GET /web/tools -H "Cookie: ${SESSION}" || true)"
  fi
  if [ "$RESP_CODE" != "200" ]; then
    echo "失败: /web/tools 返回 HTTP ${RESP_CODE}（Cookie 可能已过期）" >&2
    if [ -n "$RESP_BODY" ]; then
      echo "$RESP_BODY" >&2
    fi
    fail=1
  else
    echo "工具清单: $(printf '%s\n' "$RESP_BODY" | jq -r 'if type == "array" then "\(length) 个分组" else "已返回" end' 2>/dev/null || echo "已返回")"
    printf '%s\n' "$RESP_BODY" | jq -r 'if type == "array" then .[] | "  \(.name // "?"): \(.tools | length // 0) 个工具" else empty end' 2>/dev/null || true
  fi

  if [ -n "$AGENT" ]; then
    split_response "$(http GET /web/skills -H "Cookie: ${SESSION}" -H "X-Agent-Name: ${AGENT}" || true)"
  else
    split_response "$(http GET /web/skills -H "Cookie: ${SESSION}" || true)"
  fi
  if [ "$RESP_CODE" != "200" ]; then
    echo "失败: /web/skills 返回 HTTP ${RESP_CODE}" >&2
    if [ -n "$RESP_BODY" ]; then
      echo "$RESP_BODY" >&2
    fi
    fail=1
  else
    echo "Skill 清单: $(printf '%s\n' "$RESP_BODY" | jq -r 'if type == "array" then .[] | .name else . end' 2>/dev/null | paste -sd, - || true)"
  fi
fi

echo
if [ "$fail" -ne 0 ]; then
  echo "结果: 失败"
  exit 1
fi
if [ "$skipped" -gt 0 ]; then
  echo "结果: 部分通过（跳过 ${skipped} 层：${skipped_names}；跳过不等于通过）"
  exit 0
fi
echo "结果: 通过"
