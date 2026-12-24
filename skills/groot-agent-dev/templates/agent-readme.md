# @AGENT_NAME@ — 使用手册

把这份 Agent 从仓库部署到本机 Groot，读这一份文件就够了：要准备什么、要配哪些变量、怎么部署、怎么确认装好了。

## 1. 这是什么 / 什么时候用

一句话说明 `@AGENT_NAME@` 做什么、输出什么。

适合交给它的问题：

- 典型问题示例 1
- 典型问题示例 2

不属于它的范围：……（问这些它会如实说明做不到）。

## 2. 前置依赖

| 依赖 | 要求 | 获取方式 |
|------|------|----------|
| Groot | 本地实例可启动、`/web/health` 可访问 | <https://gitee.com/moss81/groot.git> |
| 自定义 MCP | 若使用自己的 MCP：可执行文件/服务地址及需要的配置 | TODO（或在下方配置表列变量名） |
| limbs（可选） | 仅使用 limbs 提供的 MCP（api-proxy / cmd-exec / file-system / web-fetch）时需要 | <https://gitee.com/moss81/limbs.git>，`make build` 产出 `dist/limbs` |
| 外部账号 / 密钥 | 需要哪些 Key、去哪申请 | TODO |
| 模型 | 支持工具调用的对话模型（`agent.md` 未指定 `model` 时用平台默认） | Groot Web 界面配置 |
| Python 插件 | 是否需要 `/plugins/<name>`（如 web-search） | 插件自己的 README |

## 3. 包含的资产

| 类型 | 名称 | 说明 |
|------|------|------|
| Skill | TODO | 手写编排 / 由 gen-skills 生成（注明不要手改） |
| MCP | TODO | `mcp/<name>.json`，说明指向的可执行文件与参数 |
| 全局 API（可选，仅 limbs api-proxy） | TODO | `apis/<name>.json`，部署到 `API_DIR`，不放在本 Agent 目录里 |

## 4. 配置

所有配置写在本机 `gagents.yaml`（由 `gagents.yaml.example` 复制，已 git 忽略）。

| 变量 | 含义 | 怎么获取 | 必填 |
|------|------|----------|------|
| `GROOT_HOME` | 本机 Groot 工作目录 | 你的 Groot 实例 home，如 `~/.groot` | 是 |
| `GROOT_URL` | 本机 Groot 访问地址 | 如 `http://localhost:8080` | 是 |
| `GROOT_API_KEY` | 调 `/chat/completions`、`/models` 的 Key | Groot Web 界面「设置 → API Keys」创建 | 是 |
| `TODO_MCP_VAR` | 自定义 MCP 的变量（如 `MY_MCP_BIN`：可执行文件绝对路径） | 按你的 MCP 填写 | 使用该 MCP 时是 |
| `LIMBS_BIN` | limbs 可执行文件绝对路径（可选） | 仅使用 limbs MCP 时：从 limbs 仓库构建后取绝对路径 | 否（使用 limbs 时是） |
| `API_DIR` | api-proxy 的 API 定义目录（可选） | 默认 `$GROOT_HOME/api` | 否（使用 api-proxy 时是） |
| `CMD_ALLOWED_DIRS` | cmd-exec 允许访问的目录（可选） | 本工作区目录，必须在工作区内 | 否（使用 cmd-exec 时是） |

> **凭证只填本机 `gagents.yaml`，不要写进仓库任何文件、日志或对话记录。** 本文档只出现变量名与 `<your-xxx-key>` 占位符。

## 5. 部署步骤

在工作区根目录执行，按顺序：

```bash
# 1) 准备本机配置（已存在则跳过）
cp gagents.yaml.example gagents.yaml
# 编辑 gagents.yaml，按第 4 节填好变量

# 2) 预览：确认占位符都能渲染
./ga deploy --dry-run @AGENT_NAME@

# 3) 部署（依赖 apis/ 时一起部署）
./ga deploy @AGENT_NAME@ apis
```

预期输出：`已部署 Agent: @AGENT_NAME@`（与 `已同步 apis -> ...`，若涉及 apis），并列出生效方式提示。仓库侧的 `@AGENT_NAME@/README.md` 不随部署发布。

接着**重启 Groot**（`agent.md` 与 `mcp/` 只在启动时读取）。重启前确认没有正在进行的会话。

若修改了 `apis/*.json`，需重新生成 Skill：

```bash
./ga gen-skills @AGENT_NAME@ <api_name...>
```

## 6. 验证

**① 静态校验（无凭证）**

```bash
./ga check @AGENT_NAME@
```

成功：`结果: 通过`。

**② 健康检查（免认证）**

```bash
eval "$(./ga env)"
curl -s "$GROOT_URL/web/health" | jq '.checks.mcp_servers'
```

成功：相关 MCP 条目没有 `error` 字段，`tools_count` 与预期一致。

**③ 冒烟（需要 API Key；核对工具/Skill 清单需要 Web 登录 Cookie）**

```bash
./ga smoke @AGENT_NAME@
```

成功：`结果: 通过`。缺少 `GROOT_API_KEY` 或 `GROOT_SESSION` 时对应层会标注跳过——跳过不等于通过。

**④ 一次真实对话**

```bash
curl -s "$GROOT_URL/chat/completions" \
  -H "Authorization: Bearer <your-groot-api-key>" \
  -H "Content-Type: application/json" \
  -d '{"user":"manual-verify","agent_name":"@AGENT_NAME@","messages":[{"role":"user","content":"……"}]}' | jq -r '.choices[0].message.content'
```

成功：输出符合第 1 节描述的预期结果。

## 7. 生效方式与常见故障

| 改动 | 生效方式 |
|------|----------|
| `agent.md`、`mcp/*.json` | 重启 Groot |
| `apis/*.json` | 重启 Groot（api-proxy 启动时读取） |
| `skills/` | 下一次请求即生效，无需重启 |

常见故障：

| 现象 | 原因 | 处理 |
|------|------|------|
| 部署报 `未定义的配置变量: XXX` 或 `配置变量为空: XXX` | `gagents.yaml` 没填该变量 | 按第 4 节补齐后重新部署 |
| `/web/health` 的 MCP `tools_count: 0` 且带 `error` | MCP 的 `command` 渲染路径不对或不可执行；使用 limbs api-proxy 时还可能是 `API_DIR` 下其他 API 的凭证缺失 | 修正路径/补齐凭证后重启 Groot |
| 调用返回 401 | `GROOT_API_KEY` 无效或过期 | 在 Web 界面重新创建 Key，更新 `gagents.yaml` |
| 回答没有按 Skill 步骤 | Skill 未加载或被调用方 system 消息覆盖 | 用 `/web/skills` 核对清单，重启 Groot 后重试 |
