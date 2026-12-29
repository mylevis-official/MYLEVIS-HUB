# 接入与使用 MyLevis Hub

本指南与 Skill 1.2.5 配套。Skill 的查询流程要求 Hub 提供免费的 `get_account` 和 `search_tools`；提供 `mylevis-hub-doc` 的版本还会返回本指南、GitHub 和 ZIP 下载入口。支持费用回执的新版 Hub 另提供免费的 `get_usage`。文档与 Skill 已公开不代表你连接的服务器已更新；缺少工具时先刷新客户端工具列表，仍未出现则核对服务端版本，不通过业务调用试探。

[GitHub 仓库](https://github.com/mylevis-official/MYLEVIS-HUB) · [Skill 源码](https://github.com/mylevis-official/MYLEVIS-HUB/tree/main/skills/mylevis-hub) · [官网接入说明](https://mylevis.com/docs/mcp-hub/) · [套餐与积分](https://mylevis.com/pricing/)

查公开工具无需提供密钥。通用 Skill 和 WorkBuddy 连接器均内置轻量目录 `references/agent-help.json` 和参数文件 `references/tools/`。Agent 搜索工具名或用途后，按目录给出的文件名和行号读取对应参数。请保留整个技能文件夹。索引缺失、查不到目标或需要更新资料时，可以在允许联网的情况下查阅[官网工具索引](https://mylevis.com/agent-help.json)。官网不可用时，已安装的目录仍可离线查阅，已连接的 Hub 也能独立检索。

安装后可在新对话中验证 “使用 mylevis-hub，只查内置索引，不联网、不调用 Hub。请给出 FastMoss 的 product_review_list 单页上限和卖家精灵的 asin_list 批量上限，列出来源文件和字段。” 若能识别 Skill 却读不到索引，检查是否保留了整个 `references` 子目录，并确认客户端有本地文件读取权限。默认值、示例和单页实际返回量都不能证明上限。实际报价和执行时，以当前 Hub 免费检索返回的工具范围、参数和单价为准。

付费前先明确对象、市场、时间、所需字段和预算。筛选达人时，先用列表排除不符合条件的人选，仅为可能入选且缺少必要证据的人补查。可按相同口径补齐缺项时，在授权和预算内继续。没有新依据就停止该项，说明限制并处理其余任务。保留有效零值，不从覆盖不足的空列表推断没有记录。遇到超时，先用原调用编号核对回执。已结算积分、待结算笔数和预占金额分开看。

## 连接 MCP

1. 登录 [MyLevis 账号中心](https://mylevis.com/account/?tab=mcp)，取得账号中心提供的远程 MCP 配置。创建密钥时，可选择“搜索工具”或“指定 MCP 服务”范围；密钥只在创建时完整展示一次，遗失时撤销旧密钥并重建。
2. 在支持远程 MCP（Streamable HTTP）的客户端添加该服务。支持 OAuth 的入口按客户端授权流程登录 MyLevis 并选择密钥范围；使用个人密钥时，通过客户端的私密凭据配置发送 `Authorization: Bearer <个人密钥>`。不要把 `https://mylevis.com/mcp/` 产品页当作 MCP 地址。
3. 测试连接并刷新工具列表。若有 `mylevis-hub-doc`，免费调用它，下载并阅读返回的指南。Agent 可使用自身的 HTTP、浏览或文件下载能力；MCP 连接本身不保证客户端会自动调用文档工具。

[通用 JSON 配置模板](https://github.com/mylevis-official/MYLEVIS-HUB/blob/main/config/mylevis-hub.example.json)只包含占位符。不同客户端的配置结构与认证能力以其当前版本为准；请使用账号中心给出的配置，不在 Skill、Git 或公开截图中保存真实密钥。

Codex CLI、桌面和 IDE 可在 MCP 配置中引用启动环境里的密钥：

```toml
[mcp_servers.mylevis_hub]
url = "<从账号中心复制的不含凭据的 MCP 地址>"
bearer_token_env_var = "MYLEVIS_MCP_KEY"
```

在启动 Codex 的环境中设置 `MYLEVIS_MCP_KEY`，再重启或重连 MCP。账号中心复制的地址若带 `?key=...`，将密钥放入该环境变量，配置 URL 只保留不含凭据的地址。OAuth 接入沿用客户端的原生授权流程，无需另存一份密钥。

## 安装 Skill（可选）

阅读指南后，Agent 可以在当前对话直接按流程使用 Hub。安装 Skill 用于让支持 Agent Skills 的客户端在后续任务中发现并加载流程；阅读指南不等于已经安装 Skill。

支持从 GitHub 安装 Skill 的客户端可使用：

```text
仓库：mylevis-official/MYLEVIS-HUB
目录：skills/mylevis-hub
```

例如对 Codex 说：

```text
请从 https://github.com/mylevis-official/MYLEVIS-HUB/tree/main/skills/mylevis-hub
安装 mylevis-hub Skill 到当前项目，保留已有本地修改。暂不调用业务工具。
```

对应版本发布后，也可下载 [Skill 1.2.5 ZIP](https://oss-ai-market.oss-cn-shenzhen.aliyuncs.com/mylevis-prod/mcp-hub/skills/1.2.5/mylevis-hub.zip)，核对 SHA-256 后解压：

```text
7e166be980fce5df6248a43a9ce0e7564ffee7d2ddcb93bf61e14af02f9fda5e
```

通用 ZIP 中的 `mylevis-hub/` 包含 `SKILL.md`、`references/agent-help.json`、`references/tools/` 和 `agents/openai.yaml`，与本仓库对应版本一致，不含连接凭据。Codex 单项目安装时，将整个 `mylevis-hub` 文件夹放到目标项目的 `.agents/skills/`。当前用户安装可用 `~/.agents/skills/`。其他客户端使用其自己的 Skill 目录，`agents/openai.yaml` 是可选的 Codex 展示信息。

在 Skill 列表查找 `mylevis-hub`，或新建对话显式输入 `$mylevis-hub`。客户端通常会检测文件变化；未出现时重启客户端。不要在多个扫描目录重复安装同名 Skill。

## WorkBuddy

### 已连接 Hub：只补装 Skill

保留已有 MCP 连接和密钥，无需重新创建密钥。把下面这段不含密钥的指令发给 WorkBuddy：

```text
我已经连接 MYLEVIS HUB。请调用已连接服务的 mylevis-hub-doc，读取官方指南并下载官方 mylevis-hub Skill ZIP，核对指南中的 SHA-256 后将完整技能目录安装到 WorkBuddy 可识别的位置。保留现有 MCP 配置、密钥及 Skill 本地修改，不创建第二份同名 Skill，不让我重新提供密钥。安装后确认 WorkBuddy 已识别 mylevis-hub，能搜索 references/agent-help.json 并从 references/tools/ 读取对应参数。连接验证只调用免费的 get_account，不执行业务工具。如当前权限或工具不能完成安装，请说明具体缺口和已完成内容。
```

也可下载上方固定版本 ZIP，在 WorkBuddy 的技能页面选择「添加技能 → 上传技能」导入原 ZIP，无需先解压。新版客户端可能将入口统一放在「发现 → 插件」中，以实际页面为准。导入后在「已安装」查找 `mylevis-hub`，再新建任务验证。已有同名 Skill 时先核对本地修改，再使用客户端的更新入口，避免重复安装。

Agent 代装依赖 WorkBuddy 当前提供的文件权限和 Skill 识别能力，不能只凭“已下载”判断安装完成。无法自动安装时使用原生 ZIP 导入；不要为了补装 Skill 重配已有 MCP。

通过文件目录补装时，将包含 `SKILL.md` 的 `mylevis-hub` 文件夹放到 `~/.workbuddy/skills/`；Windows 对应 `%USERPROFILE%\.workbuddy\skills\mylevis-hub\SKILL.md`。保留已有本地修改，重启 WorkBuddy 后在「已安装」检查，再从 Skill 的「去试试」发起新任务。这条目录安装与识别路径已在 WorkBuddy 5.12.3 验证；不要写入客户端托管的插件缓存目录。

### 首次接入

在 WorkBuddy 插件市场找到官方 MYLEVIS HUB，按客户端提示登录 MyLevis 并授权。旧版 1.0.1 只提供 MCP。连接器包需经过平台更新和审核，请在本机核对已安装的 Skill 及其版本。

安装后确认技能列表中实际出现 `mylevis-hub`。市场仍为旧版或未提供 Skill 时，保留已有授权，按上方「只补装 Skill」完成安装。

市场入口尚不可用时，按本指南「连接 MCP」使用账号中心提供的远程配置，再导入 Skill ZIP。手动配置类型为 `streamableHttp`，个人密钥保存在连接器的私密凭据配置中，通过 `Authorization: Bearer <个人密钥>` 发送，不必把密钥粘贴到对话。

### 验证与迁移

先按本指南开头的离线示例验证内置目录。WorkBuddy 无交互运行时若提示无法读取文件，请在客户端允许对该 Skill 的 `references` 目录进行只读搜索和读取。无需授予命令执行权限。只下载或识别了 Skill 仍可能缺少文件读取权限。

新任务中请求「使用 mylevis-hub，查询当前账号范围与可用积分，再比较工具和实时单价，暂不执行业务」。确认 Skill 已加载，且只出现免费查询；不能仅凭模型声称“已安装”验收。

已有自定义 MCP 的用户可继续使用。自愿改用官方连接器时，先确认新连接可用，再停用重复的旧连接和手动安装 Skill；保留需要的本地修改，不撤销其他客户端仍在使用的密钥。

## 免费验证与询价

| 工具 | 用途与费用 |
| --- | --- |
| `mylevis-hub-doc` | 免费返回官方文档、GitHub Skill 和 ZIP 链接，由客户端自行下载 |
| `get_account` | 免费查询当前凭据范围、会员状态、Hub 可用积分与试用有效期 |
| `get_usage` | 新版 Hub 免费按本任务的调用 ID 查询逐笔实际扣费、预占和汇总 |
| `search_tools` | 免费查询当前范围内的工具、服务说明、参数 schema 和单价 |
| `execute_tool` 或原生业务工具 | 执行用户授权的任务，按当前业务工具规则结算 |

上述免费查询在搜索模式和指定服务模式下均可使用。搜索模式用返回的 `tool_id` 调用 `execute_tool`；指定服务模式直接调用返回的 `name`，不要假设该模式提供 `execute_tool`。已安装 Skill 的 Agent 可复用其流程，无需每次重新下载指南。

连接后先做以下验证：

1. 请求“刷新我的 Hub 账号状态与可用范围，暂不执行业务”，核对 `get_account` 返回。`access.available_credits` 是当前可用于外部 Hub 的积分，不等同于账号全部资产。
2. 请求“比较能完成这个任务的服务、输入条件、单价和预计次数，暂不执行业务”，核对只出现免费查询。只询价时，即使某个业务工具单价为 0，也不应调用它。
3. 指定预算和任务规模，核对预计费用为单价乘以实际需要的次数；分页、逐项查询与批量上限以 schema 为准。未知价格或必要次数必须说明，不能按 0 计算。
4. 在 MyLevis 调用记录与积分流水核对，询价没有新增业务执行或扣费。账号查询可能正常刷新到期积分或应发积分，不等同于业务扣费。

实际执行前，Agent 应说明候选适配度、单价、预计次数和总积分，按用户授权及预算选择。估算不是服务端总预算硬封顶，余额和单价仍会变化。工具能做什么、收费多少，以当前 Hub 返回为准，本指南不维护静态工具费率表。

## 错误与继续处理

- 缺少免费工具：刷新工具列表并核对当前连接的 Hub 版本，不用付费调用检查连接或试价。
- `SUBSCRIPTION_EXPIRED`、`TRIAL_EXHAUSTED`、`INSUFFICIENT_CREDITS`：说明原因并免费刷新账号；用户完成续费或充值后重新查询，再继续仍获授权的任务。
- `PERMISSION_DENIED` 或无效凭据：回到客户端的授权或连接入口，核对密钥范围，不通过换服务绕过权限。
- 超时或执行结果不明：先核对调用记录，避免盲目重试造成重复执行或收费。
- 参数 schema 错误：按 `details.path`、`validator` 和 `expected` 修正字段；合法的数字参数不应一律改成字符串。校验失败不会进入业务准入。
- 第三方业务报错或空数据：即使 `isError=False`，也要说明未取得有效业务结果。Hub 保留第三方原文与 MCP 标记，费用按实际结算记录核对。

Hub 积分、供应商 token / 额度与外部 AI 客户端自身费用分别计算。执行前估算与已结算金额分别说明；只有取得实际结算记录才写“实际扣费”。成功缓存命中也可能按次收费，业务结果为空不等同于免单。

支持费用回执的 Hub 会在业务结果旁返回独立的 `mylevis_usage`，包括 `call_id`、`execution_state`、`settlement_state`、`quoted_credits`、`charged_credits` 和 `reserved_credits`。保存本任务的调用 ID，结束时用免费的 `get_usage` 查询，按免费查询、业务调用、有效数据结果和实际费用分别报告。每次最多查询 100 个 ID，只接受当前密钥的调用，重复 ID 不重复计数；`pending_count` 大于 0 时仍有预占，不能把已结算金额说成最终总费用。回执查询不可用或结算状态为 `unknown` 时，金额尚未核实，不能按 0、请求数或余额差代替。旧 Hub 缺少该工具时，查看 MyLevis 调用记录即可，重复安装 Skill 不会增加服务端能力。

## 更新

费率和账号变化无需更新 Skill：分别重新调用 `search_tools` 和 `get_account`。工具 schema 或开放范围变化时，刷新或重连 MCP；缺少新版工具需要服务端更新，重复安装 Skill 无法补出服务器未提供的能力。

通过 WorkBuddy 等插件市场安装的，在原客户端插件页更新，不再手动导入另一份同名 Skill。各市场有独立审核和发布进度；看到官方新版提示但插件页还没有更新时，继续使用当前版本，等待该渠道提供更新。

手动安装的，从本仓库或 [OSS 最新 ZIP](https://oss-ai-market.oss-cn-shenzhen.aliyuncs.com/mylevis-prod/mcp-hub/skills/mylevis-hub.zip)取得新版本。先核对并保留本地修改，再更新原 Skill 文件夹，在新对话重复免费询价验证。需要固定版本时，使用本指南中的版本 ZIP 与 SHA-256。

从 Skill 1.2.0 起，支持静默读取官方版本的客户端可以在对话内提示新版。旧版用户沿用原有密钥，手动升级一次即可获得这项功能。

本仓库维护公开 Skill 和指南。按[发布步骤](https://github.com/mylevis-official/MYLEVIS-HUB#发布-skill)生成并验证 ZIP、指南和版本标记。
