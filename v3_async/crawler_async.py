"""
B站异步爬虫（含 WBI 签名）。
基于 aiohttp 实现高并发请求，自动处理 WBI 签名验证。
"""

import asyncio
import aiohttp
import random
import time
from dataclasses import dataclass
from typing import Optional, Dict, List, Any
from datetime import datetime, timezone

from wbi_sign import WBISigner


@dataclass
class RetryConfig:
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 10.0
    jitter: float = 0.5


class BilibiliAsyncCrawler:
    """
    B站异步爬虫，基于 aiohttp + 自动 WBI 签名。

    升级点:
    - 自动获取 WBI 密钥并签名需要签名的 API
    - 保持异步高并发能力
    """

    # 需要 WBI 签名的 API 列表（正则匹配）
    WBI_API_PATTERNS = [
        "x/web-interface/ranking",
        "x/web-interface/search/all",
        "x/web-interface/popular",
        # 更多需要签名的接口可以在这里添加
    ]

    def __init__(self, semaphore: int = 10, retry_cfg: RetryConfig = None):
        self.cfg = retry_cfg or RetryConfig()
        self.semaphore = asyncio.Semaphore(semaphore)
        self.session: Optional[aiohttp.ClientSession] = None
        self.wbi = WBISigner()  # WBI 签名器
        self._headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.bilibili.com",
        }

    async def __aenter__(self):
        """异步上下文管理器入口：创建 Session + 获取 WBI 密钥"""
        self.session = aiohttp.ClientSession(
            headers=self._headers,
            timeout=aiohttp.ClientTimeout(total=15),
        )

        # 获取 WBI 密钥（异步版本）
        await self.wbi.fetch_keys_async(self.session)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出：关闭 Session"""
        if self.session:
            await self.session.close()

    def _needs_wbi_sign(self, url: str) -> bool:
        """判断某个 URL 是否需要 WBI 签名"""
        for pattern in self.WBI_API_PATTERNS:
            if pattern in url:
                return True
        return False

    async def _request(self, url: str, params: Dict = None) -> Dict:
        """
        带指数退避重试 + 自动 WBI 签名的异步请求。
        """
        params = params or {}

        # 如果 URL 需要 WBI 签名，且密钥已获取，则自动签名
        if self._needs_wbi_sign(url) and self.wbi.img_key and self.wbi.sub_key:
            try:
                params = self.wbi.encode(params)
                print(f"  [WBI] 已签名: {url[:40]}...")
            except Exception as e:
                print(f"  [WBI] 签名失败: {e}")

        async with self.semaphore:
            for attempt in range(1, self.cfg.max_attempts + 1):
                try:
                    t0 = time.time()
                    async with self.session.get(url, params=params) as resp:
                        if resp.status == 429:  # 限流
                            delay = min(2 ** attempt + random.uniform(0, self.cfg.jitter), self.cfg.max_delay)
                            print(f"  [限流] 等待 {delay:.1f}s 后重试 (第 {attempt} 次)")
                            await asyncio.sleep(delay)
                            continue

                        resp.raise_for_status()
                        data = await resp.json()
                        elapsed = time.time() - t0
                        print(f"  [请求] {elapsed:.2f}s | {url[:50]}...")
                        return data

                except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                    delay = min(2 ** (attempt - 1) + random.uniform(0, self.cfg.jitter), self.cfg.max_delay)
                    print(f"  [失败] {e} -> 等待 {delay:.1f}s 后重试 (第 {attempt}/{self.cfg.max_attempts})")
                    await asyncio.sleep(delay)

        raise RuntimeError(f"请求 {url} 在 {self.cfg.max_attempts} 次尝试后均失败")

    async def get_ranking(self, rid: int = 0, day: int = 3) -> List[Dict]:
        """获取排行榜列表（自动 WBI 签名）"""
        url = "https://api.bilibili.com/x/web-interface/ranking/v2"
        params = {"rid": rid, "day": day, "type": "all"}
        data = await self._request(url, params)

        if data.get("code", -1) != 0:
            print(f"排行榜 API 错误: {data}")
            return []

        items = []
        for idx, item in enumerate(data["data"]["list"], 1):
            items.append({
                "rank": idx,
                "bvid": item.get("bvid", ""),
                "title": item.get("title", ""),
                "author": item.get("owner", {}).get("name", ""),
                "mid": item.get("owner", {}).get("mid", 0),
                "play": item.get("stat", {}).get("view", 0),
                "like": item.get("stat", {}).get("like", 0),
                "coin": item.get("stat", {}).get("coin", 0),
                "danmaku": item.get("stat", {}).get("danmaku", 0),
                "category": item.get("tname", ""),
                "pubdate": item.get("pubdate", 0),
                "crawled_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            })
        return items

    async def get_video_info(self, bvid: str) -> Dict:
        """获取单个视频的详细信息（不需要 WBI 签名）"""
        url = "https://api.bilibili.com/x/web-interface/view"
        data = await self._request(url, {"bvid": bvid})

        if data.get("code", -1) != 0:
            return {"bvid": bvid, "error": data.get("message", "unknown")}

        video = data["data"]
        return {
            "bvid": video.get("bvid", ""),
            "title": video.get("title", ""),
            "author": video.get("owner", {}).get("name", ""),
            "mid": video.get("owner", {}).get("mid", 0),
            "desc": video.get("desc", ""),
            "duration": video.get("duration", 0),
            "pubdate": video.get("pubdate", 0),
            "view": video.get("stat", {}).get("view", 0),
            "like": video.get("stat", {}).get("like", 0),
            "coin": video.get("stat", {}).get("coin", 0),
            "share": video.get("stat", {}).get("share", 0),
            "danmaku": video.get("stat", {}).get("danmaku", 0),
            "reply": video.get("stat", {}).get("reply", 0),
            "favorite": video.get("stat", {}).get("favorite", 0),
        }

    async def get_multiple_video_details(self, bvids: List[str], concurrency: int = 10) -> List[Dict]:
        """并发获取多个视频的详情信息"""
        self.semaphore = asyncio.Semaphore(concurrency)
        print(f"开始并发获取 {len(bvids)} 个视频详情，并发限制: {concurrency}")

        tasks = [self.get_video_info(bvid) for bvid in bvids]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        valid = []
        for r in results:
            if isinstance(r, Exception):
                print(f"  [异常] {r}")
            else:
                valid.append(r)
        return valid

    # ==== WBI 相关新增方法 ====

    async def search_all(self, keyword: str, page: int = 1, page_size: int = 20) -> List[Dict]:
        """
        搜索视频（需要 WBI 签名）。
        这是 WBI 签名的典型应用场景——搜索接口必须带签名才能访问。
        """
        url = "https://api.bilibili.com/x/web-interface/search/all"
        params = {
            "keyword": keyword,
            "page": str(page),
            "pagesize": str(page_size),
        }
        data = await self._request(url, params)

        if data.get("code", -1) != 0:
            print(f"搜索 API 错误: {data}")
            return []

        # data['result'] 是 dict，key 为类型，value 为 list
        results = []
        result_dict = data.get("data", {}).get("result", {})
        video_list = result_dict.get("video", []) if isinstance(result_dict, dict) else []

        for item in video_list:
            if item.get("type") == "video":
                # 清理 title 中的 HTML 标签
                title = item.get("title", "").replace("<em class=\"keyword\">", "").replace("</em>", "")
                results.append({
                    "bvid": item.get("bvid", ""),
                    "title": title,
                    "author": item.get("author", ""),
                    "play": item.get("play", 0),
                    "like": item.get("like", 0),
                    "pubdate": item.get("pubdate", 0),
                })
        return results

