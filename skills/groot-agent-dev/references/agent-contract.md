# Groot Agent 资产契约

本文件是 Groot 读取 Agent 资产的格式与运行期行为约束。违反会导致「文件存在但模型看不到 /
加载失败」。以 Groot 官方文档与当前版本为准。

## 1. Agent 定义 `agent.md`

```markdown
---
description: 一句话说明用途（出现在其他 Agent 的委派清单里，模型据此选择）
model: 模型名称（可选，必须是 Web 界面配置过的模型名）
agents: [可委派的 Agent 名单]   # 省略 = 可委派给所有其他 Agent；[]（或键存在但值为空）= 不委派；不需要委派时必须显式写 []
---

系统提示词正文（角色与目标 → 可用工具及何时用 → 工作步骤 → 输出格式 → 约束与失败处理）。
```

- 目录名即 Agent 名：匹配 `^[A-Za-z][A-Za-z0-9_-]{0,30}$`（最长 31 字符），不能叫 `groot`。
- 除默认 Agent `groot` 外，`description` **必填且非空**，否则启动时被跳过并记 ERROR。
- `agents` 中出现自身、`groot` 或未加载的名字时该项被忽略并记 ERROR。
- `agents` 是**唯一的委派声明**：**省略 `agents` 键 = 可委派给所有其他 Agent**；**不需要委派时必须
  显式写 `agents: []`**（写成 `agents:` 且值为空等同 `[]`）。可委派名单非空时，Groot 自动挂载
  `call_agent` 工具（含 `agent_name`/`task` 参数与可委派名单），并把委派说明（可委派名单及各自的
  description、使用时机、`task` 必须自带完整上下文的提醒）追加到系统提示词；名单为空时不挂工具、
  也不追加说明。
- **正文禁止写委派内容**：不要写 `call_agent`、`agent_name`/`task` 等调用机制，不要写可委派名单、
  按场景交给哪个 Agent 的路由说明、调用步骤、传参方式、上下文提醒或「委派要求」段落。这些都由
  Groot 根据 `agents` 自动注入，写进正文会重复、冲突，诱导模型输出错误的工具调用或正文；
  `agents: []` 时更会诱导模型调用根本不存在的 `call_agent`。
- 正文只写自身角色与职责边界、可用工具/Skill、工作步骤、输出格式、约束与结果整合规则（如不编造、
  失败如实说明、保留来源标注）；不要写其他 Agent 的调用或分工说明。
- 正文拼接顺序：`agent.md` 正文 → 调用方 system 消息 → Groot 自动追加的委派说明（仅当有可委派
  对象时）；空段落跳过。
- 不写平台通用说明、寒暄；不重复 Skill 里会展开的细节；不写「新增/相比之前」这类对比措辞。
- **`agent.md` 只在启动时读取一次**：改动 `agent.md`、`agents`、`model` 都要重启 Groot；
  运行期删除/改名不影响已加载定义。新增 Agent 目录后必须重启才可见。
- 拆多 Agent 时调用链尽量浅，只在需要隔离上下文、专用模型或独立职责时才拆；被委派方看不到历史
  上下文（Groot 自动说明，不用写进正文）。

## 2. Skill `skills/<name>/SKILL.md`

```markdown
---
name: skill-name          # 必填、非空，与目录名一致；模型枚举 Skill 的唯一来源
description: "一句话写清什么时候必须使用本 Skill"  # 常驻模型上下文，决定模型是否加载
---

操作指令：什么时候用 → 输入 → 步骤 → 输出 → 失败处理。
```

- 只扫描 `skills/` 的**一级子目录**下的 `SKILL.md`（文件名固定）；嵌套目录不会加载。
- `name`、`description` 是模型可见信息；`description` 必须写触发场景。
- `dependencies` 字段不生效，需要依赖就写进正文步骤；`context`（`inline` 默认 / `fork` /
  `fork_with_context`）、`agent`、`model` 等字段按当前 Groot 版本文档使用；正文引用相对路径时
  以加载时返回的 BaseDirectory 转绝对路径。
- 由 `limbs api-proxy gen-skills` 生成的 `SKILL.md` 带生成标记，**禁止手改**；改 API 定义后
  重新运行 `./ga gen-skills`。
- **Skill 目录每次请求实时扫描**：新增/修改/删除下一次调用即生效，不需要重启。
- Skill 只对自己所属 Agent 可见；多个 Agent 共用时用相对符号链接，不要复制多份。
- 一个 Skill 只做一件事；多步骤流程在正文写顺序。

## 3. MCP 配置 `mcp/<name>.json`

```json
{
  "name": "my-mcp",
  "type": "stdio",
  "description": "自定义 MCP 服务器",
  "isActive": true,
  "error_policy": "report",
  "command": "__MY_MCP_BIN__",
  "args": ["serve"],
  "env": {},
  "tools": [{"name": "my_tool"}]
}
```

