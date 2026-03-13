#!/usr/bin/env python3
"""
真实场景测试：抓取真实推文
"""

import sys
import time
sys.path.insert(0, "scripts")
sys.path.insert(0, "enhancements")

from performance import ConcurrentFetcher, TweetCache
from database import TweetDB


def fetch_tweet_simple(url):
    """简化版 fetch_tweet（用于测试）"""
    import urllib.request
    import json
    
    # 转换为 FxTwitter URL
    fx_url = url.replace("x.com", "fxtwitter.com").replace("twitter.com", "fxtwitter.com")
    
    try:
        req = urllib.request.Request(fx_url)
        req.add_header("User-Agent", "Mozilla/5.0")
        
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read())
            tweet = data.get("tweet", {})
            
            return {
                "id": url.split("/")[-1],
                "url": url,
                "author": tweet.get("author", {}).get("screen_name", ""),
                "text": tweet.get("text", ""),
                "likes": tweet.get("likes", 0),
                "retweets": tweet.get("retweets", 0),
                "views": tweet.get("views", 0),
                "created_at": tweet.get("created_at", "")
            }
    except Exception as e:
        return {"url": url, "error": str(e)}


def test_real_tweets():
    """测试真实推文抓取"""
    print("=" * 60)
    print("真实场景测试：抓取真实推文")
    print("=" * 60)
    
    # 测试 URL（使用公开的推文）
    test_urls = [
        "https://x.com/elonmusk/status/1767890123456789012",  # 示例
        "https://x.com/OpenAI/status/1767890123456789013",
        "https://x.com/sama/status/1767890123456789014"
    ]
    
    # 创建增强版抓取器
    cache = TweetCache()
    db = TweetDB()
    fetcher = ConcurrentFetcher(fetch_tweet_simple, max_workers=3)
    
    print(f"\n测试抓取 {len(test_urls)} 条推文...")
    
    # 第一次抓取（无缓存）
    start = time.time()
    results = fetcher.fetch_batch(test_urls, use_cache=False, show_progress=True)
    elapsed_no_cache = time.time() - start
    
    print(f"\n✅ 无缓存耗时: {elapsed_no_cache:.2f}秒")
    
    # 保存到数据库
    saved = 0
    for result in results:
        if not result.get("error"):
            db.save_tweet(result)
            saved += 1
    
    print(f"✅ 保存到数据库: {saved} 条")
    
    # 第二次抓取（有缓存）
    start = time.time()
    results_cached = fetcher.fetch_batch(test_urls, use_cache=True, show_progress=False)
    elapsed_cached = time.time() - start
    
    print(f"✅ 有缓存耗时: {elapsed_cached:.2f}秒")
    
    if elapsed_no_cache > 0:
        speedup = elapsed_no_cache / elapsed_cached
        print(f"✅ 缓存加速: {speedup:.1f}x")
    
    # 数据库统计
    stats = db.stats()
    print(f"\n数据库统计:")
    print(f"  - 总推文: {stats['total_tweets']}")
    print(f"  - 总作者: {stats['total_authors']}")
    
    db.close()
    print()


if __name__ == "__main__":
    print("\n🚀 开始真实场景测试\n")
    
    try:
        test_real_tweets()
        print("=" * 60)
        print("✅ 真实场景测试完成！")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
