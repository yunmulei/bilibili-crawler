"""统一入口：抓取 → 存储 → 可视化"""

import sys
import io
import os

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from crawler import BilibiliCrawler
from storage import Storage
from visualize import Visualizer


def main():
    print("=" * 50)
    print("B站爬虫 v2 启动")
    print("=" * 50)

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # 1. 抓取排行榜
    crawler = BilibiliCrawler()
    ranking = crawler.get_ranking(rid=0, day=3)
    print(f"\n抓取到 {len(ranking)} 条数据")

    # 2. 存储到 SQLite（使用脚本目录下的数据库）
    db = Storage(os.path.join(base_dir, "bilibili.db"))
    db.save_ranking(ranking)
    print("已保存到 SQLite")

    # 3. 数据摘要
    stats = db.stats_summary()
    print(f"\n📊 数据摘要:")
    print(f"  总视频数: {stats['total_videos']}")
    print(f"  总播放量: {stats['total_plays']:,.0f}")
    print(f"  平均点赞: {stats['avg_likes']}")
    print(f"  最活跃作者: {stats['top_author']}（出现 {stats['top_author_count']} 次）")

    # 4. 查询示例：分区播放量排行
    print(f"\n🏷️ 分区播放量排行:")
    for row in db.query(
        "SELECT category, COUNT(*) as cnt, SUM(play) as total_play FROM ranking "
        "WHERE category != '' GROUP BY category ORDER BY total_play DESC LIMIT 5"
    ):
        print(f"  {row['category']:10} | {row['cnt']:2} 条 | 总播放 {row['total_play']:>12,}")

    # 5. 生成可视化（使用脚本目录下的路径）
    print(f"\n📈 生成图表...")
    viz = Visualizer(os.path.join(base_dir, "bilibili.db"))
    viz.plot_top_play(save_path=os.path.join(base_dir, "top_play.png"))
    viz.plot_category_distribution(save_path=os.path.join(base_dir, "category_pie.png"))
    report_path = viz.to_html_report(os.path.join(base_dir, "report.html"))
    print(f"  ✅ top_play.png（播放量排行柱状图）")
    print(f"  ✅ category_pie.png（分区分布饼图）")
    print(f"  ✅ report.html（完整 HTML 报告）")

    print(f"\n📁 输出文件目录:")
    print(f"  {base_dir}")
    print(f"\n打开 report.html 即可查看完整报告（含图表）")


if __name__ == "__main__":
    main()
