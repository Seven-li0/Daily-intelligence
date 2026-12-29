
# 每日情报系统 Starter Kit（无额外 AI API 费用版）

## 当前推荐架构

考虑到当前 ChatGPT 账户是 Free，且你不希望购买额外模型 API，先采用：

1. GitHub Actions：每天抓取公开 RSS / Hacker News / Google News RSS。
2. GitHub Pages：发布 `docs/latest.md` 和 `docs/data/latest.json`。
3. ChatGPT Scheduled Task：每天读取公开日报原始素材，做中文深度分析并在 ChatGPT 中交付。

**本阶段暂不让 Horizon 在 GitHub Actions 中做 AI 评分/摘要。** Horizon 的 `openai-chatgpt` provider 文档写明适用于符合条件的 Plus / Pro 用户；ChatGPT Free 不符合该项目文档所述条件。并且 Horizon 的 ChatGPT OAuth 凭据需要持久化，GitHub-hosted runner 是临时环境，不适合直接照搬长期 VM 的凭据方案。

等以后具备合适的 Plus/Pro 授权，或愿意使用 API，再启用 `horizon/` 目录中的配置与 Profile。不要把 OAuth `credentials.json`、API Key 或任何私密工作资料提交到 Git。

## 1. 建立仓库

建议新建一个**公开、专门用于发布公开新闻标题/摘要**的 GitHub 仓库，例如 `daily-intelligence`。
- 公开仓库：ChatGPT 定时任务可直接读取 `https://raw.githubusercontent.com/OWNER/REPO/main/docs/latest.md`。
- 不要把公司内部资料、私有代码、客户信息或任何敏感内容放进这个公开仓库。
- 如果必须私有化，后续需要另行设计 GitHub Connector / 访问授权流程；不能假设 ChatGPT 定时任务一定能读取任意私有 raw URL。

将本 Starter Kit 解压后，把所有文件放进仓库根目录并推送到 `main` 分支。

## 2. 启用 GitHub Pages

仓库 Settings → Pages：
- Build and deployment：Deploy from a branch
- Branch：`main`
- Folder：`/docs`
- Save

工作流会在每天生成：
- `docs/latest.md`
- `docs/data/latest.json`
- `docs/archive/YYYY-MM-DD.md`
- `docs/archive/YYYY-MM-DD.json`

## 3. 启用 Actions

仓库 Settings → Actions → General：
- Workflow permissions 选择 Read and write permissions
- 保存

然后进入 Actions，手动运行 `Daily public-source collection` 一次，确认提交成功。

默认计划：每天 20:30 UTC（东京时间次日 05:30）。GitHub scheduled workflow 可能延迟，不保证准点。

## 4. ChatGPT 定时任务

打开 ChatGPT → Scheduled / 任务 → 创建每日重复任务。
将 `CHATGPT_DAILY_PROMPT.md` 全文复制进去，把 `OWNER/REPO` 替换成你的仓库地址。
Free 账户的每日任务通常只能每天运行一次，时间使用较灵活的时段，不保证精确到分钟；具体限制以 ChatGPT 当前任务页面为准。

## 5. Horizon 后续启用

`horizon/data/config.template.json` 与 `horizon/profiles/` 是面向 Horizon 2.x 的配置草案。
Horizon 官方文档说明：
- 安装：Python 3.11.5+，推荐 `uv sync`
- 配置：`data/config.json`、`.env`、`profiles/`
- `openai-chatgpt` 需要符合资格的 Plus / Pro 账号授权
- ChatGPT OAuth 凭据保存在本机用户配置目录，不应放进仓库

本阶段不要把 `horizon` 工作流直接放进 GitHub Actions。若未来要在 CI 中运行 Horizon，需要先选定受支持且可持续刷新的模型认证方案。仅把一次性 OAuth 文件存进 GitHub Secret 并不等于可靠的长期认证方案。

## 6. 调整信息源

编辑 `feeds.json`：
- 可添加/删除 RSS 地址
- `category` 用于分类
- `limit` 控制每个 feed 最多保留多少条
- Google News RSS 查询使用 RSS 地址，不需要 API Key

采集脚本不进行 AI 判断，只保留来源、时间、标题、摘要和原文 URL。事实核验、重要性排序、交叉分析由 ChatGPT 定时任务完成。

## 安全与可靠性

- 工作流只抓公开网页/RSS，不需要任何 API Key。
- RSS 站点可能变更或限流；单个 feed 失败不会阻断其他来源。
- 每次运行保留历史文件，`latest.md` 是当天最新输入。
- 公开仓库中的日报原始素材会被任何人访问；请勿放入私密工作情报。
