#!/usr/bin/env bash
# 从 apis/*.json 生成 api-proxy 的 Skill，输出到指定 Agent 的 skills/。
#
# 用法：gen-skills.sh <agent> [api_name...]
#   不带 API 名：生成 apis/ 下全部 API 的 Skill
#   带 API 名：只生成列出的 API，避免把不相关的 API Skill 带进 Agent
#
# apis/*.json 里的 __VAR__ 不能直接交给 limbs（它要求 url 是绝对 http(s) 地址）。
# 这里先按 .groot-agent.yaml 渲染到临时目录再调用 gen-skills；仓库源文件保持占位符。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: gen-skills.sh <agent> [api_name...]

从工作区 apis/*.json 生成 api-proxy 的 Skill 到 <agent>/skills/：
  - 不带 API 名：生成全部 API 的 Skill
  - 带 API 名：只生成列出的 API（未知名报错）
  - 调用前把 apis 的 __VAR__ 按 .groot-agent.yaml 渲染到临时目录，源文件不改
  - 需要 .groot-agent.yaml 的 LIMBS_BIN 指向可执行的 limbs
USAGE
}

case "${1:-}" in
  ""|-h|--help)
    usage
    [ -n "${1:-}" ] || exit 2
    exit 0
    ;;
esac

agent="$1"
shift
FILTER=("$@")

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_common.sh"

if [ ! -f "$workspace_root/$agent/agent.md" ]; then
  echo "错误: 不是 Agent 目录（缺少 $agent/agent.md）: $agent" >&2
  exit 1
fi
if [ -z "$LIMBS_BIN" ]; then
  echo "错误: .groot-agent.yaml 缺少 LIMBS_BIN（gen-skills 是 limbs api-proxy 的可选能力；未安装 limbs 请改用手写 Skill 或自定义 MCP）" >&2
  exit 1
fi
if [ ! -x "$LIMBS_BIN" ]; then
  echo "错误: LIMBS_BIN 不存在或不可执行: $LIMBS_BIN（gen-skills 需要 limbs api-proxy；未安装 limbs 请改用手写 Skill 或自定义 MCP）" >&2
  exit 1
fi

shopt -s nullglob
files=("$workspace_root"/apis/*.json)
shopt -u nullglob
if [ "${#files[@]}" -eq 0 ]; then
  echo "错误: apis/ 下没有 .json（$workspace_root/apis）" >&2
  exit 1
fi

tmp="$(mktemp -d)"
cleanup() { rm -rf "$tmp"; }
trap cleanup EXIT

# 先按 .name 过滤（不渲染），只把选中/全部 API 渲染到临时目录
selected_srcs=()
if [ "${#FILTER[@]}" -gt 0 ]; then
  for f in "${files[@]}"; do
    api_name="$(jq -r 'select(type == "object") | .name // empty' "$f" 2>/dev/null || true)"
    matched=0
    for want in "${FILTER[@]}"; do
      if [ "$api_name" = "$want" ]; then
        matched=1
      fi
    done
    if [ "$matched" -eq 1 ]; then
      selected_srcs+=("$f")
    fi
  done
  missing=()
  for want in "${FILTER[@]}"; do
    found=0
    for f in ${selected_srcs[@]+"${selected_srcs[@]}"}; do
      api_name="$(jq -r 'select(type == "object") | .name // empty' "$f" 2>/dev/null || true)"
      if [ "$api_name" = "$want" ]; then
        found=1
        break
      fi
    done
    if [ "$found" -eq 0 ]; then
      missing+=("$want")
    fi
  done
  if [ "${#missing[@]}" -gt 0 ]; then
    echo "错误: 未知的 API 名: ${missing[*]}" >&2
    exit 1
  fi
else
  selected_srcs=("${files[@]}")
fi

for f in "${selected_srcs[@]}"; do
  base="$(basename "$f")"
  cp "$f" "$tmp/$base"
  if ! render_file "$tmp/$base"; then
    exit 1
  fi
done

shopt -s nullglob
left=("$tmp"/*.json)
shopt -u nullglob
if [ "${#left[@]}" -eq 0 ]; then
  echo "错误: 没有匹配的 API" >&2
  exit 1
fi

mkdir -p "$workspace_root/$agent/skills"
"$LIMBS_BIN" api-proxy gen-skills \
  --api-dir "$tmp" \
  --output-dir "$workspace_root/$agent/skills" \
  --server-name api-proxy

echo "已生成 Skill 到 $workspace_root/$agent/skills"