- `isActive` **必须显式写 `true`**；省略或 `false` 时不会连接、不出现在健康检查中。
- `type` 只支持 `stdio`、`sse`、`streamable_http`。
- `stdio`：`command` 对机器相关可执行文件写 `__VAR__` 占位符（部署时渲染为绝对路径，自定义
  MCP 用如 `__MY_MCP_BIN__`，limbs 用 `__LIMBS_BIN__`；变量在 `.groot-agent.yaml` 加同名键）；
  标准系统命令可直接写绝对路径（如 `/bin/sh`，由 `args` 里的占位符传入实际参数）；也可写 PATH
  中的命令名。不能写 `~` 或相对路径。Groot 不对 `command` 做环境变量展开。`args`、`env` 的
  值支持 `${VAR}` 环境变量展开。
- `sse` / `streamable_http`（远程 MCP）：写 `baseUrl`（必填，Groot 不对它做环境变量展开，
  随环境变化时用 `__VAR__` 占位符）、`headers`（值支持 `${VAR}`，凭证由 Groot 进程环境注入）。
  不要覆盖 `Content-Type`、`Mcp-Session-Id` 等传输层必需请求头。示例见
  `templates/mcp-remote.json`。
- `tools` 省略或 `[]` = 放行该 MCP 报告的全部工具；写了只放行列出的名字（精确、区分大小写）。
- 同一 Agent 内 `name` 唯一，建议文件名与 `name` 一致；不同 MCP 工具同名时后加载覆盖先加载。
- `env` 只能引用变量名或 `__VAR__` 占位符，禁止硬编码密钥。
- 若 MCP 依赖预先存在的本地目录或外部插件（如文件输出目录、下载插件），在手册「部署步骤」写明
  创建/对齐方式，并在设计文档记录依赖来源与失败表现。
- `error_policy`：`report`（默认）工具失败返回 `error: true` 的工具结果，本轮继续；
  `abort` 失败即终止整轮。另有 `timeout_seconds`、`max_consecutive_failures`。
  错误信封：`{"type":"groot_tool_error","code":"...","message":"...","detail":"..."}`，
  `code` 如 `tool_execution_error`、`tool_timeout`、`tool_unavailable`、`tool_not_found`、
  `tool_arguments_invalid`。
- **修改 `mcp/` 下任何文件都需要重启 Groot** 才生效。

## 4. 可选：limbs api-proxy 的 API 定义 `apis/<name>.json`

> 仅当你使用 limbs 的 `api-proxy` MCP 时才需要本节。不使用 limbs 时不需要 `apis/` 与
> `gen-skills`，改用自定义 MCP（第 3 节）或手写 Skill。

```json
{
  "name": "demo_api",
  "description": "说明接口做什么、何时调用、错误语义（必填，≤1024 字符）",
  "url": "__GROOT_URL__/plugins/demo?q=${q}",
  "method": "POST",
  "auth": {"type": "bearer", "token": "$${GROOT_API_KEY}"},
  "timeout": 30,
  "maxResponseSize": 51200,
  "body": {"query": "${query}"},
  "parameters": [
    {"name": "query", "type": "string", "required": true, "description": "搜索关键词"},
    {"name": "gl", "type": "string", "default": "us", "description": "地区代码"}
  ]
}
```

- `apis/` 是全局目录（部署到 `API_DIR`），一个 API 一个 `.json`，不放进 Agent 目录或 `SKILL.md`。
- `description` 必填且 ≤1024 字符（供模型判断调用时机）；`name`、`url`、`method` 必填。
- 每个 `${param}` 必须在 `parameters` 中声明且被模板引用；`required` 与 `default` 不能同时出现；
  `url` 路径参数必须必填或有非空默认值。
- 认证一律用 `$${ENV_VAR}`（由 MCP 的 `env` 注入），`auth` 不接受 `${param}`。
- 机器相关 URL 基址用 `__VAR__` 占位符；源文件保持占位符，部署与 `gen-skills` 时渲染到目标/临时
  目录。limbs 要求渲染后的 `url` 是绝对 http(s) 地址。
- 改完 API 定义后：`./ga gen-skills <agent> [api_name...]` 重新生成 Skill（生成物禁止手改），
  `./ga deploy ... apis` 同步到 `API_DIR`，重启 Groot（api-proxy 启动时读取；`--api-dir` 只扫描
  第一层 `.json`）。
- 生成物 Skill 名 = API 名小写 + `_`→`-`；改名后要手工删除旧的 Skill 目录。
- 响应正文默认按 `maxResponseSize` 截断（默认 50KB 级别），截断后 JSON 不再合法；需要完整响应时
  调大或让接口分页/裁剪字段。
- `API_DIR` 是全局共享目录：api-proxy 启动时校验目录内**所有** API 定义引用的凭证变量，任一为空
  整个 api-proxy 起不来。指向该目录的 MCP `env` 要带上这些变量。

## 5. 运行期接口（验证用）

- `GET /web/health`：免认证，报告默认 Agent `groot` 的 LLM / MCP / Skills 状态，排查 MCP 是否
  连上的第一入口。
- `GET /web/agents`、`/web/tools`、`/web/skills`：需要 Web 登录 Cookie；`/web/tools`、
  `/web/skills` 用请求头 `X-Agent-Name: <agent>` 指定 Agent（默认 `groot`）。
- `POST /chat/completions`：OpenAI 兼容，路径**不带 `/v1`**；需要
  `Authorization: Bearer <API Key>`，请求体用 `user`、`messages`、`agent_name`、`session_id`。
