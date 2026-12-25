# MCP 配置手册

MCP 是 Groot 的通用能力：任意 `stdio` / `sse` / `streamable_http` 类型的 MCP 都可以配置给
Agent。**使用 MCP 不要求安装 limbs**；limbs 只是可选的现成实现（见文末「可选：limbs MCP」）。

## 流程总览

1. 确定给哪个 Agent 用（`<agent>/mcp/<mcp-name>.json`）。
2. 写 JSON，机器相关/随本机变化的值只写 `__VAR__` 占位符；**变量名由你的 MCP 配置自己决定**
   （该 MCP 需要什么参数就起什么占位符名，没有预设清单）。
3. 每个用到的占位符都在 `.groot-agent.yaml` 加同名 `KEY: VALUE`（新变量不需要改脚本）。
4. `./ga deploy <agent>`；涉及 `apis/` 时加 `apis`（仅 limbs api-proxy 场景）。
5. 重启 Groot（MCP 配置不热加载）。
6. 用 `./ga smoke <agent>` 与 `/web/tools` 核对工具清单。

## 谁来判定哪些值要写成变量（AI 负责）

用户通常只提供 MCP 的位置（可执行文件、包/仓库、远端地址）和使用文档，**不会逐项指出哪个参数要
配置、哪个要保密**。读文档、`--help`、示例配置或源码后，由你自行判定并在设计文档/手册中说明：

| 值的性质 | 处理方式 |
|----------|----------|
| 本机可执行文件/目录/配置文件路径、随机器变化的地址或端口 | 写成 `__VAR__` 占位符，并在 `.groot-agent.yaml` 加同名 `KEY: VALUE` |
| API Key、token、密码等凭证 | 资产中只能写占位符：`command` 用 `__VAR__`（经 `.groot-agent.yaml` 渲染）；`args`/`env`/`headers` 可用 `__VAR__` 或 `${ENV}`（由 Groot 进程环境注入）。**绝不写真实值** |
| 协议常量、子命令名、固定 flag、固定超时、非敏感的固定参数 | 直接写在 `mcp/*.json`，不必抽成变量 |

- 判定完把需要在 `.groot-agent.yaml` 填的变量名、含义、获取方式告诉用户（只写变量名与获取途径，不写值），
  并同步到 `<agent>/README.md` 第 4 节；手册只列本 Agent 资产实际引用的占位符。
- 不要问用户“哪些字段是保密的”；这是技能/AI 的职责。表里拿不准时按“随本机变化/需要保密”处理成变量。
- `./ga check` 会辅助拦截机器路径与常见密钥特征；遗漏的变量仍会由部署预检兜底。

## 文件位置与公共字段

```text
<agent>/mcp/<mcp-name>.json    # 一个 MCP 一个文件
```

```json
{
  "name": "unique-name",
  "type": "stdio",
  "description": "展示用描述",
  "isActive": true,
  "tools": [{"name": "tool-a"}],
  "error_policy": "report"
}
```

- `isActive` **必须显式写 `true`**；省略即禁用。
- `type` 只支持 `stdio`、`sse`、`streamable_http`。
- 同一 Agent 内 `name` 唯一，建议文件名与 `name` 一致。
- `tools` 省略或 `[]` = 放行该 MCP 报告的全部工具；写了只放行列出的名字（精确、区分大小写）。
- `error_policy`：`report`（默认）失败返回 `error: true` 的工具结果，本轮继续；`abort` 失败终止整轮。
  可选 `timeout_seconds`、`max_consecutive_failures`。
- 多个 Agent 复用同一 MCP 配置时使用相对符号链接，不复制多份。
- 新 MCP 涉及新的外部依赖、凭证或权限时，先在设计文档说明来源、最小权限范围与失败表现。

## 通用 MCP 模板（任意实现）

模板位于技能目录 `templates/mcp-generic.json`。复制到 `<agent>/mcp/<name>.json`：

