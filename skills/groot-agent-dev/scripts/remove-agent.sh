#!/usr/bin/env bash
# 删除 Agent：默认只打印将删除的路径，加 --yes 才执行。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: remove-agent.sh <agent> [--yes]

删除一个 Groot Agent 的两处产物：
  1. 工作区源码目录  <workspace>/<agent>
  2. 本机运行目录    $GROOT_HOME/agents/<agent>

默认只打印将删除的路径与提醒，不改动任何文件；加 --yes 才执行删除。
不删除全局 apis/*.json（可能被其他 Agent 共用）；删除后需重启 Groot 生效。
USAGE
}

yes=0
name=""
for arg in "$@"; do
  case "$arg" in
    -h|--help) usage; exit 0 ;;
    --yes) yes=1 ;;
    -*) echo "错误: 未知参数 $arg" >&2; usage >&2; exit 2 ;;
    *)
      if [ -n "$name" ]; then
        echo "错误: 只能指定一个 Agent 名（已有 ${name}，又收到 ${arg}）" >&2
        exit 2
      fi
      name="$arg"
      ;;
  esac
done
if [ -z "$name" ]; then
  usage >&2
  exit 1
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_common.sh"

if ! printf '%s' "$name" | grep -Eq '^[A-Za-z][A-Za-z0-9_-]{0,30}$'; then
  echo "错误: Agent 名 '$name' 不符合命名规则 '^[A-Za-z][A-Za-z0-9_-]{0,30}\$'" >&2
  exit 1
fi
if [ "$name" = "groot" ]; then
  echo "错误: groot 是平台保留名，不能删除" >&2
  exit 1
fi

src="$workspace_root/$name"
host="$GROOT_HOME/agents/$name"

if [ ! -d "$src" ] || [ ! -f "$src/agent.md" ]; then
  echo "错误: 不是 Agent 目录（缺少 ${name}/agent.md）: $src" >&2
  exit 1
fi

if [ "$yes" -ne 1 ]; then
  cat <<EOF
将删除以下路径（尚未删除，确认后加 --yes 执行）:
  工作区目录: $src
  运行目录:   $host
提醒:
  - 全局 apis/*.json 不会被删除；不再使用时请手工清理
  - 删除后需重启 Groot 才生效
EOF
  exit 0
fi

if [ -e "$src" ] || [ -L "$src" ]; then
  rm -rf "$src"
  echo "已删除: $src"
fi
if [ -e "$host" ] || [ -L "$host" ]; then
  rm -rf "$host"
  echo "已删除: $host"
else
  echo "运行目录不存在，跳过: $host"
fi

cat <<EOF
删除完成。
提醒:
  - 全局 apis/*.json 未删除；不再使用时请手工清理
  - 重启 Groot 后才生效
EOF
