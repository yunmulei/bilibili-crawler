"""
同步 vs 异步性能对比脚本。
分别用 requests（同步）和 aiohttp（异步）抓取 20 个视频详情，对比耗时。
"""

import asyncio
import time
import sys
import io

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import requests
from crawler_async import BilibiliAsyncCrawler, RetryConfig


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com",
}


# 测试用的 BV 号列表（20个）
TEST_BVIDS = [
    "BV1GJ411x7h7", "BV1xx411c7mD", "BV1bW411n7fY",
    "BV1v4411M7QC", "BV1A54y1G7WC", "BV16b411g7p2",
    "BV1D7411R7q8", "BV1tK4y1e7j6", "BV15t4y1a7Xy",
    "BV1fV411W7Ss", "BV1Q7411K7mR", "BV1YE411E7p6",
    "BV1H54y1B7Po", "BV1T54y1B7pF", "BV1Zf4y1F7C3",
    "BV1y7411R7p8", "BV1pE411A7p5", "BV1g54y1B7p8",
    "BV1f54y1B7pF", "BV1y54y1B7pF",
]


def sync_fetch_one(bvid: str) -> dict:
    """同步请求单个视频"""
    url = "https://api.bilibili.com/x/web-interface/view"
    resp = requests.get(url, headers=HEADERS, params={"bvid": bvid}, timeout=10)
    return resp.json()


def sync_fetch_all(bvids: list) -> list:
    """同步串行获取所有视频"""
    results = []
    for bvid in bvids:
        data = sync_fetch_one(bvid)
        results.append(data)
        time.sleep(1.5)  # 礼貌延迟，跟异步版保持一致
    return results


async def async_fetch_all(bvids: list) -> list:
    """异步并发获取所有视频"""
    async with BilibiliAsyncCrawler(semaphore=10, retry_cfg=RetryConfig()) as crawler:
        return await crawler.get_multiple_video_details(bvids, concurrency=10)


def run_comparison():
    print("=" * 55)
    print("同步 vs 异步 性能对比")
    print("=" * 55)
    print(f"\n测试目标: 获取 {len(TEST_BVIDS)} 个视频的详情信息")
    print("\n" + "-" * 55)

    # 同步测试
    print("\n[同步模式] requests + 串行请求")
    t0 = time.time()
    sync_results = sync_fetch_all(TEST_BVIDS)
    sync_time = time.time() - t0
    print(f"  完成: {len(sync_results)} 个请求")
    print(f"  耗时: {sync_time:.2f}s")
    print(f"  平均: {sync_time/len(TEST_BVIDS):.2f}s/请求")

    # 异步测试
    print("\n[异步模式] aiohttp + 并发请求 (上限 10)")
    t0 = time.time()
    async_results = asyncio.run(async_fetch_all(TEST_BVIDS))
    async_time = time.time() - t0
    print(f"  完成: {len(async_results)} 个请求")
    print(f"  耗时: {async_time:.2f}s")
    print(f"  平均: {async_time/len(async_results):.2f}s/请求")

    # 对比结果
    print("\n" + "=" * 55)
    print("对比结果")
    print("=" * 55)
    speedup = sync_time / max(async_time, 0.001)
    print(f"  同步耗时: {sync_time:.2f}s")
    print(f"  异步耗时: {async_time:.2f}s")
    print(f"  提速倍数: {speedup:.1f}x")
    print(f"  时间节省: {sync_time - async_time:.2f}s ({(1 - async_time/sync_time)*100:.0f}%)")
    print("=" * 55)

    return {
        "sync_time": sync_time,
        "async_time": async_time,
        "speedup": speedup,
    }


if __name__ == "__main__":
    run_comparison()
