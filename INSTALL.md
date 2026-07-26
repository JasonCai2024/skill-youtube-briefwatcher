# skill-youtube-briefwatcher 本地安装与手动调用说明

本文档说明如何在本地安装并配置 `skill-youtube-briefwatcher` 技能包。

---

## 1. 依赖准备

本技能为**上层分析技能**，依赖下层基础数据技能：
- **[skill-youtube-media-assistant](https://github.com/JasonCai2024/skill-youtube-media-assistant.git)**

请确保本地已安装 Python 依赖环境：

```bash
pip install httpx python-dotenv
```

---

## 2. 凭证与配置文件

### 2.1 关注博主列表配置 `subscribed_bloggers.json`

在技能根目录下修改 `subscribed_bloggers.json` 文件，添加需要监测的 YouTube 频道/博主：

```json
[
  {
    "name": "OpenAI",
    "url": "https://www.youtube.com/@OpenAI"
  },
  {
    "name": "Marques Brownlee",
    "url": "https://www.youtube.com/@mkbhd"
  }
]
```

### 2.2 环境变量配置 `.env`

复制 `.env.example` 为 `.env` 并填写 API 凭证：

```env
SERVICEHUB_USERNAME=your_servicehub_username
SERVICEHUB_PASSTOKEN=your_servicehub_passtoken
MINIMAX_API_KEY=your_minimax_api_key
```

---

## 3. 命令行手动调用

进入技能根目录：

```bash
cd E:\BaiduSyncdisk\WorkSpace\ForAgent\SKILLS-自媒体\skill-youtube-briefwatcher
```

### 3.1 总结关注博主最近一周新视频 (默认 7 天)
```bash
python scripts/youtube_briefwatcher.py --days 7
```

### 3.2 总结关注博主最近三天新视频
```bash
python scripts/youtube_briefwatcher.py --days 3
```

---

## 4. Slash Command / AI 助理对接

若使用 Claude Code 或 AGY CLI，可通过自然语言触发：
- “请分析关注 YouTube 博主最近一周新发布的视频数据”
- “分析 YouTube 关注博主最近三天的视频动态”
