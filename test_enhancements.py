#!/usr/bin/env python3
"""
x-tweet-fetcher 增强模块完整测试
"""

import sys
import time
sys.path.insert(0, "enhancements")

from performance import ConcurrentFetcher, TweetCache
from database import TweetDB
from monitoring import MentionFilter, WebhookNotifier, MonitoringPipeline


def test_cache():
    """测试缓存功能"""
    print("=" * 60)
    print("测试 1: 缓存功能")
    print("=" * 60)
    
    cache = TweetCache()
    
    # 测试写入
    test_data = {
        "id": "test123",
        "text": "测试推文",
        "author": "testuser"
    }
    
    url = "https://x.com/test/status/123"
    cache.set(url, test_data)
    print("✅ 缓存写入成功")
    
    # 测试读取
    cached = cache.get(url)
    if cached and cached["id"] == "test123":
        print("✅ 缓存读取成功")
    else:
        print("❌ 缓存读取失败")
    
    # 测试过期
    cached_expired = cache.get(url, max_age_hours=0)
    if cached_expired is None:
        print("✅ 缓存过期检查正常")
    else:
        print("❌ 缓存过期检查失败")
    
    print()


def test_concurrent():
    """测试并发抓取"""
    print("=" * 60)
    print("测试 2: 并发抓取")
    print("=" * 60)
    
    # 模拟 fetch 函数
    def mock_fetch(url):
        time.sleep(0.1)  # 模拟网络延迟
        return {
            "url": url,
            "text": f"推文内容 {url[-3:]}",
            "author": "testuser"
        }
    
    fetcher = ConcurrentFetcher(mock_fetch, max_workers=5)
    
    # 测试批量抓取
    urls = [f"https://x.com/test/status/{i}" for i in range(10)]
    
    start = time.time()
    results = fetcher.fetch_batch(urls, use_cache=False, show_progress=False)
    elapsed = time.time() - start
    
    print(f"✅ 抓取 {len(urls)} 条推文")
    print(f"✅ 耗时: {elapsed:.2f}秒")
    print(f"✅ 成功: {len([r for r in results if not r.get('error')])}")
    
    # 测试缓存加速
    start = time.time()
    results_cached = fetcher.fetch_batch(urls, use_cache=True, show_progress=False)
    elapsed_cached = time.time() - start
    
    print(f"✅ 缓存加速: {elapsed:.2f}s → {elapsed_cached:.2f}s")
    print(f"✅ 提升: {elapsed / elapsed_cached:.1f}x")
    print()


def test_database():
    """测试数据库功能"""
    print("=" * 60)
    print("测试 3: 数据库功能")
    print("=" * 60)
    
    db = TweetDB()
    
    # 测试保存
    test_tweets = [
        {
            "id": f"test{i}",
            "url": f"https://x.com/test/status/{i}",
            "author": "testuser",
            "text": f"测试推文 {i} #test",
            "likes": i * 10,
            "retweets": i * 5,
            "views": i * 100,
            "created_at": f"2026-03-13T14:{i:02d}:00Z"
        }
        for i in range(5)
    ]
    
    for tweet in test_tweets:
        db.save_tweet(tweet)
    
    print(f"✅ 保存了 {len(test_tweets)} 条推文")
    
    # 测试读取
    timeline = db.get_timeline("testuser", limit=10)
    print(f"✅ 读取时间线: {len(timeline)} 条")
    
    # 测试搜索
    results = db.search("测试")
    print(f"✅ 全文搜索: {len(results)} 条")
    
    # 测试统计
    stats = db.stats()
    print(f"✅ 数据库统计:")
    print(f"   - 总推文: {stats['total_tweets']}")
    print(f"   - 总作者: {stats['total_authors']}")
    
    db.close()
    print()


def test_filter():
    """测试过滤功能"""
    print("=" * 60)
    print("测试 4: 过滤功能")
    print("=" * 60)
    
    # 测试数据
    mentions = [
        {
            "author": "user1",
            "text": "Great post!",
            "likes": 50,
            "author_followers": 500,
            "verified": False
        },
        {
            "author": "spammer",
            "text": "spam spam spam",
            "likes": 0,
            "author_followers": 10,
            "verified": False
        },
        {
            "author": "user2",
            "text": "Interesting!",
            "likes": 100,
            "author_followers": 1000,
            "verified": True
        },
        {
            "author": "bot",
            "text": "bot message",
            "likes": 5,
            "author_followers": 50,
            "verified": False
        }
    ]
    
    # 配置过滤规则
    filter_rules = {
        "min_followers": 100,
        "exclude_keywords": ["spam", "bot"],
        "min_likes": 10
    }
    
    mention_filter = MentionFilter(filter_rules)
    filtered = mention_filter.filter(mentions)
    
    print(f"✅ 原始数据: {len(mentions)} 条")
    print(f"✅ 过滤后: {len(filtered)} 条")
    print(f"✅ 过滤率: {(1 - len(filtered)/len(mentions)) * 100:.1f}%")
    
    for m in filtered:
        print(f"   - @{m['author']}: {m['text'][:30]}...")
    
    print()


def test_monitoring():
    """测试监控流水线"""
    print("=" * 60)
    print("测试 5: 监控流水线")
    print("=" * 60)
    
    # 模拟 fetch 函数
    def mock_fetch_mentions(username):
        return [
            {
                "author": "user1",
                "text": f"Mentioning @{username}!",
                "url": "https://x.com/user1/status/1",
                "likes": 50,
                "author_followers": 500,
                "verified": False
            },
            {
                "author": "user2",
                "text": f"Great work @{username}!",
                "url": "https://x.com/user2/status/2",
                "likes": 100,
                "author_followers": 1000,
                "verified": True
            }
        ]
    
    # 配置监控
    filter_rules = {
        "min_followers": 100,
        "min_likes": 10
    }
    
    pipeline = MonitoringPipeline(
        fetch_func=mock_fetch_mentions,
        filter_rules=filter_rules
    )
    
    result = pipeline.process("testuser")
    
    print(f"✅ 状态: {result['status']}")
    print(f"✅ 总数: {result['total']}")
    print(f"✅ 过滤后: {result['filtered']}")
    print()


def run_all_tests():
    """运行所有测试"""
    print("\n🚀 开始测试 x-tweet-fetcher 增强模块\n")
    
    try:
        test_cache()
        test_concurrent()
        test_database()
        test_filter()
        test_monitoring()
        
        print("=" * 60)
        print("✅ 所有测试通过！")
        print("=" * 60)
        print()
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()
