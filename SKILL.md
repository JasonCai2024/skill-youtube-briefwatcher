---
name: skill-youtube-briefwatcher
description: 请分析关注 YouTube 博主最近一周新发布的视频数据。通过读取本技能目录下的 subscribed_bloggers.json 博主列表，调用下层技能 skill-youtube-media-assistant 抓取最新视频，并由大模型分析生成近期运营简报与数据明细。
disable-model-invocation: true
user-invocable: true
argument-hint: [最近三天 / 最近一周 / N 天]
---

# 🎬 YouTube 关注博主新视频分析汇报技能

## Goal
利用下层基础技能 `skill-youtube-media-assistant` 获取 [subscribed_bloggers.json](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-%E8%87%AA%E5%AA%92%E4%BD%93/skill-youtube-briefwatcher/subscribed_bloggers.json) 配置文件中指定关注 YouTube 频道/博主主页的最新视频，根据用户指定的时间跨度（天数）过滤，结合大模型（MiniMax）生成自媒体运营总结、核心热点与爆款选题简报，并直接在对话中输出 Markdown 格式的完整汇报。

## Required Inputs
- `days` (或自然语言时间提示词)：可选，指定获取过去多少天内的新发布视频。
  - 用户输入“最近三天”或“3天”：映射为 `3`
  - 用户输入“最近一周”或“7天”：映射为 `7`
  - 默认为 `7`（最近一周）

## Upstream Dependencies
- **依赖技能**：本技能为上层业务技能，依赖下层基础数据技能 [skill-youtube-media-assistant](https://github.com/JasonCai2024/skill-youtube-media-assistant.git) 获取底层数据。
- **博主清单**：依赖读取 [subscribed_bloggers.json](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-%E8%87%AA%E5%AA%92%E4%BD%93/skill-youtube-briefwatcher/subscribed_bloggers.json) 配置文件。

## Workflow
1. **输入解析**：将用户的自然语言（如“最近三天”、“最近一周”）转换为具体的整数天数 `days`。
2. **依赖检查**：
   - 检查本地是否已安装 `skill-youtube-media-assistant`。若未检测到 `youtube_tool.py`，则停止并提示用户安装。
   - 检查 `subscribed_bloggers.json` 是否存在。
3. **主页数据抓取（下层调用）**：
   - 解析 `subscribed_bloggers.json` 配置，获取所有 YouTube 频道名称与 URL。
   - 对每个频道，运行下层技能脚本 `youtube_tool.py`（强制使用 `update` 模式，翻页数 `turns=1`）：
     `python scripts/youtube_tool.py video --url <url> --url-type homepage --type update --turns 1`
4. **视频过滤与合并**：
   - 解析各视频 `published_at` ISO 8601 时间戳，提取指定时间段内（`pub_ts >= now - days * 86400`）发布的新视频。
   - 合并视频数据并按发布时间倒序排列。
5. **AI 简报生成**：
   - 将新视频标题、描述、播放量、点赞数、评论数打包。
   - 调用大模型（MiniMax）生成包含三大固定板块的运营总结：
     - `### 🔥 核心热点`
     - `### 💡 知识点`
     - `### 📌 本期标杆账号`
6. **对话返回**：
   - 将 AI 总结与视频明细列表以美观的 Markdown 格式输出呈献给用户。

## Decision Rules
- **模式强制**：抓取时必须强制使用 `--type update` 模式，保证获取最新数据，翻页数限制为 `1`。
- **触发词设计**：当用户表达类似以下意图时应自动路由至本技能：
  - `请分析关注 YouTube 博主最近一周新发布的视频数据`
  - `分析 YouTube 关注博主最近三天的视频动态`
  - `获取 YouTube 关注博主近期视频总结`

## Output Requirements
- 必须先输出“自媒体运营分析与 AI 动态总结”，再按博主与视频播放量列出具体的视频明细。
- 视频明细包括：频道昵称、发布日期、视频标题、互动数据（👀 播放 | 👍 点赞 | 💬 评论）以及视频链接。

## Validation
- 下层 CLI 调用正常，主脚本执行退出码为 `0`。

## Fallback
- 若大模型调用失败或未配置 API 密钥，退回为纯 Markdown 结构化视频明细列表输出，并友好提示总结服务异常。

## Examples
- 场景一：分析关注 YouTube 博主最近一周新发布的视频数据：
  `/@skill-youtube-briefwatcher`
- 场景二：分析关注 YouTube 博主最近三天新发布的视频数据：
  `python scripts/youtube_briefwatcher.py --days 3`
