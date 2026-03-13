#!/usr/bin/env python3
"""
x-tweet-fetcher 增强功能快速开始
"""

import sys
sys.path.insert(0, "..")

from performance import ConcurrentFetcher, TweetCache
from database import TweetDB
from monitoring import MonitoringPipeline, MentionFilter


def demo_performance():
    """演示性能优化"""
    print("=" * 60)
    print("1. 性能优化演示")
    print("=" * 60)
    
    # 创建缓存
    cache = TweetCache()
    print(f"✅ 缓存目录: {cache.cache_dir}")
    
    # 清理旧缓存
    cleared = cache.clear(max_age_hours=168)
    print(f"✅ 清理了 {cleared} 个过期缓存")
    
    print("\n提示：使用 ConcurrentFetcher 可以提升 10 倍速度！")
    print("示例：fetcher = ConcurrentFetcher(fetch_tweet, max_workers=10)")


def demo_database():
    """演示数据库功能"""
    print("\n" + "=" * 60)
    print("2. 数据库功能演示")
    print("=" * 60)
    
    db = TweetDB()
    stats = db.stats()
    
    print(f"✅ 数据库路径: {db.db_path}")
    print(f"✅ 总推文数: {stats['total_tweets']}")
    print(f"✅ 总作者数: {stats['total_authors']}")
    print(f"✅ 最后抓取: {stats['last_fetch']}")
    
    db.close()
    
    print("\n提示：数据库支持全文搜索和增量更新！")
    print("示例：results = db.search('关键词', limit=50)")


def demo_monitoring():
    """演示监控功能"""
    print("\n" + "=" * 60)
    print("3. 监控功能演示")
    print("=" * 60)
    
    # 示例过滤规则
    filter_rules = {
        "min_followers": 100,
        "exclude_keywords": ["spam", "bot"],
        "min_likes": 10
    }
    
    print("✅ 过滤规则配置:")
    for key, value in filter_rules.items():
        print(f"   - {key}: {value}")
    
    print("\n提示：监控支持 Webhook 和 Telegram 通知！")
    print("示例：pipeline = MonitoringPipeline(fetch_func, filter_rules, webhook_url)")


def main():
    """主函数"""
    print("\n🚀 x-tweet-fetcher 增强功能快速开始\n")
    
    demo_performance()
    demo_database()
    demo_monitoring()
    
    print("\n" + "=" * 60)
    print("📚 完整文档: enhancements/README.md")
    print("=" * 60)
    print("\n✅ 所有模块已就绪！开始使用吧！\n")


if __name__ == "__main__":
    main()
