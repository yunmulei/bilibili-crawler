"""爬虫核心：封装成类，带重试、日志、延迟"""

import requests
import time
import random
import logging
from typing import Dict, Any, List
from config import HEADERS, URLS, RequestConfig, RetryConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


class BilibiliCrawler:
    """B站爬虫类：支持重试、延迟、日志"""

    def __init__(self, cfg: RequestConfig = None):
        self.cfg = cfg or RequestConfig()
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self._last_request_time = 0.0

    def _polite_delay(self):
        """礼貌间隔：确保两次请求之间至少间隔一定时间"""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.cfg.request_delay:
            wait = self.cfg.request_delay - elapsed + random.random() * 0.5
            logger.debug(f"礼貌等待 {wait:.2f}s")
            time.sleep(wait)
        self._last_request_time = time.time()

    def _retry(self, func, *args, **kwargs):
        """指数退避重试 + 抖动"""
        cfg = self.cfg.retry
        for attempt in range(1, cfg.max_attempts + 1):
            try:
                self._polite_delay()
                return func(*args, **kwargs)
            except (requests.RequestException, ValueError) as e:
                if attempt == cfg.max_attempts:
                    raise RuntimeError(f"请求 {cfg.max_attempts} 次均失败: {e}") from e

                delay = min(
                    cfg.base_delay * (2 ** (attempt - 1)) + random.uniform(0, cfg.jitter),
                    cfg.max_delay,
                )
                logger.warning(f"第 {attempt} 次失败 ({e}), {delay:.1f}s 后重试...")
                time.sleep(delay)

        return None

    def _fetch(self, url: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """底层请求 + 状态检查"""
        resp = self.session.get(url, params=params, timeout=self.cfg.timeout)
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise ValueError(f"API 错误: {data.get('message', '未知')}")
        return data["data"]

    def get_ranking(self, rid: int = 0, day: int = 3) -> List[Dict[str, Any]]:
        """获取排行榜（含重试）"""
        logger.info(f"开始获取排行榜 rid={rid} day={day}")
        data = self._retry(self._fetch, URLS.RANKING, {"rid": rid, "day": day, "type": "all"})

        results = []
        for idx, item in enumerate(data.get("list", []), 1):
            stat = item.get("stat", {})
            owner = item.get("owner", {})
            results.append({
                "rank": item.get("his_rank") or item.get("now_rank") or idx,
                "bvid": item.get("bvid", ""),
                "title": item.get("title", ""),
                "author": owner.get("name", ""),
                "mid": owner.get("mid", 0),
                "play": stat.get("view", 0),
                "like": stat.get("like", 0),
                "coin": stat.get("coin", 0),
                "danmaku": stat.get("danmaku", 0),
                "share": stat.get("share", 0),
                "reply": stat.get("reply", 0),
                "favorite": stat.get("favorite", 0),
                "category": item.get("tname", ""),
            })

        logger.info(f"获取成功：共 {len(results)} 条")
        return results

    def get_video_info(self, bvid: str) -> Dict[str, Any]:
        """获取单个视频详情（含重试）"""
        data = self._retry(self._fetch, URLS.VIDEO_INFO, {"bvid": bvid})
        return {
            "bvid": data.get("bvid", ""),
            "title": data.get("title", ""),
            "desc": data.get("desc", ""),
            "duration": data.get("duration", 0),
            "pubdate": data.get("pubdate", 0),
            "view": data.get("stat", {}).get("view", 0),
            "danmaku": data.get("stat", {}).get("danmaku", 0),
            "reply": data.get("stat", {}).get("reply", 0),
            "like": data.get("stat", {}).get("like", 0),
            "coin": data.get("stat", {}).get("coin", 0),
            "share": data.get("stat", {}).get("share", 0),
            "favorite": data.get("stat", {}).get("favorite", 0),
            "author": data.get("owner", {}).get("name", ""),
            "author_mid": data.get("owner", {}).get("mid", 0),
        }

