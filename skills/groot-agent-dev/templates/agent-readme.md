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
| MCP 可执行文件 / 服务 | 本 Agent 的 `mcp/*.json` 需要什么可执行文件、参数或远端地址 | 按对应 MCP 的文档/仓库安装；TODO |
| 外部账号 / 密钥 | 需要哪些 Key、去哪申请 | TODO |
| 模型 | 支持工具调用的对话模型（`agent.md` 未指定 `model` 时用平台默认） | Groot Web 界面配置 |
| Python 插件 | 是否需要 `/plugins/<name>`（按实际依赖填写） | 插件自己的 README |

## 3. 包含的资产

| 类型 | 名称 | 说明 |
|------|------|------|
| Skill | TODO | 手写编排 / 由 gen-skills 生成（注明不要手改） |
| MCP | TODO | `mcp/<name>.json`，说明指向的可执行文件与参数 |
| 全局 API（可选） | TODO | `apis/<name>.json`，经 `./ga deploy @AGENT_NAME@ apis` 部署到配置的 API 目录 |

## 4. 配置

所有配置写在工作区根唯一的本机文件 `.groot-agent.yaml` 里（已 git 忽略，不要提交；由技能 `init.sh` 生成）。

| 变量 | 含义 | 怎么获取 | 必填 |
|------|------|----------|------|
| `GROOT_HOME` | 本机 Groot 工作目录 | 你的 Groot 实例 home，如 `~/.groot` | 是 |
| `GROOT_URL` | 本机 Groot 访问地址 | 如 `http://localhost:8080` | 是 |
| `GROOT_API_KEY` | 调 `/chat/completions`、`/models` 的 Key | Groot Web 界面「设置 → API Keys」创建 | 是 |
| `TODO_VAR` | 资产里 `__TODO_VAR__` 占位符对应的值（一行一个） | 按使用该占位符的 MCP / 资产要求填写 | 该占位符被使用时是 |

变量表不是固定清单：本 Agent 的 `mcp/*.json`、`agent.md`、`skills/`、`apis/` 里实际出现哪些
`__VAR__` 占位符，就在这里逐行列出同名变量；未引用的变量不要列。

> **凭证只填本机 `.groot-agent.yaml`，不要写进仓库任何文件、日志或对话记录。** 本文档只出现变量名与 `<your-xxx-key>` 占位符。

## 5. 部署步骤

在工作区根目录执行，按顺序：

```bash
# 1) 准备本机配置 .groot-agent.yaml（工作区未初始化时先运行技能的 init.sh）
#    确认 GROOT_HOME / GROOT_URL / GROOT_API_KEY；按第 4 节补齐本 Agent 资产引用的 __VAR__ 变量
#    该文件是本机文件（已 git 忽略），不要把真实值写进仓库、日志或手册

# 2) 静态校验（无凭证，先拦住格式/占位符/手册问题）
./ga check @AGENT_NAME@

# 3) 若本 Agent 使用 apis/*.json 且改动过 API 定义：先重新生成 api-proxy Skill
# ./ga gen-skills @AGENT_NAME@ <api_name...>

# 4) 部署预演：确认占位符都能渲染、同步清单符合预期
./ga deploy --dry-run @AGENT_NAME@

# 5) 正式部署
./ga deploy @AGENT_NAME@
# 使用 apis/*.json 时把 apis 一起部署：
# ./ga deploy @AGENT_NAME@ apis
```

每一步的预期结果：

- 第 2 步输出 `结果: 通过`，无 `[FAIL]`。
- 第 4 步不写文件；输出 `[dry-run] 将部署 Agent` 与 rsync 预览清单，`README.md` 不在清单里。
- 第 5 步输出 `已部署 Agent: @AGENT_NAME@`（涉及 apis 时还有 `已同步 apis -> ...`），并打印生效方式提示。
- 部署目标只有 `agent.md`、`mcp/`、`skills/` 等资产；本手册 `@AGENT_NAME@/README.md` 是仓库侧文档，不随部署发布。

### 重启 Groot（部署后必须执行）

`agent.md` 与 `mcp/` 只在 Groot 启动时读取，部署后需要重启；`skills/` 下一次请求即生效，无需重启。
本技能的脚本不会自动重启 Groot。重启前先确认没有正在进行的会话，任选一种方式：

```bash
# 方式 A（推荐）：打开 $GROOT_URL/ui/ 登录 Web 界面 → 设置 → 集群管理 → 重启
# 方式 B：命令行重启本机监督模式实例
groot -p 8080 status                    # 查看状态与工作进程 PID
kill -TERM <监督进程 PID>               # 工作进程的父进程即监督进程；等待旧进程退出
# 按平时的启动方式重新启动 Groot，例如：
groot
# 等健康检查恢复（另开终端或后台启动后执行）
until curl -s "$GROOT_URL/web/health" | jq -e '.status == "healthy"' >/dev/null; do sleep 1; done
curl -s "$GROOT_URL/web/health" | jq '.status'
```

部署后若需重新确认：`eval "$(./ga env)"` 后查看 `$GROOT_URL/web/health`，再按第 6 节做冒烟与真实对话。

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
| 部署报 `未定义的配置变量: XXX` 或 `配置变量为空: XXX` | `.groot-agent.yaml` 没填该变量 | 按第 4 节补齐后重新部署 |
| `/web/health` 的 MCP `tools_count: 0` 且带 `error` | MCP 的 `command` 渲染路径不对、不可执行，或该 MCP 依赖的配置变量/共享目录凭证缺失 | 按 MCP 的报错修正路径或补齐变量后重启 Groot |
| 调用返回 401 | `GROOT_API_KEY` 无效或过期 | 在 Web 界面重新创建 Key，更新 `.groot-agent.yaml` |
| 回答没有按 Skill 步骤 | Skill 未加载或被调用方 system 消息覆盖 | 用 `/web/skills` 核对清单，重启 Groot 后重试 |
