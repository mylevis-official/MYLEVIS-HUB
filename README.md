# MYLEVIS HUB｜产品介绍与接入指南

MYLEVIS HUB 是 MyLevis 提供的跨境电商 MCP 工具服务。它将不同平台和服务的工具汇聚到一个接入入口，供支持远程 MCP 的 AI 应用按需调用。本仓库提供**产品概览和接入资料**；MYLEVIS HUB 的服务端代码不在本仓库，仓库公开可见不表示服务开源。

**官网与现行信息**：[服务与工具目录](https://mylevis.com/mcp/) · [完整接入文档](https://mylevis.com/docs/mcp-hub/) · [价格与积分规则](https://mylevis.com/pricing/)

## 从这里开始

1. 在 MyLevis 官网注册并登录，进入[账号中心的 MYLEVIS HUB 接入页](https://mylevis.com/account/?tab=mcp)，创建个人密钥，取得账号中心显示的远程 MCP 地址。
2. 确认你的 AI 客户端支持远程 MCP（Streamable HTTP），并使用其支持的 OAuth 或自定义 `Authorization` 请求头接入。参考[快速接入说明](docs/quickstart.md)和[脱敏 JSON 模板](config/mylevis-hub.example.json)完成配置；不同客户端的具体入口以其当前版本为准。
3. 在客户端确认连接和可用工具。提供 `mylevis-hub-doc` 的 Hub 可免费返回官方指南和 Skill 下载入口；也可直接阅读[快速接入说明](docs/quickstart.md)，或安装 [MyLevis Hub Skill](skills/mylevis-hub)。调用前核对工具参数、授权要求和积分消耗。

**Agent Skill**：[GitHub 源码](skills/mylevis-hub) · [OSS 下载 ZIP](https://oss-ai-market.oss-cn-shenzhen.aliyuncs.com/mylevis-prod/mcp-hub/skills/mylevis-hub.zip) · [安装、验证与更新](docs/quickstart.md#安装-skill可选)

## 官网当前展示的平台与服务

以下按[官网工具目录](https://mylevis.com/mcp/#directory)归纳，供了解服务范围；目录和价格可能调整，实际可调用工具仍以账号权限及连接后的客户端显示为准。

- **选品与市场研究**：Keepa、Jungle Scout、Helium 10、卖家精灵、Sorftime、极目数据（Jiimore）。
- **内容与达人营销**：TikTok、Instagram、YouTube、Reddit、Kalodata、FastMoss。
- **流量与竞品分析**：SimilarWeb、SIF。
- **促销与价格情报**：Slickdeals、Woot、DealNews。
- **其他场景**：Indiegogo（众筹与新品研究）、17TRACK 物流（物流追踪）、商标查询。

## 你会在本仓库找到

| 文件 | 用途 |
| --- | --- |
| [快速接入说明](docs/quickstart.md) | 获取配置、连接测试、两种密钥范围及计费核对 |
| [配置模板](config/mylevis-hub.example.json) | 远程 MCP 和认证头的占位符示例 |
| [MyLevis Hub Skill](skills/mylevis-hub) | 查询账号、比较工具与费用、按任务和预算执行的 Agent 使用流程 |
| [内置工具索引](skills/mylevis-hub/references/agent-help.json) | 随通用 Skill 和 WorkBuddy 连接器安装，可离线查阅公开参数。在线报价和调用以当前 Hub 为准 |
| [支持与反馈](SUPPORT.md) | 查文档、反馈接入问题和联系 MyLevis |
| [安全反馈](SECURITY.md) | 私下报告密钥泄露或安全问题 |

## 使用边界

- 不要把个人密钥、真实客户数据或未经授权的第三方数据提交到公开仓库或 Issue。
- MyLevis 账号、工具权限、可用范围、积分和外部 AI 应用费用以[官网现行说明](https://mylevis.com/docs/mcp-hub/)与实际账号显示为准。
- 配置模板只说明字段位置；本仓库未提供经实测的业务结果，使用时应核对工具实际返回内容。

---

## English summary

MYLEVIS HUB is a commercial MCP tool service for cross-border e-commerce workflows. This repository contains a product overview and setup guidance; it does not contain the HUB server implementation. Start with the [setup guide](docs/quickstart.md), then consult the [official product page](https://mylevis.com/mcp/) and [current documentation](https://mylevis.com/docs/mcp-hub/) for availability, authentication, and pricing. The current product documentation is in Chinese.

## 发布 Skill

只需维护一份[完整工具索引](data/agent-help.json)。执行下方命令后，脚本按服务商拆分带有 `inputSchema` 的工具，在 `skills/mylevis-hub/references/` 生成轻量目录 `agent-help.json` 和参数分片 `tools/*.json`。目录每行一个工具，含 ID、标题、相对文件名和起止行号。目录和每个分片最多 128 KiB。请勿手工改动这些生成文件。

脚本同时生成固定版本 ZIP、稳定 ZIP、指南和 WorkBuddy 连接器包，并将指南的版本、下载链接和 SHA-256 同步回 `docs/quickstart.md`。两种包和 GitHub 目录共用同一套技能正文与参数文件。`connectors/workbuddy/` 只维护 WorkBuddy 接入配置和图标。

```sh
python scripts/prepare_skill_release.py stage out/mcp-hub
```

`out/mcp-hub/workbuddy/mylevis-hub.zip` 用于提交 WorkBuddy 开放平台，包含连接器元信息、远程 MCP 配置、现有品牌图标和同源 Skill。包版本由脚本从 Skill 读取，不手工填写两份版本号。

连接器采用官方 `server-side` / `mcp_oauth`，复用现有 `https://mcphub.mylevis.com/external/mcp` 与 `mcp:call` 范围。正式提交前核对开放平台已有资产，验证浏览器授权、凭据刷新和免费查询；不能把元数据可达或打包通过当成平台已接受。平台接入要求见 [WorkBuddy 官方规范](https://open.workbuddy.cn/docs/connector)。现有个人密钥的自定义 MCP 接入继续可用，见[WorkBuddy 安装与补装](docs/quickstart.md#workbuddy)。

先审阅并交付同一版本的 Skill、指南和连接器源文件，再依次上传并验证 `skills/<版本>/mylevis-hub.zip`、`skills/mylevis-hub.zip` 和 `guide.md`。下载验证通过后，脚本生成 `latest.json`。将这个文件最后上传到同一 OSS 目录。

```sh
python scripts/prepare_skill_release.py mark out/mcp-hub --verify-published
```

本地验收可在独立输出目录执行 `mark`，省略 `--verify-published`。仅将经公开下载验证生成的版本标记用于发布。
