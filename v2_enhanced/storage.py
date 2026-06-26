"""数据存储层：SQLite 持久化 + 查询接口"""

import sqlite3
import os
from typing import List, Dict, Any
from datetime import datetime


class Storage:
    """SQLite 存储封装：建表、插入、查询"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(os.path.dirname(__file__), "bilibili.db")
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """初始化表结构"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ranking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rank INTEGER,
                    bvid TEXT,
                    title TEXT,
                    author TEXT,
                    mid INTEGER,
                    play INTEGER,
                    like INTEGER,
                    coin INTEGER,
                    danmaku INTEGER,
                    share INTEGER,
                    reply INTEGER,
                    favorite INTEGER,
                    category TEXT,
                    crawled_at TEXT
                )
            """)
            conn.commit()

    def save_ranking(self, data: List[Dict[str, Any]]):
        """批量保存排行榜数据"""
        if not data:
            return

        now = datetime.now().isoformat()
        rows = []
        for item in data:
            rows.append((
                item.get("rank", 0),
                item.get("bvid", ""),
                item.get("title", ""),
                item.get("author", ""),
                item.get("mid", 0),
                item.get("play", 0),
                item.get("like", 0),
                item.get("coin", 0),
                item.get("danmaku", 0),
                item.get("share", 0),
                item.get("reply", 0),
                item.get("favorite", 0),
                item.get("category", ""),
                now,
            ))

        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(
                """INSERT INTO ranking
                    (rank, bvid, title, author, mid, play, like, coin,
                     danmaku, share, reply, favorite, category, crawled_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.commit()

    def query(self, sql: str) -> List[tuple]:
        """执行任意 SQL 查询"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            return conn.execute(sql).fetchall()

    def stats_summary(self) -> Dict[str, Any]:
        """返回本次抓取的数据统计摘要"""
        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute("SELECT COUNT(*) FROM ranking").fetchone()[0]
            total_play = conn.execute("SELECT SUM(play) FROM ranking").fetchone()[0] or 0
            avg_like = conn.execute("SELECT AVG(like) FROM ranking").fetchone()[0] or 0
            top_author = conn.execute(
                "SELECT author, COUNT(*) as cnt FROM ranking GROUP BY author ORDER BY cnt DESC LIMIT 1"
            ).fetchone()

        return {
            "total_videos": total,
            "total_plays": total_play,
            "avg_likes": round(avg_like, 1),
            "top_author": top_author[0] if top_author else "",
            "top_author_count": top_author[1] if top_author else 0,
        }
