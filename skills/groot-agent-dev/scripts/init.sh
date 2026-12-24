#!/usr/bin/env bash
# 初始化 Groot Agent 工作区：写 gagents.yaml、gagents.yaml.example、ga、工作区规则与 .gitignore。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: init.sh [--groot-home PATH] [--url URL] [--api-key KEY]
              [--limbs-bin PATH] [--api-dir PATH] [--cmd-allowed-dirs DIRS]
              [--skill-dir PATH] [--force]

在当前目录初始化 Groot Agent 工作区（当前目录作为工作区根）：
  --groot-home PATH        本机 Groot 工作目录，默认 ~/.groot
  --url URL                本机 Groot 访问地址，默认 http://localhost:8080
  --api-key KEY            Groot API Key，默认空
  --limbs-bin PATH         可选：limbs 可执行文件绝对路径，默认空（只写配置，不校验存在）
  --api-dir PATH           可选：api-proxy 配置目录，默认 <GROOT_HOME>/api
  --cmd-allowed-dirs DIRS  可选：cmd-exec 目录白名单（逗号分隔），默认当前目录
  --skill-dir PATH         技能目录（默认按本脚本位置推导），写入 ga 的默认定位路径
  --force                  已存在 gagents.yaml 时覆盖重写
USAGE
}

groot_home_arg=""
base_url="http://localhost:8080"
api_key=""
limbs_bin_arg=""
api_dir_arg=""
cmd_allowed_dirs_arg=""
skill_dir_arg=""
force=0

while [ $# -gt 0 ]; do
  case "$1" in
    --groot-home)         [ $# -ge 2 ] || { usage >&2; exit 2; }; groot_home_arg="$2"; shift 2 ;;
    --url)                [ $# -ge 2 ] || { usage >&2; exit 2; }; base_url="$2"; shift 2 ;;
    --api-key)            [ $# -ge 2 ] || { usage >&2; exit 2; }; api_key="$2"; shift 2 ;;
    --limbs-bin)          [ $# -ge 2 ] || { usage >&2; exit 2; }; limbs_bin_arg="$2"; shift 2 ;;
    --api-dir)            [ $# -ge 2 ] || { usage >&2; exit 2; }; api_dir_arg="$2"; shift 2 ;;
    --cmd-allowed-dirs)   [ $# -ge 2 ] || { usage >&2; exit 2; }; cmd_allowed_dirs_arg="$2"; shift 2 ;;
    --skill-dir)          [ $# -ge 2 ] || { usage >&2; exit 2; }; skill_dir_arg="$2"; shift 2 ;;
    --force)              force=1; shift ;;
    -h|--help)            usage; exit 0 ;;
    *) echo "错误: 未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -n "$skill_dir_arg" ]; then
  skill_dir="$(cd "$skill_dir_arg" && pwd)"
else
  skill_dir="$(cd "$script_dir/.." && pwd)"
fi
templates_dir="$skill_dir/templates"
workspace="$(pwd -P)"

if [ ! -f "$templates_dir/ga" ]; then
  echo "错误: 技能模板目录不完整: $templates_dir" >&2
  exit 1
fi

groot_home_written="${groot_home_arg:-~/.groot}"
optional_config=0
if [ -n "$limbs_bin_arg" ] || [ -n "$api_dir_arg" ] || [ -n "$cmd_allowed_dirs_arg" ]; then
  optional_config=1