```json
{
  "name": "my-mcp",
  "type": "stdio",
  "description": "自定义 MCP 服务器",
  "isActive": true,
  "error_policy": "report",
  "command": "__MCP_COMMAND__",
  "args": []
}
```

- 把 `name` 改成你的 MCP 名，把 `__MCP_COMMAND__` 改成自己的变量名（如 `__MY_MCP_BIN__`），
  在 `.groot-agent.yaml` 里写 `MY_MCP_BIN: "/absolute/path/to/your-mcp"`；`args` 按该 MCP 参数填写。
- `stdio` 的 `command`：机器相关可执行文件必须用 `__UPPER_SNAKE__` 占位符（仓库里不能写机器
  路径）；标准系统命令可直接写绝对路径（如 `/bin/sh`，实际参数放 `args` 并用占位符，如
  `"args": ["-c", "exec \"__MY_MCP_BIN__\" --serve"]`）；也可写 PATH 中的命令名。不能写 `~`
  或相对路径。`args`、`env`、`headers` 的值支持 `${VAR}` 运行期环境变量展开。
- 不需要 `apis/`、`gen-skills`、`LIMBS_BIN`。

## 远程 MCP（sse / streamable_http）

模板位于 `templates/mcp-remote.json`：

```json
{
  "name": "remote-tools",
  "type": "streamable_http",
  "description": "远程 MCP 服务",
  "isActive": true,
  "error_policy": "report",
  "baseUrl": "__REMOTE_MCP_URL__",
  "headers": {
    "Authorization": "Bearer ${REMOTE_MCP_TOKEN}"
  }
}
```

- 远程类型用 `baseUrl`（不是 `url`），必填；Groot 不对 `baseUrl` 做环境变量展开，随机器或环境
  变化时用 `__VAR__` 占位符（在 `.groot-agent.yaml` 定义同名变量）。
- `headers` 的值支持 `${VAR}`，令牌由 Groot 进程环境提供，**不写进仓库**；`$${VAR}` 是
  limbs api-proxy 的写法，不要混用。
- 不要覆盖 `Content-Type`、`Mcp-Session-Id`、`Mcp-Protocol-Version` 等传输层必需头。
- `./ga check` 会校验远程 MCP 的 `baseUrl` 非空。

## 占位符与变量

| 写法 | 谁替换 | 用途 |
|------|--------|------|
| `__MY_MCP_BIN__`、`__LIMBS_BIN__` 等 `__UPPER_SNAKE__` | `deploy.sh`（部署时） | 机器路径与凭证注入；变量在 `.groot-agent.yaml` 同名键 |
| `${SOME_ENV}` | Groot 运行期展开 | 只用于 `args`、`env`、`headers` 的值 |
| `$${SOME_ENV}` | limbs 自己（每次调用） | 只出现在 `apis/*.json` 的 `auth`/模板里（仅 limbs） |

新增路径变量示例：

```yaml
# .groot-agent.yaml
MY_MCP_BIN: "/absolute/path/to/your-mcp"
```

```json
"command": "__MY_MCP_BIN__",
"args": ["--config", "/absolute/path/to/config.json"]
```

不需要改脚本：部署渲染是通用的。变量未定义或为空时部署在预检阶段中止。
Groot 对 stdio 的 `command` 不做环境变量展开：机器相关可执行文件必须用 `__VAR__` 占位符渲染，
标准系统命令（如 `/bin/sh`）可直接写绝对路径。

---

## 可选：limbs MCP

