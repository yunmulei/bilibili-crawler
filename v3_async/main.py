import asyncio
import sys
import io
import time

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from crawler_async import BilibiliAsyncCrawler, RetryConfig
from storage import Storage
import os


async def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "bilibili.db")

    print("=" * 55)
    print("B站异步爬虫 v3")
    print("=" * 55)

    # 使用异步上下文管理器自动管理 Session 生命周期
    async with BilibiliAsyncCrawler(semaphore=10, retry_cfg=RetryConfig()) as crawler:
        # --- 阶段 1: 获取排行榜（单请求） ---
        print("\n[阶段 1] 获取排行榜列表...")
        t0 = time.time()
        ranking = await crawler.get_ranking(rid=0, day=3)
        t1 = time.time()
        print(f"  获取 {len(ranking)} 条，耗时 {t1-t0:.2f}s")

        # 保存到数据库
        db = Storage(db_path)
        db.save_ranking(ranking)
        print("  已保存到 SQLite")

        # --- 阶段 2: 并发获取视频详情（异步核心优势） ---
        print("\n[阶段 2] 并发获取视频详情...")
        # 取前 20 个视频做详情抓取演示
        bvids = [item["bvid"] for item in ranking[:20] if item["bvid"]]
        t2 = time.time()
        details = await crawler.get_multiple_video_details(bvids, concurrency=10)
        t3 = time.time()
        print(f"  获取 {len(details)} 个详情，耗时 {t3-t2:.2f}s")
        print(f"  平均每个视频: {(t3-t2)/max(len(details),1):.2f}s")

        db.save_details(details)
        db.close()
        print("  已保存详情到 SQLite")

        # --- 阶段 3: 统计摘要 ---
        print("\n[阶段 3] 数据摘要:")
        db = Storage(db_path)
        stats = db.stats_summary()
        print(f"  总视频数: {stats['total_videos']}")
        print(f"  总播放量: {stats['total_plays']:,.0f}")
        print(f"  平均点赞: {stats['avg_likes']}")
        print(f"  最活跃作者: {stats['top_author']} ({stats['top_author_count']} 次)")

        # 查看详情表
        detail_rows = db.query("SELECT bvid, title, view, like FROM video_details LIMIT 5")
        print(f"\n[详情表前 5 条]")
        for row in detail_rows:
            print(f"  {row['bvid']} | {row['title'][:30]}... | 播放: {row['view']:,} | 点赞: {row['like']:,}")

        db.close()

    print(f"\n{'=' * 55}")
    print(f"总耗时: {time.time() - t0:.2f}s")
    print(f"{'=' * 55}")


if __name__ == "__main__":
    # asyncio.run() 是 Python 3.7+ 的入口，它会自动创建事件循环并运行
    asyncio.run(main())