fi
if [ "$optional_config" -eq 1 ]; then
  if [ -z "$cmd_allowed_dirs_arg" ]; then
    cmd_allowed_dirs_arg="$workspace"
  fi
  if [ -z "$api_dir_arg" ]; then
    case "$groot_home_written" in
      /*|"~"*|'$HOME'*) api_dir_written="${groot_home_written%/}/api" ;;
      *) api_dir_written="$workspace/${groot_home_written%/}/api" ;;
    esac
  else
    api_dir_written="$api_dir_arg"
  fi
fi

if [ -f "$workspace/gagents.yaml" ] && [ "$force" -ne 1 ]; then
  echo "错误: $workspace/gagents.yaml 已存在；确认覆盖请加 --force" >&2
  exit 1
fi

# 1) 本机配置
{
  printf '# Groot Agent 工作区配置（由 groot-agent-dev init.sh 生成；扁平 YAML，值里不要有 #）\n'
  printf '# 本文件已被 git 忽略；模板见 gagents.yaml.example。\n'
  printf 'GROOT_HOME: %s\n' "$groot_home_written"
  printf 'GROOT_URL: %s\n' "$base_url"
  printf 'GROOT_API_KEY: "%s"\n' "$api_key"
  if [ "$optional_config" -eq 1 ]; then
    printf '# 以下变量是可选的：仅在使用 limbs 提供的 MCP / api-proxy 时需要；自定义 MCP 变量可直接在本文件追加 KEY。\n'
    if [ -n "$limbs_bin_arg" ]; then
      printf 'LIMBS_BIN: %s\n' "$limbs_bin_arg"
    else
      printf 'LIMBS_BIN: ""\n'
    fi
    printf 'API_DIR: %s\n' "$api_dir_written"
    printf 'CMD_ALLOWED_DIRS: %s\n' "$cmd_allowed_dirs_arg"
  else
    printf '# 可选：使用 limbs 提供的 MCP 时可追加 LIMBS_BIN、API_DIR、CMD_ALLOWED_DIRS；\n'
    printf '# 使用自定义 MCP 时可直接追加自己的变量（如 MY_MCP_BIN）。\n'
  fi
} > "$workspace/gagents.yaml"

# 2) 可提交的模板（已存在不覆盖）
if [ ! -e "$workspace/gagents.yaml.example" ]; then
  cp "$templates_dir/gagents.example.yaml" "$workspace/gagents.yaml.example"
fi

# 3) 入口命令 ga
python3 - "$templates_dir/ga" "$workspace/ga" "$skill_dir" <<'PY'
import sys
from pathlib import Path
tpl, target, skill = sys.argv[1:4]
text = Path(tpl).read_text(encoding="utf-8").replace("@SKILL_DIR@", skill)
Path(target).write_text(text, encoding="utf-8")
Path(target).chmod(0o755)
PY

# 4) 工作区规则：缺失则复制；已有文件保留原文并追加带标记片段（幂等）
for agent_file in AGENTS.md CLAUDE.md; do
  target="$workspace/$agent_file"
  if [ ! -e "$target" ]; then
    cp "$templates_dir/workspace-rules.md" "$target"
  elif ! grep -q '<!-- groot-agent-dev:start -->' "$target"; then
    if [ -s "$target" ] && [ "$(tail -c 1 "$target" | wc -l | tr -d ' ')" = "0" ]; then
      printf '\n' >> "$target"
    fi
    cat "$templates_dir/workspace-rules.md" >> "$target"
  fi
done

# 5) .gitignore 追加条目（幂等）
gitignore="$workspace/.gitignore"
[ -e "$gitignore" ] || : > "$gitignore"
if [ -s "$gitignore" ] && [ "$(tail -c 1 "$gitignore" | wc -l | tr -d ' ')" = "0" ]; then
  printf '\n' >> "$gitignore"
fi
for entry in 'gagents.yaml' '__pycache__/' '*.py[cod]' '.pytest_cache/' '.env' '.DS_Store' '.superpowers/'; do
  if ! grep -qxF "$entry" "$gitignore"; then
    printf '%s\n' "$entry" >> "$gitignore"
  fi
done

found_sp=0
for sp_root in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" "$HOME/.agents" "$HOME/.codex"; do
  [ -d "$sp_root" ] || continue
  if find "$sp_root" -maxdepth 6 -iname '*superpowers*' -print -quit 2>/dev/null | grep -q .; then
    found_sp=1
    break
  fi
done
if [ "$found_sp" -ne 1 ]; then
  echo "提示: 未检测到 Superpowers（或兼容技能集）；请在所用 agent 中安装 Superpowers（如 superpowers@claude-plugins-official 或对应 agent 的 skills/plugins 机制）" >&2
fi

cat <<EOF
已初始化 Groot Agent 工作区: $workspace
  配置:      $workspace/gagents.yaml（已 git 忽略）
  配置模板:  $workspace/gagents.yaml.example（可提交）
  入口命令:  $workspace/ga
  工作区规则: $workspace/AGENTS.md、$workspace/CLAUDE.md

下一步:
  1. 创建 Agent 骨架: ./ga new <agent>
  2. 校验资产与手册: ./ga check
  3. 部署到本地 Groot: ./ga deploy <agent> [apis]，然后重启 Groot
  4. 冒烟验证: ./ga smoke <agent>
EOF
