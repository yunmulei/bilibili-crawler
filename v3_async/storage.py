import sqlite3
import os
from typing import List, Dict, Any


class Storage:
    """SQLite 存储，同步版本（跟 v2 一样，可直接复用）"""

    def __init__(self, db_path: str = "bilibili.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS ranking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bvid TEXT NOT NULL UNIQUE,
                title TEXT,
                author TEXT,
                mid INTEGER,
                play INTEGER DEFAULT 0,
                like INTEGER DEFAULT 0,
                coin INTEGER DEFAULT 0,
                danmaku INTEGER DEFAULT 0,
                category TEXT,
                pubdate INTEGER,
                crawled_at TEXT
            )
        """)

        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS video_details (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bvid TEXT NOT NULL UNIQUE,
                title TEXT,
                author TEXT,
                mid INTEGER,
                desc TEXT,
                duration INTEGER,
                pubdate INTEGER,
                view INTEGER DEFAULT 0,
                like INTEGER DEFAULT 0,
                coin INTEGER DEFAULT 0,
                share INTEGER DEFAULT 0,
                danmaku INTEGER DEFAULT 0,
                reply INTEGER DEFAULT 0,
                favorite INTEGER DEFAULT 0,
                crawled_at TEXT
            )
        """)
        self.conn.commit()

    def save_ranking(self, items: List[Dict]):
        with self.conn:
            for item in items:
                self.conn.execute("""
                    INSERT INTO ranking (bvid, title, author, mid, play, like, coin, danmaku, category, pubdate, crawled_at)
                    VALUES (:bvid, :title, :author, :mid, :play, :like, :coin, :danmaku, :category, :pubdate, :crawled_at)
                    ON CONFLICT(bvid) DO UPDATE SET
                        play=excluded.play, like=excluded.like, coin=excluded.coin,
                        danmaku=excluded.danmaku, crawled_at=excluded.crawled_at
                """, item)

    def save_details(self, items: List[Dict]):
        from datetime import datetime, timezone
        with self.conn:
            for item in items:
                item["crawled_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                self.conn.execute("""
                    INSERT INTO video_details (bvid, title, author, mid, desc, duration, pubdate,
                        view, like, coin, share, danmaku, reply, favorite, crawled_at)
                    VALUES (:bvid, :title, :author, :mid, :desc, :duration, :pubdate,
                        :view, :like, :coin, :share, :danmaku, :reply, :favorite, :crawled_at)
                    ON CONFLICT(bvid) DO UPDATE SET
                        view=excluded.view, like=excluded.like, coin=excluded.coin,
                        share=excluded.share, danmaku=excluded.danmaku, reply=excluded.reply,
                        favorite=excluded.favorite, crawled_at=excluded.crawled_at
                """, item)

    def stats_summary(self) -> Dict:
        cur = self.conn.execute("SELECT COUNT(*) FROM ranking")
        total = cur.fetchone()[0]
        cur = self.conn.execute("SELECT SUM(play), AVG(like) FROM ranking")
        row = cur.fetchone()
        cur = self.conn.execute(
            "SELECT author, COUNT(*) as cnt FROM ranking GROUP BY author ORDER BY cnt DESC LIMIT 1"
        )
        top = cur.fetchone() or (None, 0)
        return {
            "total_videos": total,
            "total_plays": row[0] or 0,
            "avg_likes": round(row[1] or 0, 1),
            "top_author": top[0] or "",
            "top_author_count": top[1] or 0,
        }

    def query(self, sql: str, params: tuple = ()) -> List[Dict]:
        cur = self.conn.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]

    def close(self):
        self.conn.close()
