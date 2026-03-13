#!/usr/bin/env python3
"""
x-tweet-fetcher 数据持久化模块
- SQLite 存储
- 增量更新
- 全文搜索
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class TweetDB:
    """推文数据库"""
    
    def __init__(self, db_path="~/.openclaw/workspace/tweets.db"):
        self.db_path = Path(db_path).expanduser()
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row  # 返回字典
        self.init_db()
    
    def init_db(self):
        """创建表结构"""
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS tweets (
                tweet_id TEXT PRIMARY KEY,
                url TEXT UNIQUE NOT NULL,
                author TEXT NOT NULL,
                author_name TEXT,
                text TEXT NOT NULL,
                likes INTEGER DEFAULT 0,
                retweets INTEGER DEFAULT 0,
                replies INTEGER DEFAULT 0,
                views INTEGER DEFAULT 0,
                created_at TEXT,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                media_json TEXT,
                quoted_tweet_id TEXT,
                reply_to_id TEXT
            );
            
            CREATE INDEX IF NOT EXISTS idx_author ON tweets(author);
            CREATE INDEX IF NOT EXISTS idx_created_at ON tweets(created_at);
            CREATE INDEX IF NOT EXISTS idx_fetched_at ON tweets(fetched_at);
            
            CREATE VIRTUAL TABLE IF NOT EXISTS tweets_fts USING fts5(
                tweet_id, text, author, content=tweets, content_rowid=rowid
            );
            
            CREATE TRIGGER IF NOT EXISTS tweets_ai AFTER INSERT ON tweets BEGIN
                INSERT INTO tweets_fts(rowid, tweet_id, text, author)
                VALUES (new.rowid, new.tweet_id, new.text, new.author);
            END;
            
            CREATE TRIGGER IF NOT EXISTS tweets_ad AFTER DELETE ON tweets BEGIN
                DELETE FROM tweets_fts WHERE rowid = old.rowid;
            END;
            
            CREATE TABLE IF NOT EXISTS mentions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                tweet_id TEXT NOT NULL,
                mentioned_at TEXT,
                notified BOOLEAN DEFAULT 0,
                FOREIGN KEY (tweet_id) REFERENCES tweets(tweet_id)
            );
            
            CREATE INDEX IF NOT EXISTS idx_mentions_user ON mentions(username);
            CREATE INDEX IF NOT EXISTS idx_mentions_notified ON mentions(notified);
        """)
        self.conn.commit()
    
    def save_tweet(self, tweet_data: Dict) -> bool:
        """保存推文"""
        try:
            self.conn.execute("""
                INSERT OR REPLACE INTO tweets 
                (tweet_id, url, author, author_name, text, likes, retweets, 
                 replies, views, created_at, media_json, quoted_tweet_id, reply_to_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                tweet_data.get("id", ""),
                tweet_data.get("url", ""),
                tweet_data.get("author", ""),
                tweet_data.get("author_name", ""),
                tweet_data.get("text", ""),
                tweet_data.get("likes", 0),
                tweet_data.get("retweets", 0),
                tweet_data.get("replies", 0),
                tweet_data.get("views", 0),
                tweet_data.get("created_at", ""),
                json.dumps(tweet_data.get("media", [])),
                tweet_data.get("quoted_tweet_id"),
                tweet_data.get("reply_to_id")
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"❌ 保存推文失败: {e}")
            return False
    
    def get_tweet(self, tweet_id: str) -> Optional[Dict]:
        """获取单条推文"""
        cursor = self.conn.execute(
            "SELECT * FROM tweets WHERE tweet_id = ?", 
            (tweet_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_timeline(self, username: str, limit: int = 20) -> List[Dict]:
        """获取用户时间线"""
        cursor = self.conn.execute("""
            SELECT * FROM tweets 
            WHERE author = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        """, (username, limit))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def search(self, keyword: str, limit: int = 50) -> List[Dict]:
        """全文搜索"""
        cursor = self.conn.execute("""
            SELECT t.* FROM tweets t
            JOIN tweets_fts fts ON t.rowid = fts.rowid
            WHERE tweets_fts MATCH ?
            ORDER BY t.created_at DESC
            LIMIT ?
        """, (keyword, limit))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def get_latest_tweet_time(self, username: str) -> Optional[str]:
        """获取用户最新推文时间"""
        cursor = self.conn.execute("""
            SELECT created_at FROM tweets 
            WHERE author = ? 
            ORDER BY created_at DESC 
            LIMIT 1
        """, (username,))
        
        row = cursor.fetchone()
        return row[0] if row else None
    
    def save_mention(self, username: str, tweet_id: str, mentioned_at: str):
        """保存 mention 记录"""
        self.conn.execute("""
            INSERT INTO mentions (username, tweet_id, mentioned_at)
            VALUES (?, ?, ?)
        """, (username, tweet_id, mentioned_at))
        self.conn.commit()
    
    def get_unnotified_mentions(self, username: str) -> List[Dict]:
        """获取未通知的 mentions"""
        cursor = self.conn.execute("""
            SELECT m.*, t.text, t.author, t.url
            FROM mentions m
            JOIN tweets t ON m.tweet_id = t.tweet_id
            WHERE m.username = ? AND m.notified = 0
            ORDER BY m.mentioned_at DESC
        """, (username,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def mark_mentions_notified(self, mention_ids: List[int]):
        """标记 mentions 为已通知"""
        placeholders = ",".join("?" * len(mention_ids))
        self.conn.execute(
            f"UPDATE mentions SET notified = 1 WHERE id IN ({placeholders})",
            mention_ids
        )
        self.conn.commit()
    
    def stats(self) -> Dict:
        """数据库统计"""
        cursor = self.conn.execute("""
            SELECT 
                COUNT(*) as total_tweets,
                COUNT(DISTINCT author) as total_authors,
                MAX(fetched_at) as last_fetch
            FROM tweets
        """)
        
        return dict(cursor.fetchone())
    
    def close(self):
        """关闭连接"""
        self.conn.close()


# 使用示例
if __name__ == "__main__":
    db = TweetDB()
    
    # 测试保存
    test_tweet = {
        "id": "123456789",
        "url": "https://x.com/test/status/123456789",
        "author": "testuser",
        "author_name": "Test User",
        "text": "这是一条测试推文 #test",
        "likes": 100,
        "retweets": 50,
        "views": 1000,
        "created_at": "2026-03-13T14:00:00Z"
    }
    
    print("=== 测试数据库 ===")
    db.save_tweet(test_tweet)
    print("✅ 推文已保存")
    
    # 测试读取
    tweet = db.get_tweet("123456789")
    print(f"✅ 读取推文: {tweet['text'][:30]}...")
    
    # 测试搜索
    results = db.search("测试")
    print(f"✅ 搜索结果: {len(results)} 条")
    
    # 统计
    stats = db.stats()
    print(f"✅ 数据库统计: {stats}")
    
    db.close()
