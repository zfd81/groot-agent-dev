# 新增 MCP 与 api-proxy 定义操作手册

## 流程总览

1. 确定给哪个 Agent 用（`<agent>/mcp/<mcp-name>.json`）。
2. 写 JSON，机器路径只写 `__VAR__` 占位符。
3. 需要新变量时在 `gagents.yaml` 与 `gagents.yaml.example` 加同名键。
4. `./ga deploy <agent>`；涉及 `apis/` 时加 `apis`。
5. 重启 Groot（MCP 配置不热加载）。
6. 用 `./ga smoke <agent>` 与 `/web/tools` 核对工具清单。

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
- 同一 Agent 内 `name` 唯一，建议文件名与 `name` 一致。
- `tools` 省略或 `[]` = 放行该 MCP 报告的全部工具；写了只放行列出的名字（精确、区分大小写）。
- `error_policy`：`report`（默认）失败返回 `error: true` 的工具结果，本轮继续；`abort` 失败终止整轮。
  可选 `timeout_seconds`、`max_consecutive_failures`。
- 多个 Agent 复用同一 MCP 配置时使用相对符号链接，不复制多份。
- 新 MCP 涉及新的外部依赖、凭证或权限时，先在设计文档说明来源、最小权限范围与失败表现。

## 占位符与变量

| 写法 | 谁替换 | 用途 |
|------|--------|------|
| `__LIMBS_BIN__` 等 `__UPPER_SNAKE__` | `deploy.sh`（部署时） | 机器路径与凭证注入 |
| `${SOME_ENV}` | Groot 运行期展开 | 只用于 `args`、`env`、`headers` 的值 |
| `$${SOME_ENV}` | limbs 自己（每次调用） | 只出现在 `apis/*.json` 的 `auth`/模板里 |

新增路径变量（以 file-system 为例）：

```yaml
# gagents.yaml 与 gagents.yaml.example 各加一行
FS_ALLOWED_DIRS: "/path/to/workspace,/path/to/workspace/docs"
```

```json
"args": ["file-system", "--allowed-dirs", "__FS_ALLOWED_DIRS__"]
```

不需要改脚本：部署渲染是通用的。变量未定义或为空时部署在预检阶段中止。
Groot 对 stdio 的 `command` 不做环境变量展开，所以可执行文件路径必须用 `__LIMBS_BIN__` 渲染。

## 四种 limbs MCP 模板

模板也位于技能目录 `templates/mcp-*.json`。复制到 `<agent>/mcp/<name>.json` 后按需修改。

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

配套动作：

1. 在 `apis/` 新增 API 定义（见 `agent-contract.md` 第 4 节）。
2. `./ga gen-skills <agent> <api_name...>` 生成 Skill。
3. `./ga deploy <agent> apis` 同步 `apis/` 到 `API_DIR` 并渲染。
4. 重启 Groot。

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

`--allowed-dirs` 必须是最小必要范围的绝对路径，禁止随手写 `/`。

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

- [ ] `./ga check <agent>` 通过（JSON 合法、`isActive` 为 `true`、`command` 为占位符）。
- [ ] `./ga deploy <agent> [apis]` 预检通过；目标目录里的占位符已全部渲染。
- [ ] 重启 Groot 后 `/web/health` 中该 MCP 无 `error` 且 `tools_count` 符合预期。
- [ ] `/web/tools`（Cookie + `X-Agent-Name`）能看到预期工具。
- [ ] `./ga smoke <agent>` 通过；有 Key 时做一次真实对话确认工具被正确调用。
