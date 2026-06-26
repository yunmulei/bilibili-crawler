"""可视化模块：从 SQLite 生成图表"""

import sqlite3
import os
import io
import base64
from typing import Optional

# 尝试导入 matplotlib，如果没有就提示安装

try:
    import matplotlib
    matplotlib.use("Agg")  # 无头后端，不弹窗口
    # Windows 中文字体设置
    matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "sans-serif"]
    matplotlib.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    HAS_MPL = True
except ImportError:
    HAS_MPL = False


class Visualizer:
    """数据可视化：生成图表并保存为 PNG 或 HTML 内联"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(os.path.dirname(__file__), "bilibili.db")
        self.db_path = db_path

    def _get_data(self, sql: str):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(sql).fetchall()

    def plot_top_play(self, top_n: int = 20, save_path: str = None) -> Optional[str]:
        """绘制播放量 Top N 水平柱状图，返回 base64 内联图片或保存路径"""
        if not HAS_MPL:
            return None

        rows = self._get_data(
            f"SELECT title, play FROM ranking ORDER BY play DESC LIMIT {top_n}"
        )
        if not rows:
            return None

        titles = [r[0][:20] + "..." if len(r[0]) > 20 else r[0] for r in rows]
        plays = [r[1] for r in rows]

        fig, ax = plt.subplots(figsize=(10, 6))
        bars = ax.barh(range(len(titles)), plays, color="#378ADD")
        ax.set_yticks(range(len(titles)))
        ax.set_yticklabels(titles, fontsize=10)
        ax.invert_yaxis()
        ax.set_xlabel("播放量", fontsize=12)
        ax.set_title("B站热门视频播放量 Top 20", fontsize=14, fontweight=500)

        # 在柱子上标注数值
        for i, (bar, play) in enumerate(zip(bars, plays)):
            ax.text(bar.get_width() + 50000, bar.get_y() + bar.get_height() / 2,
                    f"{play / 1e6:.1f}M", va="center", fontsize=9, color="#2C2C2A")

        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.tight_layout()

        if save_path is None:
            save_path = os.path.join(os.path.dirname(__file__), "top_play.png")
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)

        # 同时返回 base64 供嵌入
        buf = io.BytesIO()
        fig = plt.subplots(figsize=(10, 6))[0]
        ax = plt.gca()
        bars = ax.barh(range(len(titles)), plays, color="#378ADD")
        ax.set_yticks(range(len(titles)))
        ax.set_yticklabels(titles, fontsize=10)
        ax.invert_yaxis()
        ax.set_xlabel("播放量", fontsize=12)
        ax.set_title("B站热门视频播放量 Top 20", fontsize=14, fontweight=500)
        for i, (bar, play) in enumerate(zip(bars, plays)):
            ax.text(bar.get_width() + 50000, bar.get_y() + bar.get_height() / 2,
                    f"{play / 1e6:.1f}M", va="center", fontsize=9, color="#2C2C2A")
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.tight_layout()
        fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
        plt.close(fig)
        b64 = base64.b64encode(buf.getvalue()).decode()
        return b64

    def plot_category_distribution(self, save_path: str = None) -> Optional[str]:
        """绘制分区分布饼图"""
        if not HAS_MPL:
            return None

        rows = self._get_data(
            "SELECT category, COUNT(*) as cnt FROM ranking WHERE category != '' GROUP BY category ORDER BY cnt DESC"
        )
        if not rows:
            return None

        labels = [r[0] for r in rows]
        sizes = [r[1] for r in rows]

        fig, ax = plt.subplots(figsize=(8, 6))
        ax.pie(sizes, labels=labels, autopct="%1.1f%%", startangle=140)
        ax.set_title("B站热门视频分区分布", fontsize=14, fontweight=500)
        plt.tight_layout()

        if save_path is None:
            save_path = os.path.join(os.path.dirname(__file__), "category_pie.png")
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return save_path

    def to_html_report(self, output_path: str = None) -> str:
        """生成包含图表的 HTML 报告"""
        if output_path is None:
            output_path = os.path.join(os.path.dirname(__file__), "report.html")

        b64 = self.plot_top_play()
        img_tag = f'<img src="data:image/png;base64,{b64}" style="max-width:100%" />' if b64 else "<p>请安装 matplotlib: pip install matplotlib</p>"

        rows = self._get_data("SELECT rank, author, title, play, like FROM ranking ORDER BY rank LIMIT 10")
        table_rows = "\n".join(
            f'<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2][:30]}</td><td>{r[3]:,}</td><td>{r[4]:,}</td></tr>'
            for r in rows
        )

        html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>B站数据报告</title></head>
<body style="font-family:system-ui, sans-serif; max-width:900px; margin:0 auto; padding:20px;">
<h1>B站排行榜数据报告</h1>
<h2>Top 10 视频</h2>
<table border="1" cellpadding="8" cellspacing="0" style="border-collapse:collapse; width:100%;">
<tr><th>排名</th><th>作者</th><th>标题</th><th>播放</th><th>点赞</th></tr>
{table_rows}
</table>
<h2>播放量 Top 20</h2>
{img_tag}
</body>
</html>"""

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        return output_path
