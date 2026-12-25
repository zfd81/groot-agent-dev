#!/usr/bin/env bash
# 把工作区的 Agent（以及指定 apis 时的 api-proxy 定义）部署到本机 Groot 工作目录并渲染 __VAR__。
#
# 用法：deploy.sh [--dry-run|-n] [agent|apis...]
#   - 省略元素：部署工作区内全部 Agent（不含 apis）
#   - 写 apis：额外把 apis/ 同步到 API_DIR 并渲染
# 机器相关配置来自工作区根 .groot-agent.yaml（字段参考技能目录 templates/groot-agent.example.yaml）。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: deploy.sh [--dry-run|-n] [agent|apis...]

把 Agent 目录同步到 $GROOT_HOME/agents/<agent>/，把 apis/ 同步到 API_DIR 并渲染 __VAR__ 占位符。
  --dry-run, -n   只预览（rsync itemize-changes），不写任何文件
  省略元素        部署全部 Agent（不含 apis）
  apis           指定时同时同步并渲染 apis/ 到 API_DIR

规则：
  - 一级目录中含 agent.md 的目录 = Agent，目录名即 Agent 名
  - Agent 根级 README.md 是仓库侧文档，不部署；skills 下的 README.md 保留
  - 占位符 __VAR__ 取 .groot-agent.yaml 同名变量，未定义或为空时在预检阶段中止
  - 增量覆盖、不删除目标目录中多出来的文件
USAGE
}

DRY_RUN=0
TARGETS=()
for arg in "$@"; do
  case "$arg" in
    --dry-run|-n) DRY_RUN=1 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "未知参数: $arg" >&2; usage >&2; exit 2 ;;
    *) TARGETS+=("$arg") ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_common.sh"

if ! command -v rsync >/dev/null 2>&1; then
  echo "错误: 找不到 rsync，无法部署" >&2
  exit 1
fi
if [ -z "$GROOT_HOME" ] || [ ! -d "$GROOT_HOME" ]; then
  echo "错误: Groot 工作目录不存在: ${GROOT_HOME}（检查 .groot-agent.yaml 的 GROOT_HOME）" >&2
  exit 1
fi
if [ -n "$LIMBS_BIN" ] && [ ! -x "$LIMBS_BIN" ]; then
  echo "警告: LIMBS_BIN 不存在或不可执行: ${LIMBS_BIN}（使用 limbs MCP 的 Agent 会启动失败）" >&2
fi

