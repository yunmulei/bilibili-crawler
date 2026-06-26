"""
WBI 签名测试脚本。
测试密钥获取和签名功能，以及签名后的 API 请求是否成功。
"""

import asyncio
import sys
import io

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from crawler_async import BilibiliAsyncCrawler, RetryConfig


async def test_wbi():
    print("=" * 55)
    print("WBI 签名测试")
    print("=" * 55)

    async with BilibiliAsyncCrawler(semaphore=5, retry_cfg=RetryConfig()) as crawler:
        # 1. 检查 WBI 密钥是否已获取
        print(f"\n[WBI 密钥状态]")
        print(f"  img_key: {crawler.wbi.img_key}")
        print(f"  sub_key: {crawler.wbi.sub_key}")
        print(f"  签名器: {crawler.wbi}")

        # 2. 测试排行榜（已加入 WBI 签名列表）
        print(f"\n[测试 1] 排行榜（需要 WBI 签名）")
        ranking = await crawler.get_ranking(rid=0, day=3)
        print(f"  获取 {len(ranking)} 条数据")
        if ranking:
            print(f"  Top 3:")
            for item in ranking[:3]:
                print(f"    #{item['rank']} {item['title'][:30]}... - {item['author']}")

        # 3. 测试搜索（需要 WBI 签名）
        print(f"\n[测试 2] 搜索 'Python'（需要 WBI 签名）")
        search_results = await crawler.search_all("Python", page=1, page_size=10)
        print(f"  搜索到 {len(search_results)} 条视频")
        if search_results:
            for item in search_results[:3]:
                print(f"    {item['title'][:30]}... - {item['author']}")

        # 4. 测试视频详情（不需要 WBI 签名）
        print(f"\n[测试 3] 视频详情（不需要 WBI 签名）")
        if ranking:
            bvid = ranking[0]["bvid"]
            detail = await crawler.get_video_info(bvid)
            print(f"  BV号: {detail['bvid']}")
            print(f"  标题: {detail['title'][:40]}")
            print(f"  作者: {detail['author']}")
            print(f"  播放: {detail['view']:,} | 点赞: {detail['like']:,}")

    print(f"\n{'=' * 55}")
    print("WBI 签名测试完成")
    print("=" * 55)


if __name__ == "__main__":
    asyncio.run(test_wbi())
