# skill-youtube-briefwatcher

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.8%2B-green.svg)

`skill-youtube-briefwatcher` 是一个符合 Claude Code / OpenClaw 标准规范的自媒体上层数据聚合与简报分析技能包。它通过读取关注的 YouTube 博主清单，自动联动底层技能 `skill-youtube-media-assistant` 抓取频道最新发布的视频数据，并借助 MiniMax 大模型智能生成爆款自媒体运营总结与详细数据明细简报。

---

## 1. 业务流程与架构

```mermaid
flowchart TD
    User([用户自然语言请求: "分析近7天关注YouTube博主动态"]) --> AI[Claude Code / AI Assistant]
    AI --> SkillMD[读取 SKILL.md 规范]
    
    SkillMD --> ExecScript[执行 scripts/youtube_briefwatcher.py]
    ExecScript --> ReadList[读取 subscribed_bloggers.json 关注博主列表]
    
    ReadList --> LoopBlogger{遍历关注博主 URL}
    LoopBlogger --> CallSubskill[定位并调用 skill-youtube-media-assistant/scripts/youtube_tool.py]
    
    CallSubskill --> ServiceHub[POST ServiceHub API /api/video/youtube-data (update模式)]
    ServiceHub --> VideoData[返回频道最新视频列表]
    
    VideoData --> TimeFilter[ISO 8601 时间戳解析与近 N 天精确过滤]
    TimeFilter --> SortMerge[按发布时间倒序排列与格式化]
    
    SortMerge --> LLM[调用 MiniMax 大模型 API]
    LLM --> Report[生成自媒体运营总结: 🔥核心热点 / 💡知识点 / 📌标杆账号]
    Report --> TerminalOutput[终端结构化输出 Markdown 完整简报]
    TerminalOutput --> AIOutput[AI 助理直接在对话界面排版展示]
```

---

## 2. 文件目录结构

```text
skill-youtube-briefwatcher/
├── SKILL.md                  # 主指令规范文档 (AI 助理引导入口)
├── README.md                 # 仓库架构与说明
├── INSTALL.md                # 本地安装与手动调用指南
├── .env.example              # 环境变量配置模板
├── .gitignore                # 凭证与缓存文件忽略规则
├── requirements.txt          # Python 依赖说明
├── subscribed_bloggers.json  # 关注的 YouTube 博主/频道 JSON 配置文件
└── scripts/
    └── youtube_briefwatcher.py  # 聚合抓取、时间过滤与大模型简报分析主脚本
```

---

## 3. 获取与安装

### 3.1 仓库克隆与依赖准备

本技能依赖下层技能 [skill-youtube-media-assistant](https://github.com/JasonCai2024/skill-youtube-media-assistant.git)。

```bash
git clone https://github.com/JasonCai2024/skill-youtube-briefwatcher.git
cd skill-youtube-briefwatcher
pip install -r requirements.txt
```

---

## 4. 凭证安全与隔离规范

1. **绝对禁止硬编码**：任何代码与配置文件中均不得包含 ServiceHub Token 或 MiniMax API Key。
2. **凭证隔离与解耦**：
   - 依赖的 ServiceHub 凭证优先从系统环境变量、`.env` 或下层技能 `data/credentials.json` 自动递归寻找。
   - 大模型密钥仅通过 `MINIMAX_API_KEY` 环境变量或本地 `.env` 注入。
3. **安全物理隔离**：所有的 `.env` 文件均已包含在 `.gitignore` 中，绝不上传至远程 GitHub 仓库。

---

## 5. 核心设计决策

1. **架构解耦（分层设计）**：
   - `skill-youtube-media-assistant` 作为底层数据采集工具，负责直接与 ServiceHub HTTP 接口通信。
   - `skill-youtube-briefwatcher` 作为上层业务场景技能，专注于关注博主管理、时间窗过滤与大模型自媒体分析提炼。
2. **时效性与翻页控制**：
   - 聚合抓取时强制使用 `--type update --turns 1`，保证获取到最新的频道视频，避免因翻页过多造成不必要的积分消耗。
3. **优雅降级 (Fallback)**：
   - 若未配置大模型 API Key 或大模型调用超时，脚本会自动降级为纯 Markdown 结构化视频列表明细输出，保证核心数据不丢失。

---

## 6. 开源协议

本项目采用 [MIT License](LICENSE) 协议开源。
