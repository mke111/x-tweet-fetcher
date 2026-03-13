#!/usr/bin/env python3
"""
x-tweet-fetcher 性能优化模块
- 并发抓取
- 本地缓存
- 批量处理
"""

import hashlib
import pickle
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Dict, Optional, Callable


class TweetCache:
    """本地缓存管理"""
    
    def __init__(self, cache_dir="~/.openclaw/workspace/.tweet_cache"):
        self.cache_dir = Path(cache_dir).expanduser()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_cache_path(self, url: str) -> Path:
        """URL → 缓存文件路径"""
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return self.cache_dir / f"{url_hash}.pkl"
    
    def get(self, url: str, max_age_hours: int = 24) -> Optional[Dict]:
        """从缓存读取"""
        cache_path = self._get_cache_path(url)
        
        if not cache_path.exists():
            return None
        
        # 检查缓存是否过期
        age = time.time() - cache_path.stat().st_mtime
        if age > max_age_hours * 3600:
            cache_path.unlink()  # 删除过期缓存
            return None
        
        try:
            with open(cache_path, "rb") as f:
                return pickle.load(f)
        except Exception:
            return None
    
    def set(self, url: str, data: Dict):
        """写入缓存"""
        cache_path = self._get_cache_path(url)
        try:
            with open(cache_path, "wb") as f:
                pickle.dump(data, f)
        except Exception as e:
            print(f"⚠️ 缓存写入失败: {e}")
    
    def clear(self, max_age_hours: int = 168):
        """清理过期缓存（默认 7 天）"""
        now = time.time()
        cleared = 0
        
        for cache_file in self.cache_dir.glob("*.pkl"):
            age = now - cache_file.stat().st_mtime
            if age > max_age_hours * 3600:
                cache_file.unlink()
                cleared += 1
        
        return cleared


class ConcurrentFetcher:
    """并发抓取器"""
    
    def __init__(self, fetch_func: Callable, max_workers: int = 10):
        self.fetch_func = fetch_func
        self.max_workers = max_workers
        self.cache = TweetCache()
    
    def fetch_with_cache(self, url: str, use_cache: bool = True) -> Dict:
        """带缓存的抓取"""
        if use_cache:
            cached = self.cache.get(url)
            if cached:
                return cached
        
        # 缓存未命中，抓取
        data = self.fetch_func(url)
        
        if use_cache and data and not data.get("error"):
            self.cache.set(url, data)
        
        return data
    
    def fetch_batch(
        self, 
        urls: List[str], 
        use_cache: bool = True,
        show_progress: bool = True
    ) -> List[Dict]:
        """批量并发抓取"""
        results = []
        total = len(urls)
        completed = 0
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_url = {
                executor.submit(self.fetch_with_cache, url, use_cache): url
                for url in urls
            }
            
            # 收集结果
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                completed += 1
                
                try:
                    result = future.result(timeout=30)
                    results.append(result)
                    
                    if show_progress:
                        print(f"✅ [{completed}/{total}] {url[:50]}...")
                
                except Exception as e:
                    print(f"❌ [{completed}/{total}] {url[:50]}... 失败: {e}")
                    results.append({"url": url, "error": str(e)})
        
        return results


# 使用示例
if __name__ == "__main__":
    # 模拟 fetch 函数
    def mock_fetch(url):
        import time
        time.sleep(1)  # 模拟网络延迟
        return {"url": url, "text": "测试推文"}
    
    # 测试并发抓取
    fetcher = ConcurrentFetcher(mock_fetch, max_workers=5)
    urls = [f"https://x.com/test/status/{i}" for i in range(20)]
    
    print("=== 测试并发抓取 ===")
    start = time.time()
    results = fetcher.fetch_batch(urls)
    elapsed = time.time() - start
    
    print(f"\n完成！耗时: {elapsed:.2f}秒")
    print(f"成功: {len([r for r in results if not r.get('error')])}")
    print(f"失败: {len([r for r in results if r.get('error')])}")
