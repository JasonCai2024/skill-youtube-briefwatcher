#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YouTube 关注博主新视频简报获取与总结工具。
读取 subscribed_bloggers.json 获取关注的 YouTube 频道，调用下层技能 youtube_tool.py 更新数据，并使用大模型进行自媒体分析。
"""

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
import httpx

# 添加项目根目录到 Python 模块路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


def load_env():
    # 尝试加载多个可能包含 API 密钥的 .env
    paths = [
        os.path.join(project_root, ".env"),
        "E:\\BaiduSyncdisk\\WorkSpace\\ForAgent\\SKILLS-自媒体\\skill-youtube-media-assistant\\.env",
        os.path.join(project_root, "..", "skill-youtube-media-assistant", ".env"),
    ]
    for env_file in paths:
        if os.path.exists(env_file):
            try:
                with open(env_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            val = v.strip().strip("'").strip('"')
                            os.environ[k.strip()] = val
                break
            except Exception:
                pass


def find_youtube_tool() -> str:
    paths = [
        os.path.join(project_root, "..", "skill-youtube-media-assistant", "scripts", "youtube_tool.py"),
        "E:\\BaiduSyncdisk\\WorkSpace\\ForAgent\\SKILLS-自媒体\\skill-youtube-media-assistant\\scripts\\youtube_tool.py",
        "/home/pc/.openclaw/workspace/skills/skill-youtube-media-assistant/scripts/youtube_tool.py",
        "/mnt/e/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/skill-youtube-media-assistant/scripts/youtube_tool.py",
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def find_credentials() -> tuple:
    # 优先从环境变量获取
    username = os.environ.get("SERVICEHUB_USERNAME") or os.environ.get("YOUTUBE_MEDIA_ASSISTANT_USERNAME")
    password = (
        os.environ.get("SERVICEHUB_PASSTOKEN")
        or os.environ.get("SERVICEHUB_PASSWORD")
        or os.environ.get("YOUTUBE_MEDIA_ASSISTANT_PASSWORD")
    )
    if username and password:
        return username, password

    # 其次从下层技能的 credentials.json 寻找
    paths = [
        os.path.join(project_root, "..", "skill-youtube-media-assistant", "data", "credentials.json"),
        "E:\\BaiduSyncdisk\\WorkSpace\\ForAgent\\SKILLS-自媒体\\skill-youtube-media-assistant\\data\\credentials.json",
        "/home/pc/.openclaw/workspace/skills/skill-youtube-media-assistant/data/credentials.json",
        "/mnt/e/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/skill-youtube-media-assistant/data/credentials.json",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    creds = json.load(f)
                    sh = creds.get("servicehub") or {}
                    u = sh.get("username")
                    pw = sh.get("password") or sh.get("passtoken")
                    if u and pw:
                        return u, pw
            except Exception:
                pass
    return None, None


def find_blogger_json() -> str:
    paths = [
        os.path.join(project_root, "subscribed_bloggers.json"),
        "E:\\BaiduSyncdisk\\WorkSpace\\ForAgent\\SKILLS-自媒体\\skill-youtube-briefwatcher\\subscribed_bloggers.json",
        "/home/pc/.openclaw/workspace/skills/skill-youtube-briefwatcher/subscribed_bloggers.json",
        "/mnt/e/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/skill-youtube-briefwatcher/subscribed_bloggers.json",
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def parse_bloggers(file_path: str) -> list:
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"错误: 解析 JSON 配置文件失败: {e}", file=sys.stderr)
        return []


def run_youtube_tool(tool_path: str, homepage_url: str, username: str, password: str) -> dict:
    cmd = [
        sys.executable,
        tool_path,
    ]
    if username and password:
        cmd.extend(["--username", username, "--password", password])
    cmd.extend(
        [
            "video",
            "--url",
            homepage_url,
            "--url-type",
            "homepage",
            "--type",
            "update",
            "--turns",
            "1",
        ]
    )

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=180)
        if res.returncode == 0:
            return json.loads(res.stdout)
        else:
            print(f"警告: 抓取 YouTube 频道视频失败，命令行错误: {res.stderr[:500]}", file=sys.stderr)
            return {}
    except Exception as e:
        print(f"警告: 抓取 YouTube 频道视频发生异常: {e}", file=sys.stderr)
        return {}


def parse_published_timestamp(published_str: str) -> float:
    if not published_str:
        return 0.0
    clean_str = published_str.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(clean_str)
        return dt.timestamp()
    except Exception:
        pass

    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(published_str, fmt)
            return dt.timestamp()
        except Exception:
            pass
    return 0.0


async def generate_chinese_summary(videos: list) -> str:
    api_key = os.environ.get("MINIMAX_API_KEY")
    base_url = os.environ.get("MINIMAX_BASE_URL") or "https://api.minimaxi.com/v1"
    model = os.environ.get("MINIMAX_MODEL") or "MiniMax-M2.7-highspeed"

    if not api_key:
        return "⚠️ *提示：未配置大模型 API 凭据，无法生成每日动态摘要。请在环境变量或 .env 中配置以开启此功能。*"

    formatted_videos = []
    for idx, v in enumerate(videos):
        formatted_videos.append(
            f"[{idx+1}] 博主/频道 @{v['blogger']} 发布视频：{v['title']}\n"
            f"    描述: {v['desc'][:120]}...\n"
            f"    数据: 👀 播放 {v['view_count']:,} | 👍 点赞 {v['like_count']:,} | 💬 评论 {v['comment_count']:,}\n"
        )
    videos_text = "\n".join(formatted_videos)

    prompt = (
        "你是一个专业的 YouTube 国际自媒体与科技趋势研究员。请阅读以下关注的 YouTube 频道/博主在指定时间段内新发布的视频数据（包含频道名、视频标题描述、播放量、点赞数、评论数等），撰写一份精炼且有启发性的中文动态简报与运营趋势分析。\n"
        "分析与总结要求：\n"
        "1. 必须且只能使用以下固定的 Markdown 标题格式进行输出，切忌多余的客套话或废话：\n"
        "   ### 🔥 核心热点\n"
        "   （在此段总结近期 YouTube 博主讨论最热烈的主题、爆款爆点或行业新动向）\n\n"
        "   ### 💡 知识点\n"
        "   （在此段归纳对创作者有参考价值的选题角度、叙事包装或视觉呈现技巧）\n\n"
        "   ### 📌 本期标杆账号\n"
        "   （在此段列出本期表现最亮眼或最值得关注的 2-4 个 YouTube 频道，简述其选题亮点）\n\n"
        f"以下是新发布的视频列表数据：\n{videos_text}"
    )

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是一个 YouTube 自媒体分析助手，生成简洁明了的中文汇报分析总结。"},
            {"role": "user", "content": prompt},
        ],
    }

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{base_url}/chat/completions", json=payload, headers=headers, timeout=60.0)
            if resp.status_code == 200:
                result = resp.json()
                raw_content = result["choices"][0]["message"]["content"]
                cleaned = re.sub(r"<think>.*?(?:</think>|$)", "", raw_content, flags=re.DOTALL)
                return cleaned.strip()
            else:
                return "❌ 生成自媒体总结失败：大模型服务响应异常。"
    except Exception as e:
        return f"❌ 生成自媒体总结时发生异常: {e}"


async def main_async():
    load_env()

    parser = argparse.ArgumentParser(description="YouTube 关注博主指定时间段新发布视频简报获取与分析工具")
    parser.add_argument("--days", type=int, default=7, help="指定获取过去多少天内发布的新视频（默认最近 7 天）")
    args = parser.parse_args()

    # 1. 查找下层技能及凭据
    tool_path = find_youtube_tool()
    if not tool_path:
        print("错误: 未找到下层依赖技能 skill-youtube-media-assistant 的 scripts/youtube_tool.py。请确认下层技能已安装。")
        sys.exit(1)

    username, password = find_credentials()
    if not username or not password:
        print("错误: 未找到 ServiceHub 用户凭证，请配置环境变量 SERVICEHUB_USERNAME 及 SERVICEHUB_PASSTOKEN。")
        sys.exit(1)

    # 2. 读取关注博主配置文件
    json_file = find_blogger_json()
    if not json_file:
        print("错误: 未找到关注博主配置文件 `subscribed_bloggers.json`。")
        sys.exit(1)

    bloggers = parse_bloggers(json_file)
    if not bloggers:
        print(f"提示: 未在 `{json_file}` 中找到关注的 YouTube 频道/博主链接。")
        sys.exit(0)

    # 3. 计算时间窗
    days = args.days
    threshold_ts = time.time() - (days * 86400)
    start_date_str = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")

    print(f"正在更新关注 YouTube 频道最近 {days} 天的新发布视频（时间窗从 {start_date_str} 起）...")
    all_videos = []

    for b in bloggers:
        name = b["name"]
        url = b["url"]
        print(f"正在抓取频道 [{name}] 主页新发布视频...")
        data = run_youtube_tool(tool_path, url, username, password)
        raw_videos = data.get("videos") or []

        filtered_count = 0
        for video in raw_videos:
            pub_str = video.get("published_at") or ""
            pub_ts = parse_published_timestamp(pub_str)

            if pub_ts >= threshold_ts or pub_ts == 0.0:
                published_display = pub_str[:10] if pub_str else "未知"
                v_item = {
                    "blogger": name,
                    "video_id": video.get("video_id") or "",
                    "title": video.get("title") or "无标题",
                    "desc": video.get("description") or "",
                    "view_count": int(video.get("view_count") or 0),
                    "like_count": int(video.get("like_count") or 0),
                    "comment_count": int(video.get("comment_count") or 0),
                    "published_at": published_display,
                    "pub_ts": pub_ts,
                    "video_url": f"https://www.youtube.com/watch?v={video.get('video_id')}" if video.get("video_id") else "",
                }
                all_videos.append(v_item)
                filtered_count += 1
        print(f"频道 [{name}] 共获取到 {filtered_count} 个符合时间段要求的视频。")

    if not all_videos:
        print(f"\n--- 所有关注频道在最近 {days} 天内均未发布新视频 ---")
        return

    # 按发布时间倒序排列
    all_videos.sort(key=lambda x: x.get("pub_ts", 0), reverse=True)

    print(f"\n共汇总 {len(all_videos)} 个新发布视频。正在生成 YouTube 自媒体简报总结报告...")
    summary = await generate_chinese_summary(all_videos)

    # 4. 打印最终 Markdown 报告
    print("\n" + "---")
    print("\n## YouTube 自媒体运营分析与 AI 动态总结")
    print(f"\n**监测频道**：{len(bloggers)}位 | **时间跨度**：近 {days} 天 | **样本总量**：{len(all_videos)}条视频\n")
    print("---")
    print(f"\n{summary}\n")
    print("---")
    print(f"\n## 📋 视频明细\n")

    # 按照博主分组视频
    blogger_groups = {}
    for v in all_videos:
        b_name = v["blogger"]
        if b_name not in blogger_groups:
            blogger_groups[b_name] = []
        blogger_groups[b_name].append(v)

    sorted_bloggers = sorted(blogger_groups.items(), key=lambda x: len(x[1]), reverse=True)

    medals = ["🥇", "🥈", "🥉"]
    for idx, (b_name, v_list) in enumerate(sorted_bloggers):
        medal = medals[idx] if idx < 3 else "🏅"
        print(f"**{medal} @{b_name} ({len(v_list)} posts)**")
        for v in v_list:
            date_str = v["published_at"]
            url_suffix = f" — [观看视频]({v['video_url']})" if v["video_url"] else ""
            print(
                f"- {date_str}: {v['title']} — 👀 播放 {v['view_count']:,} / 👍 点赞 {v['like_count']:,} / 💬 评论 {v['comment_count']:,}{url_suffix}"
            )
        print()


if __name__ == "__main__":
    asyncio.run(main_async())