# 规范化目录路径（相对路径按工作区解析，拒绝 .. 分量，解析已存在部分的符号链接）
resolve_dir_path() {
  local p="$1" cur suffix=""
  case "$p" in
    /*) ;;
    *) p="$workspace_root/$p" ;;
  esac
  case "/$p/" in
    */../*)
      return 1
      ;;
  esac
  while [ "$p" != "/" ] && [ "${p%/}" != "$p" ]; do
    p="${p%/}"
  done
  cur="$p"
  while [ "$cur" != "/" ] && [ ! -e "$cur" ]; do
    suffix="/$(basename "$cur")$suffix"
    cur="$(dirname "$cur")"
  done
  if [ -d "$cur" ]; then
    local real
    real="$(cd "$cur" && pwd -P)" || return 1
    printf '%s%s\n' "$real" "$suffix"
  else
    printf '%s\n' "$p"
  fi
}

# cmd-exec 白名单只能指向工作区目录内，防止误把无关目录放开给 Agent
if [ -n "$CMD_ALLOWED_DIRS" ]; then
  normalized="$(printf '%s' "$CMD_ALLOWED_DIRS" | tr ',' '\n')"
  while IFS= read -r d; do
    d="${d#"${d%%[![:space:]]*}"}"
    d="${d%"${d##*[![:space:]]}"}"
    [ -z "$d" ] && continue
    if ! resolved="$(resolve_dir_path "$d")"; then
      echo "错误: CMD_ALLOWED_DIRS 含非法路径（不允许 .. 分量）: ${d}" >&2
      exit 1
    fi
    case "$resolved" in
      "$workspace_root"|"$workspace_root"/*) ;;
      *)
        echo "错误: CMD_ALLOWED_DIRS 必须位于工作区目录 ${workspace_root} 之内，非法项: ${d}" >&2
        exit 1
        ;;
    esac
  done <<< "$normalized"
fi

if [ ! -d "$workspace_root/apis" ]; then
  : # 允许没有 apis/ 目录
fi

# 解析目标
DEPLOY_ALL=0
DEPLOY_APIS=0
AGENTS=()
if [ "${#TARGETS[@]}" -eq 0 ]; then
  DEPLOY_ALL=1
else
  for t in "${TARGETS[@]}"; do
    if [ "$t" = "apis" ]; then
      DEPLOY_APIS=1
    else
      if ! printf '%s' "$t" | grep -Eq '^[A-Za-z][A-Za-z0-9_-]{0,30}$'; then
        echo "错误: Agent 名不合规（命名规则 ^[A-Za-z][A-Za-z0-9_-]{0,30}\$）: $t" >&2
        exit 1
      fi
      if [ "$t" = "groot" ] || [ "$t" = "apis" ]; then
        echo "错误: 保留名不能作为部署目标: $t" >&2
        exit 1
      fi
      if [ ! -f "$workspace_root/$t/agent.md" ]; then
        echo "错误: 未知目标或不是 Agent 目录（缺少 $t/agent.md）: $t" >&2
        exit 1
      fi
      AGENTS+=("$t")
    fi
  done
fi

if [ "$DEPLOY_APIS" -eq 1 ] && [ -z "$API_DIR" ]; then
  API_DIR="$GROOT_HOME/api"
fi

if [ "$DEPLOY_ALL" -eq 1 ]; then
  for dir in "$workspace_root"/*/; do
    [ -d "$dir" ] || continue
    [ -f "$dir/agent.md" ] || continue
    AGENTS+=("$(basename "$dir")")
  done
fi

if [ "${#AGENTS[@]}" -eq 0 ] && [ "$DEPLOY_APIS" -eq 0 ]; then
  echo "错误: 没有可部署的 Agent（需要一级目录 + agent.md），也没有指定 apis" >&2
  exit 1
fi

# 收集预检源文件
preflight_srcs=()
for name in ${AGENTS[@]+"${AGENTS[@]}"}; do
  adir="$workspace_root/$name"
  preflight_srcs+=("$adir/agent.md")
  for f in "$adir"/mcp/*.json; do
    [ -f "$f" ] && preflight_srcs+=("$f")
  done
  for f in "$adir"/skills/*/SKILL.md; do
    [ -f "$f" ] && preflight_srcs+=("$f")
  done
done

api_srcs=()
if [ "$DEPLOY_APIS" -eq 1 ]; then
  if [ -d "$workspace_root/apis" ]; then
    for f in "$workspace_root"/apis/*.json; do
      [ -f "$f" ] && api_srcs+=("$f")
    done
  fi
  if [ "${#api_srcs[@]}" -eq 0 ]; then
    echo "错误: 指定了 apis，但 apis/ 下没有 .json 文件" >&2
    exit 1
  fi
  for f in "${api_srcs[@]}"; do
    preflight_srcs+=("$f")
  done
fi

if [ "${#preflight_srcs[@]}" -gt 0 ]; then
  if ! preflight_files "${preflight_srcs[@]}"; then
    echo "部署已中止：先补齐 .groot-agent.yaml" >&2
    exit 1
  fi
fi

RSYNC=(rsync -a --exclude '.DS_Store' --exclude '.gitkeep' --exclude '/README.md')
if [ "$DRY_RUN" -eq 1 ]; then
  RSYNC+=(--dry-run --itemize-changes)
fi

deployed=()
if [ "${#AGENTS[@]}" -gt 0 ]; then
  for name in "${AGENTS[@]}"; do
    src="$workspace_root/$name"
    dst="$GROOT_HOME/agents/$name"
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "[dry-run] 将部署 Agent: $name -> $dst"
      "${RSYNC[@]}" "$src/" "$dst/" || true
    else
      mkdir -p "$dst"
      "${RSYNC[@]}" "$src/" "$dst/"
      # 只渲染本次从源同步过去的文件；目标目录里残留的旧文件不预检也不改写
      if [ -f "$dst/agent.md" ]; then
        render_file "$dst/agent.md" || exit 1
      fi
      for f in "$src"/mcp/*.json; do
        [ -f "$f" ] || continue
        render_file "$dst/mcp/$(basename "$f")" || exit 1
      done
      for f in "$src"/skills/*/SKILL.md; do
        [ -f "$f" ] || continue
        render_file "$dst/${f#"$src"/}" || exit 1
      done
      extra=""
      if [ -f "$dst/README.md" ]; then
        extra="${extra} README.md"
      fi
      for f in "$dst"/mcp/*.json; do
        [ -f "$f" ] || continue
        base="$(basename "$f")"
        if [ ! -f "$src/mcp/$base" ]; then
          extra="${extra} mcp/$base"
        fi
      done
      for d in "$dst"/skills/*/; do
        [ -d "$d" ] || continue
        sname="$(basename "$d")"
        if [ ! -d "$src/skills/$sname" ]; then
          extra="${extra} skills/$sname"
        fi
      done
      if [ -n "$extra" ]; then
        echo "提示: 目标目录 $dst 存在源目录没有的旧文件（未删除，避免误删运行期内容）:${extra}"
      fi
    fi
    deployed+=("$name")
  done
fi

did_apis=0
if [ "$DEPLOY_APIS" -eq 1 ]; then
  did_apis=1
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] 将同步 apis -> $API_DIR"
  else
    mkdir -p "$API_DIR"
    "${RSYNC[@]}" "$workspace_root/apis/" "$API_DIR/"
    # 只渲染本次同步的 API 文件；API_DIR 共享目录里其他工程的 API 定义不动
    for f in "${api_srcs[@]}"; do
      render_file "$API_DIR/$(basename "$f")" || exit 1
    done
    echo "已同步 apis -> $API_DIR"
  fi
fi

if [ "${#deployed[@]}" -gt 0 ]; then
  echo "已部署 Agent: ${deployed[*]} -> $GROOT_HOME/agents/"
fi

echo
echo "生效方式："
echo "  - agent.md / mcp/*.json 改动需要重启 Groot"
echo "  - apis/*.json 改动需要重启 Groot（仅使用 limbs api-proxy 时）"
echo "  - skills/ 改动下一次请求即生效"
echo "  - Agent 目录下的 README.md 是仓库侧文档，不随部署发布；目标目录若已有旧 README.md，请人工删除"
echo "  - 部署后核对: curl -s ${GROOT_URL}/web/health | jq '.checks.mcp_servers'"
