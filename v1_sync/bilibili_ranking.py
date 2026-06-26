"""
B站排行榜爬虫（已修复 2026-06 字段变更）
用法: python mid
"""
import requests
import csv
import time
import os
import sys
import io


def get_ranking(rid: int = 0, day: int = 3) -> list:
    """
    获取 B站排行榜
    rid:  分区 ID，0=全站，1=动画，17=游戏，36=科技，119=番剧
    day:  3天内 or 7天内
    """
    url = "https://api.bilibili.com/x/web-interface/ranking/v2"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.bilibili.com/ranking",
    }
    params = {"rid": rid, "day": day, "type": "all"}

    resp = requests.get(url, headers=headers, params=params, timeout=10)
    data = resp.json()

    if data["code"] != 0:
        print(f"错误: {data}")
        return []

    results = []
    # 用 .get() 安全取值，避免 API 字段变动导致崩溃
    for idx, item in enumerate(data["data"]["list"], 1):
        stat = item.get("stat", {})
        owner = item.get("owner", {})
        results.append({
            "rank":    item.get("his_rank") or item.get("now_rank") or idx,
            "bvid":    item.get("bvid", ""),
            "title":   item.get("title", ""),
            "author":  owner.get("name", ""),
            "play":    stat.get("view", 0),
            "like":    stat.get("like", 0),
            "coin":    stat.get("coin", 0),
            "danmaku": stat.get("danmaku", 0),
        })

    return results


def save_to_csv(data: list, filename: str = "bilibili_ranking.csv"):
    """保存到脚本所在目录"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    filepath = os.path.join(base_dir, filename)

    if not data:
        print("无数据")
        return

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    print(f"已保存 {len(data)} 条到 {filepath}")


if __name__ == "__main__":
    # 修复 Windows 控制台中文/emoji 输出问题
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    ranking = get_ranking(rid=0, day=3)  # 全站热门
    print("\n=== B站全站热门 Top 5 ===")
    for item in ranking[:5]:
        print(f"#{item['rank']:2} | {item['author']:<12} | {item['play']:>10,}播放 | {item['title']}")
    save_to_csv(ranking)
