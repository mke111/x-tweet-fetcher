#!/usr/bin/env python3
"""
x-tweet-fetcher 监控增强模块
- Webhook 推送
- 过滤规则
- 实时通知
"""

import json
import requests
from typing import List, Dict, Optional, Callable


class MentionFilter:
    """Mention 过滤器"""
    
    def __init__(self, rules: Dict):
        """
        rules = {
            "min_followers": 100,
            "exclude_keywords": ["spam", "bot"],
            "include_verified": True,
            "min_likes": 10,
            "exclude_authors": ["spammer123"],
            "min_text_length": 10
        }
        """
        self.rules = rules
    
    def filter(self, mentions: List[Dict]) -> List[Dict]:
        """应用所有过滤规则"""
        filtered = []
        
        for m in mentions:
            # 规则 1：最小粉丝数
            if m.get("author_followers", 0) < self.rules.get("min_followers", 0):
                continue
            
            # 规则 2：排除关键词
            text_lower = m.get("text", "").lower()
            if any(kw in text_lower for kw in self.rules.get("exclude_keywords", [])):
                continue
            
            # 规则 3：仅认证用户
            if self.rules.get("include_verified") and not m.get("verified"):
                continue
            
            # 规则 4：最小点赞数
            if m.get("likes", 0) < self.rules.get("min_likes", 0):
                continue
            
            # 规则 5：排除特定作者
            if m.get("author") in self.rules.get("exclude_authors", []):
                continue
            
            # 规则 6：最小文本长度
            if len(m.get("text", "")) < self.rules.get("min_text_length", 0):
                continue
            
            filtered.append(m)
        
        return filtered


class WebhookNotifier:
    """Webhook 通知器"""
    
    def __init__(self, webhook_url: str, timeout: int = 10):
        self.webhook_url = webhook_url
        self.timeout = timeout
    
    def send(self, mentions: List[Dict]) -> bool:
        """发送 Webhook 通知"""
        if not mentions:
            return True
        
        payload = {
            "event": "new_mentions",
            "count": len(mentions),
            "mentions": [
                {
                    "author": m.get("author"),
                    "author_name": m.get("author_name"),
                    "text": m.get("text", "")[:200],  # 限制长度
                    "url": m.get("url"),
                    "likes": m.get("likes", 0),
                    "created_at": m.get("created_at")
                }
                for m in mentions
            ]
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"❌ Webhook 发送失败: {e}")
            return False


class MonitoringPipeline:
    """监控流水线"""
    
    def __init__(
        self,
        fetch_func: Callable,
        filter_rules: Optional[Dict] = None,
        webhook_url: Optional[str] = None,
        telegram_notify: bool = False
    ):
        self.fetch_func = fetch_func
        self.filter = MentionFilter(filter_rules or {})
        self.webhook = WebhookNotifier(webhook_url) if webhook_url else None
        self.telegram_notify = telegram_notify
    
    def process(self, username: str) -> Dict:
        """处理监控流程"""
        # 1. 抓取 mentions
        print(f"🔍 抓取 @{username} 的 mentions...")
        mentions = self.fetch_func(username)
        
        if not mentions:
            return {"status": "no_mentions", "count": 0}
        
        print(f"✅ 发现 {len(mentions)} 条 mentions")
        
        # 2. 应用过滤规则
        filtered = self.filter.filter(mentions)
        print(f"✅ 过滤后剩余 {len(filtered)} 条")
        
        if not filtered:
            return {"status": "all_filtered", "count": 0}
        
        # 3. 发送 Webhook
        if self.webhook:
            success = self.webhook.send(filtered)
            if success:
                print(f"✅ Webhook 通知已发送")
        
        # 4. Telegram 通知
        if self.telegram_notify:
            self._send_telegram(filtered)
        
        return {
            "status": "success",
            "total": len(mentions),
            "filtered": len(filtered),
            "mentions": filtered
        }
    
    def _send_telegram(self, mentions: List[Dict]):
        """发送 Telegram 通知"""
        try:
            from message import send
            
            for m in mentions[:5]:  # 最多发 5 条
                text = (
                    f"🔔 新 Mention\n\n"
                    f"👤 @{m['author']}\n"
                    f"💬 {m['text'][:100]}...\n"
                    f"❤️ {m.get('likes', 0)} | 🔁 {m.get('retweets', 0)}\n\n"
                    f"🔗 {m['url']}"
                )
                
                send(
                    action="send",
                    channel="telegram",
                    message=text
                )
        except Exception as e:
            print(f"❌ Telegram 通知失败: {e}")


# 使用示例
if __name__ == "__main__":
    # 模拟 fetch 函数
    def mock_fetch(username):
        return [
            {
                "author": "user1",
                "author_name": "User 1",
                "text": "Great post! @testuser",
                "url": "https://x.com/user1/status/1",
                "likes": 50,
                "author_followers": 500,
                "verified": False
            },
            {
                "author": "spammer",
                "author_name": "Spammer",
                "text": "spam spam spam @testuser",
                "url": "https://x.com/spammer/status/2",
                "likes": 0,
                "author_followers": 10,
                "verified": False
            },
            {
                "author": "user2",
                "author_name": "User 2",
                "text": "Interesting! @testuser",
                "url": "https://x.com/user2/status/3",
                "likes": 100,
                "author_followers": 1000,
                "verified": True
            }
        ]
    
    # 测试监控流水线
    filter_rules = {
        "min_followers": 100,
        "exclude_keywords": ["spam"],
        "min_likes": 10
    }
    
    pipeline = MonitoringPipeline(
        fetch_func=mock_fetch,
        filter_rules=filter_rules
    )
    
    print("=== 测试监控流水线 ===")
    result = pipeline.process("testuser")
    print(f"\n结果: {result}")
