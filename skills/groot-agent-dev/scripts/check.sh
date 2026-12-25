#!/usr/bin/env bash
# 静态校验工作区里的 Agent 资产、使用手册与 apis 定义（无凭证可跑）。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: check.sh [agent...]

静态校验：
  - 不给 Agent：校验全部一级目录含 agent.md 的 Agent + apis/*.json（若有）
  - 给 Agent：只校验列出的 Agent
校验项：Agent 命名、agent.md frontmatter（description/agents）、skills（name/description）、
MCP（JSON、name 唯一、isActive 显式 true、type、stdio command 为 __VAR__ 占位符或标准系统命令、
远程 MCP 有 baseUrl）、
apis（JSON、字段、parameters 声明与 required/default 互斥、auth 不接受 ${param}）、
README.md（存在、7 个核心章节、无密钥特征与机器路径）、资产无机器路径与未定义占位符。
每个问题输出一行 [FAIL]，全部通过输出 结果: 通过；否则 结果: 失败 并退出 1。
USAGE
}

TARGETS=()
for arg in "$@"; do
  case "$arg" in
    -h|--help) usage; exit 0 ;;
    -*) echo "未知参数: $arg" >&2; usage >&2; exit 2 ;;
    *) TARGETS+=("$arg") ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_common.sh"

if ! command -v jq >/dev/null 2>&1; then
  echo "错误: 找不到 jq，无法校验 JSON" >&2
  exit 1
fi

FAIL=0
pass() { printf '[PASS] %s\n' "$1"; }
fail() { printf '[FAIL] %s\n' "$1"; FAIL=1; }

trim() {
  local s="$1"
  s="${s#"${s%%[![:space:]]*}"}"
  s="${s%"${s##*[![:space:]]}"}"
  printf '%s' "$s"
}

frontmatter() {
  awk 'NR==1 && $0=="---" {inside=1; next} inside && $0=="---" {exit} inside {print}' "$1"
}

fm_get() {
  local file="$1" key="$2" val
  val="$(frontmatter "$file" | awk -v k="$key" 'index($0, k ":") == 1 { sub("^" k ":", ""); print; exit }')"
  val="${val%$'\r'}"
  val="$(trim "$val")"
  case "$val" in
    \"*\") val="${val#\"}"; val="${val%\"}" ;;
    \'*\') val="${val#\'}"; val="${val%\'}" ;;
  esac
  printf '%s' "$val"
}

scan_assets() {
  local f="$1" label="$2"
  [ -f "$f" ] || return 0
  if grep -Eq '/Users/|/Volumes/|/home/|/root/' "$f"; then
    fail "$label: 含机器绝对路径（/Users/、/Volumes/、/home/ 或 /root/）"
  fi
}

scan_secrets() {
  local f="$1" label="$2"
  [ -f "$f" ] || return 0
  if grep -Eq 'eyJ[A-Za-z0-9_-]{10,}' "$f"; then
    fail "$label: 疑似含密钥（JWT 形态）"
  fi
  if grep -Eq 'sk-[A-Za-z0-9]{10,}' "$f"; then
    fail "$label: 疑似含密钥（sk- 形态）"
  fi
  if grep -Eq '[0-9a-fA-F]{24,}' "$f"; then
    fail "$label: 疑似含密钥（长十六进制串）"
  fi
}

check_placeholders() {
  local f="$1" label="$2" line rest var value
  [ -f "$f" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    rest="$line"
    while [[ "$rest" =~ __([A-Z][A-Z0-9_]*)__ ]]; do
      var="${BASH_REMATCH[1]}"
      if ! value="$(config_get "$var")"; then
        fail "$label: 未定义的配置变量 ${var}（请在 .groot-agent.yaml 补上）"
      elif [ -z "$value" ]; then
        fail "$label: 配置变量为空 ${var}（请在 .groot-agent.yaml 填写）"
      fi
      rest="${rest//"${BASH_REMATCH[0]}"/}"
    done
  done < "$f"
}

check_agent() {
  local name="$1" adir="$workspace_root/$1"
  if ! printf '%s' "$name" | grep -Eq '^[A-Za-z][A-Za-z0-9_-]{0,30}$'; then
    fail "Agent 名不合规（命名规则 ^[A-Za-z][A-Za-z0-9_-]{0,30}）: $name"
    return 0
  fi
  if [ "$name" = "groot" ]; then
    fail "Agent 名不能是平台保留名 groot"
    return 0
  fi
  pass "Agent $name: 命名合规"

  local agent_md="$adir/agent.md"
  if [ ! -s "$agent_md" ]; then
    fail "Agent $name: agent.md 为空或缺失"
  fi
  if [ "$(head -n 1 "$agent_md" 2>/dev/null || true)" != "---" ]; then
    fail "Agent $name: agent.md 缺少 frontmatter（首行必须是 ---）"
  else
    local desc agents_val
    desc="$(fm_get "$agent_md" description)"
    if [ -z "$desc" ]; then
      fail "Agent $name: agent.md frontmatter 缺少非空 description"
    elif printf '%s' "$desc" | grep -q 'TODO' || printf '%s' "$desc" | grep -q '@AGENT_NAME@'; then
      fail "Agent $name: agent.md 的 description 仍是模板占位（TODO），请填写实际用途"
    else
      pass "Agent $name: description 非空"
    fi
    agents_val="$(fm_get "$agent_md" agents)"
    if [ -n "$agents_val" ]; then
      case "$agents_val" in
        \[*\])
          local inner tok toks
          inner="${agents_val#\[}"
          inner="${inner%\]}"
          IFS=',' read -r -a toks <<< "$inner"
          for tok in ${toks[@]+"${toks[@]}"}; do
            tok="$(trim "$tok")"
            case "$tok" in
              \"*\") tok="${tok#\"}"; tok="${tok%\"}" ;;
              \'*\') tok="${tok#\'}"; tok="${tok%\'}" ;;
            esac
            [ -z "$tok" ] && continue
            if [ "$tok" = "$name" ]; then
              fail "Agent $name: agents 不得包含自身 $name"
            fi
            if [ "$tok" = "groot" ]; then
              fail "Agent $name: agents 不得包含 groot"
            fi
          done
          ;;
        *)
          fail "Agent $name: agents 需为 [..] 列表形式"
          ;;
      esac
    fi
  fi
  check_placeholders "$agent_md" "Agent $name agent.md"
  scan_assets "$agent_md" "Agent $name agent.md"
  scan_secrets "$agent_md" "Agent $name agent.md"

  if [ -d "$adir/skills" ]; then
    local sdir sname sk skname
    for sdir in "$adir"/skills/*/; do
      [ -d "$sdir" ] || continue
      sname="$(basename "$sdir")"
      sk="$sdir/SKILL.md"
      if [ ! -f "$sk" ]; then
        fail "Agent $name: skills/$sname 缺少 SKILL.md"
        continue
      fi
      skname="$(fm_get "$sk" name)"
      if [ -z "$skname" ]; then
        fail "Agent $name: skills/$sname/SKILL.md frontmatter 缺少 name"
      elif [ "$skname" != "$sname" ]; then
        fail "Agent $name: Skill name '$skname' 与目录名 '$sname' 不一致"
      elif ! printf '%s' "$skname" | grep -Eq '^[A-Za-z][A-Za-z0-9_-]{0,63}$'; then
        fail "Agent $name: Skill name 不合规: $skname"
      else
        pass "Agent $name: Skill $sname name 与目录一致"
      fi
      if [ -z "$(fm_get "$sk" description)" ]; then
        fail "Agent $name: skills/$sname/SKILL.md frontmatter 缺少非空 description"
      fi
      check_placeholders "$sk" "Agent $name skills/$sname/SKILL.md"
      scan_assets "$sk" "Agent $name skills/$sname/SKILL.md"
      scan_secrets "$sk" "Agent $name skills/$sname/SKILL.md"
    done
  fi

  if [ -d "$adir/mcp" ]; then
    local mfile mlabel mname mtype mcmd mbase seen mcp_count
    seen="|"
    mcp_count=0
    for mfile in "$adir"/mcp/*.json; do
      [ -f "$mfile" ] || continue
      mcp_count=$((mcp_count + 1))
      mlabel="Agent $name $(basename "$mfile")"
      if ! jq empty "$mfile" >/dev/null 2>&1; then
        fail "$mlabel: JSON 语法错误"
        continue
      fi
      if ! jq -e 'type == "object"' "$mfile" >/dev/null 2>&1; then
        fail "$mlabel: 顶层必须是 JSON 对象"
        continue
      fi
      mname="$(jq -r '.name // empty' "$mfile")"
      if [ -z "$mname" ]; then
        fail "$mlabel: 缺少 name"
      elif printf '%s' "$seen" | grep -Fq "|$mname|"; then
        fail "$mlabel: MCP name 重复: $mname"
      else
        seen="$seen$mname|"
        pass "$mlabel: name 唯一 ($mname)"
      fi
      if ! jq -e '.isActive == true' "$mfile" >/dev/null 2>&1; then
        fail "$mlabel: isActive 必须显式为 true"
      fi
      mtype="$(jq -r '.type // empty' "$mfile")"
      case "$mtype" in
        stdio|sse|streamable_http) ;;
        *) fail "$mlabel: type 不支持或缺失: ${mtype:-空}" ;;
      esac
      if [ "$mtype" = "stdio" ]; then
        mcmd="$(jq -r '.command // empty' "$mfile")"
        if [ -z "$mcmd" ]; then
          fail "$mlabel: 缺少 command"
        elif printf '%s' "$mcmd" | grep -Eq '^__[A-Z][A-Z0-9_]*__$'; then
          :
        elif printf '%s' "$mcmd" | grep -Eq '^/(usr/)?(s?bin)/[A-Za-z0-9._+-]+$'; then
          :
        elif printf '%s' "$mcmd" | grep -Eq '^[A-Za-z0-9._+-]+$'; then
          :
        else
          fail "$mlabel: command 应为 __VAR__ 占位符、标准系统命令（如 /bin/sh）或 PATH 中的命令名，不能写机器路径、~ 或相对路径: $mcmd"
        fi
      elif [ "$mtype" = "sse" ] || [ "$mtype" = "streamable_http" ]; then
        mbase="$(jq -r '.baseUrl // empty' "$mfile")"
        if [ -z "$mbase" ]; then
          fail "$mlabel: $mtype 类型缺少 baseUrl"
        fi
      fi
      check_placeholders "$mfile" "$mlabel"
      scan_assets "$mfile" "$mlabel"
      scan_secrets "$mfile" "$mlabel"
    done
    if [ "$mcp_count" -eq 0 ]; then
      pass "Agent $name: 无 MCP 配置"
    fi
  fi

  local readme="$adir/README.md" sec
  if [ ! -f "$readme" ]; then
    fail "Agent $name: 缺少 README.md 使用手册"
  else
    if [ ! -s "$readme" ]; then
      fail "Agent $name: README.md 为空"
    fi
    local headings
    headings="$(grep -E '^#{2,6}[[:space:]]' "$readme" || true)"
    for sec in \
      "这是什么|什么时候用" \
      "前置依赖" \
      "包含的资产" \
      "配置" \
      "部署" \
      "验证" \
      "生效方式|常见故障|排错"; do
      if ! printf '%s\n' "$headings" | grep -Eq "$sec"; then
        fail "Agent $name: README.md 缺少章节（匹配: ${sec}）"
      fi
    done
    if grep -q 'TODO' "$readme"; then
      fail "Agent $name: README.md 仍含 TODO 占位，请按 readme-spec 补齐后删除"
    fi
    if grep -q '@AGENT_NAME@' "$readme"; then
      fail "Agent $name: README.md 仍含 @AGENT_NAME@ 占位"
    fi
    scan_secrets "$readme" "Agent $name README.md"
    scan_assets "$readme" "Agent $name README.md"
  fi
}

check_api_file() {
  local f="$1" label="apis/$(basename "$1")"
  if ! jq empty "$f" >/dev/null 2>&1; then
    fail "$label: JSON 语法错误"
    return 0
  fi
  if ! jq -e 'type == "object"' "$f" >/dev/null 2>&1; then
    fail "$label: 顶层必须是 JSON 对象"
    return 0
  fi
  local name desc url method len auth_vals declared params_in p
  name="$(jq -r '.name // empty' "$f")"
  if [ -z "$name" ]; then fail "$label: 缺少 name"; fi
  desc="$(jq -r '.description // empty' "$f")"
  if [ -z "$desc" ]; then
    fail "$label: 缺少非空 description"
  else
    len="$(jq -r '(.description // "") | length' "$f")"
    if [ "$len" -gt 1024 ]; then
      fail "$label: description 超过 1024 字符（当前 ${len}）"
    fi
  fi
  url="$(jq -r '.url // empty' "$f")"
  if [ -z "$url" ]; then fail "$label: 缺少 url"; fi
  method="$(jq -r '.method // empty' "$f")"
  if [ -z "$method" ]; then fail "$label: 缺少 method"; fi
  if ! jq -e '(.parameters // []) | all(.[]; ((.name // "") != "") and ((.type // "") != ""))' "$f" >/dev/null 2>&1; then
    fail "$label: parameters 每项必须有 name 与 type"
  fi
  if ! jq -e '(.parameters // []) | all(.[]; ((has("required") and has("default")) | not))' "$f" >/dev/null 2>&1; then
    fail "$label: parameter 不能同时出现 required 与 default"
  fi
  auth_vals="$(jq -r '(.auth // {}) | to_entries[] | .value | tostring' "$f" 2>/dev/null || true)"
  if [ -n "$auth_vals" ] && printf '%s\n' "$auth_vals" | sed 's/\$\${//g' | grep -qF '${'; then
    fail "$label: auth 值不接受单 \$ 的参数模板（\${param}），凭证请用 \$\${ENV_VAR}"
  fi
  declared="$(jq -r '.parameters[]?.name // empty' "$f" | sort -u)"
  params_in="$(sed 's/\$\${/@@KEEP@@/g' "$f" | grep -oE '\$\{[A-Za-z_][A-Za-z0-9_]*\}' | sed -E 's/^\$\{//; s/\}$//' | sort -u || true)"
  for p in $params_in; do
    if ! printf '%s\n' "$declared" | grep -qxF "$p"; then
      fail "$label: 模板参数 \${$p} 未在 parameters 声明"
    fi
  done
  check_placeholders "$f" "$label"
  scan_assets "$f" "$label"
  scan_secrets "$f" "$label"
}

CHECK_APIS=1
AGENTS=()
if [ "${#TARGETS[@]}" -gt 0 ]; then
  CHECK_APIS=0
  for t in "${TARGETS[@]}"; do
    if [ ! -f "$workspace_root/$t/agent.md" ]; then
      echo "错误: 未知 Agent: ${t}（缺少 ${t}/agent.md）" >&2
      exit 1
    fi
    AGENTS+=("$t")
  done
else
  for dir in "$workspace_root"/*/; do
    [ -d "$dir" ] || continue
    [ -f "$dir/agent.md" ] || continue
    AGENTS+=("$(basename "$dir")")
  done
fi

for name in ${AGENTS[@]+"${AGENTS[@]}"}; do
  check_agent "$name"
done

if [ "$CHECK_APIS" -eq 1 ]; then
  api_found=0
  if [ -d "$workspace_root/apis" ]; then
    for f in "$workspace_root"/apis/*.json; do
      [ -f "$f" ] || continue
      api_found=1
      check_api_file "$f"
    done
  fi
  if [ "${#AGENTS[@]}" -eq 0 ] && [ "$api_found" -eq 0 ]; then
    fail "工作区未发现 Agent（一级目录 + agent.md）或 apis/*.json"
  fi
fi

echo
if [ "$FAIL" -ne 0 ]; then
  echo "结果: 失败"
  exit 1
fi
echo "结果: 通过"
