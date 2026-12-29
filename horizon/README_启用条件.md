
# Horizon 配置启用说明

这是 Horizon 2.x 的配置模板，需复制到 Horizon 仓库或你自己的部署目录中，并将 `horizon/data/config.template.json` 按实际项目路径改为 `data/config.json`。

## 当前阻塞项
你当前使用 ChatGPT Free。Horizon 的 `openai-chatgpt` 登录说明标注为符合条件的 Plus / Pro 用户；因此不能假设 Free 账户能授权 Horizon 调用订阅模型。

即使之后升级到符合资格的计划，也建议先在长期运行的本机环境执行：
```bash
uv sync
uv run horizon-chatgpt login
uv run horizon-chatgpt models
uv run horizon-chatgpt check --model MODEL_SLUG
```
然后将 `MODEL_SLUG` 替换为实际返回的模型 slug，再执行：
```bash
uv run horizon --hours 30
```

## GitHub Actions 注意事项
不要将 `~/.config/horizon/chatgpt/credentials.json` 提交到 Git 仓库。Horizon 文档描述的凭据迁移方式面向持久化 VM/container，并强调目标机器保留自己的 `host.json`、由同一目标持续刷新凭据。GitHub-hosted runner 是临时环境，不能直接把本机 OAuth 文件复制进去就当作可靠 CI 方案。

本 Starter Kit 的无 API 工作流只运行 RSS 采集脚本；ChatGPT 定时任务负责深度分析。
