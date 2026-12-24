#!/usr/bin/env bash
# 输出当前工作区配置对应的 export 语句，供手动命令使用：
#   eval "$(./ga env)"
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: env.sh

输出可 eval 的 export 语句：GROOT_HOME、GROOT_URL，以及非空时的 API_DIR、LIMBS_BIN（limbs 可选）；
stdout 不是终端时同时输出 GROOT_API_KEY（在终端直接运行时只打印注释，不显示 Key）。
示例:
  eval "$(./ga env)"
USAGE
}

case "${1:-}" in
  "" ) ;;
  -h|--help) usage; exit 0 ;;
  *) echo "错误: env.sh 不接受参数: $1" >&2; usage >&2; exit 2 ;;
esac

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_common.sh"

printf 'export GROOT_HOME=%q\n' "$GROOT_HOME"
printf 'export GROOT_URL=%q\n' "$GROOT_URL"
if [ -n "$API_DIR" ]; then
  printf 'export API_DIR=%q\n' "$API_DIR"
fi
if [ -n "$LIMBS_BIN" ]; then
  printf 'export LIMBS_BIN=%q\n' "$LIMBS_BIN"
fi
if [ -n "$GROOT_API_KEY" ]; then
  if [ -t 1 ]; then
    printf '# GROOT_API_KEY 已配置（直接运行不显示；用 eval "$(./ga env)" 载入）\n'
  else
    printf 'export GROOT_API_KEY=%q\n' "$GROOT_API_KEY"
  fi
fi