[limbs](https://gitee.com/moss81/limbs.git)（`make build` 产出 `dist/limbs`）提供四个现成的 MCP：
`api-proxy`、`cmd-exec`、`file-system`、`web-fetch`。**仅当你使用 limbs 时才需要**
`.groot-agent.yaml` 的 `LIMBS_BIN`（以及 `api-proxy` 需要的 `API_DIR`、`cmd-exec` 需要的
`CMD_ALLOWED_DIRS`）。模板位于技能目录：`templates/mcp-api-proxy.json`、`templates/mcp-cmd-exec.json`、
`templates/mcp-file-system.json`、`templates/mcp-web-fetch.json`。

### api-proxy

```json
{
  "name": "api-proxy",
  "type": "stdio",
  "description": "HTTP API 代理 MCP（api-proxy）",
  "isActive": true,
  "error_policy": "report",
  "command": "__LIMBS_BIN__",
  "args": ["api-proxy", "--api-dir", "__API_DIR__"],
  "env": {"GROOT_API_KEY": "__GROOT_API_KEY__"}
}
```

配套动作（仅在使用 limbs api-proxy 时）：

1. 在 `apis/` 新增 API 定义（见 `agent-contract.md` 第 4 节），格式是 limbs api-proxy 的格式。
2. `./ga gen-skills <agent> <api_name...>`：调用 `$LIMBS_BIN api-proxy gen-skills` 生成 Skill
   （需要 `LIMBS_BIN` 可执行）。
3. `./ga deploy <agent> apis` 同步 `apis/` 到 `API_DIR` 并渲染。
4. 重启 Groot。

`env` 里只保留你实际使用的 API 定义引用的凭证变量（示例里的 `GROOT_API_KEY` 是常见项）：

> **共享 `API_DIR` 的凭证要求**：api-proxy 启动时校验目录内**所有** API 定义引用的 `$${VAR}`。
> 只要有一个为空，整个 api-proxy 起不来，该 Agent 的全部 API 工具一起不可用。所以指向同一
> `API_DIR` 的 MCP `env` 要带上这些变量（值可用 `__VAR__` 或 `${VAR}`）。

### cmd-exec

```json
{
  "name": "cmd-exec",
  "type": "stdio",
  "description": "命令执行 MCP（cmd-exec）",
  "isActive": true,
  "error_policy": "report",
  "command": "__LIMBS_BIN__",
  "args": ["cmd-exec", "--allowed-dirs", "__CMD_ALLOWED_DIRS__", "--allowed-cmds", "git,python3"]
}
```

`CMD_ALLOWED_DIRS` 中的每一项必须位于工作区内，否则 `deploy.sh` 报错中止；`--allowed-cmds`
只放当前任务确实需要的命令。

### file-system

```json
{
  "name": "file-system",
  "type": "stdio",
  "description": "文件系统 MCP（file-system）",
  "isActive": true,
  "error_policy": "report",
  "command": "__LIMBS_BIN__",
  "args": ["file-system", "--allowed-dirs", "__FS_ALLOWED_DIRS__"]
}
```

`--allowed-dirs` 必须是最小必要范围的绝对路径，禁止随手写 `/`；`FS_ALLOWED_DIRS` 是自定义
变量（在 `.groot-agent.yaml` 添加）。

### web-fetch

```json
{
  "name": "web-fetch",
  "type": "stdio",
  "description": "网页正文抓取 MCP（web-fetch）",
  "isActive": true,
  "error_policy": "report",
  "command": "__LIMBS_BIN__",
  "args": ["web-fetch", "--timeout", "15", "--cache-ttl", "300", "--page-chars", "12000"]
}
```

`web-fetch` 默认拦截内网地址；需要读内网文档站时显式加 `--allow-private` 并在设计文档说明理由。

## 验证清单

- [ ] `./ga check <agent>` 通过（JSON 合法、顶层为对象、`isActive` 为 `true`、stdio `command` 合规、
  远程 MCP 有 `baseUrl`）。
- [ ] `./ga deploy <agent> [apis]` 预检通过；目标目录里的占位符已全部渲染。
- [ ] 重启 Groot 后 `/web/health` 中该 MCP 无 `error` 且 `tools_count` 符合预期。
- [ ] `/web/tools`（Cookie + `X-Agent-Name`）能看到预期工具。
- [ ] `./ga smoke <agent>` 通过；有 Key 时做一次真实对话确认工具被正确调用。
