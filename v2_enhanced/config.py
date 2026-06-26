"""配置集中管理：Headers、URL、重试参数等都在这里"""

from dataclasses import dataclass
from typing import Dict


HEADERS: Dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.bilibili.com",
}


class URLS:
    RANKING = "https://api.bilibili.com/x/web-interface/ranking/v2"
    VIDEO_INFO = "https://api.bilibili.com/x/web-interface/view"


@dataclass(frozen=True)
class RetryConfig:
    max_attempts: int = 3
    base_delay: float = 1.0  # 首次重试等待秒数
    max_delay: float = 10.0  # 最大等待秒数
    jitter: float = 0.5      # 随机抖动范围


@dataclass(frozen=True)
class RequestConfig:
    timeout: int = 10
    retry: RetryConfig = RetryConfig()
    request_delay: float = 1.5  # 每两次请求之间的礼貌间隔
