import json
import time
from typing import Dict, List, Optional
import os
import hashlib

from config import Config
from utils.logger import setup_logger

# 配置日志
logger = setup_logger("KnowledgeAgent", log_level=Config.LOG_LEVEL)

class KnowledgeAgent:
    """知识库智能体"""
    
    def __init__(self, data_dir: str = None):
        """初始化知识库智能体"""
        if data_dir is None:
            data_dir = Config.RAG_DIR
        self.data_dir = data_dir
        self.fund_data = {}
        self.announcements = {}
        self.news = {}
        self.cache_ttl = 3600  # 缓存过期时间（秒）
        
        # 创建数据目录
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(os.path.join(self.data_dir, "funds"), exist_ok=True)
        os.makedirs(os.path.join(self.data_dir, "announcements"), exist_ok=True)
        os.makedirs(os.path.join(self.data_dir, "news"), exist_ok=True)
        
        # 加载现有数据
        self._load_data()
    
    def _load_data(self):
        """加载现有数据"""
        # 加载基金数据
        fund_dir = os.path.join(self.data_dir, "funds")
        for file in os.listdir(fund_dir):
            if file.endswith(".json"):
                fund_code = file[:-5]
                file_path = os.path.join(fund_dir, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self.fund_data[fund_code] = data
                except Exception as e:
                    logger.error(f"加载基金数据失败 {fund_code}: {e}")
        
        logger.info(f"加载了 {len(self.fund_data)} 个基金的数据")
    
    def add_fund_data(self, fund_code: str, data: Dict):
        """添加基金数据"""
        # 生成数据哈希，用于去重
        data_hash = self._generate_hash(data)
        
        # 检查是否存在相同数据
        if fund_code in self.fund_data:
            existing_data = self.fund_data[fund_code]
            if existing_data.get("hash") == data_hash:
                logger.debug(f"基金数据已存在，跳过: {fund_code}")
                return False
        
        # 添加数据
        fund_info = {
            "fund_code": fund_code,
            "data": data,
            "hash": data_hash,
            "timestamp": time.time()
        }
        
        self.fund_data[fund_code] = fund_info
        
        # 保存到文件
        file_path = os.path.join(self.data_dir, "funds", f"{fund_code}.json")
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(fund_info, f, ensure_ascii=False, indent=2)
            logger.info(f"添加基金数据: {fund_code}")
            return True
        except Exception as e:
            logger.error(f"保存基金数据失败: {e}")
            return False
    
    def add_announcement(self, fund_code: str, announcement: Dict):
        """添加基金公告"""
        # 生成公告哈希，用于去重
        announcement_hash = self._generate_hash(announcement)
        
        # 检查是否存在相同公告
        if fund_code in self.announcements:
            for existing_ann in self.announcements[fund_code]:
                if existing_ann.get("hash") == announcement_hash:
                    logger.debug(f"公告已存在，跳过: {fund_code}")
                    return False
        
        # 添加公告
        ann_info = {
            "fund_code": fund_code,
            "announcement": announcement,
            "hash": announcement_hash,
            "timestamp": time.time()
        }
        
        if fund_code not in self.announcements:
            self.announcements[fund_code] = []
        self.announcements[fund_code].append(ann_info)
        
        # 保存到文件
        file_path = os.path.join(self.data_dir, "announcements", f"{fund_code}.json")
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.announcements[fund_code], f, ensure_ascii=False, indent=2)
            logger.info(f"添加基金公告: {fund_code}")
            return True
        except Exception as e:
            logger.error(f"保存公告失败: {e}")
            return False
    
    def add_news(self, fund_code: str, news_item: Dict):
        """添加基金新闻"""
        # 生成新闻哈希，用于去重
        news_hash = self._generate_hash(news_item)
        
        # 检查是否存在相同新闻
        if fund_code in self.news:
            for existing_news in self.news[fund_code]:
                if existing_news.get("hash") == news_hash:
                    logger.debug(f"新闻已存在，跳过: {fund_code}")
                    return False
        
        # 添加新闻
        news_info = {
            "fund_code": fund_code,
            "news": news_item,
            "hash": news_hash,
            "timestamp": time.time()
        }
        
        if fund_code not in self.news:
            self.news[fund_code] = []
        self.news[fund_code].append(news_info)
        
        # 保存到文件
        file_path = os.path.join(self.data_dir, "news", f"{fund_code}.json")
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.news[fund_code], f, ensure_ascii=False, indent=2)
            logger.info(f"添加基金新闻: {fund_code}")
            return True
        except Exception as e:
            logger.error(f"保存新闻失败: {e}")
            return False
    
    def get_fund_data(self, fund_code: str) -> Optional[Dict]:
        """获取基金数据"""
        if fund_code in self.fund_data:
            fund_info = self.fund_data[fund_code]
            # 检查数据是否过期
            if time.time() - fund_info["timestamp"] < self.cache_ttl:
                return fund_info["data"]
            else:
                logger.debug(f"基金数据已过期: {fund_code}")
                return None
        return None
    
    def get_announcements(self, fund_code: str) -> List[Dict]:
        """获取基金公告"""
        if fund_code in self.announcements:
            return [ann["announcement"] for ann in self.announcements[fund_code]]
        return []
    
    def get_news(self, fund_code: str) -> List[Dict]:
        """获取基金新闻"""
        if fund_code in self.news:
            return [news["news"] for news in self.news[fund_code]]
        return []
    
    def search_fund(self, query: str) -> List[Dict]:
        """搜索基金"""
        results = []
        
        # 简单的关键词搜索
        for fund_code, fund_info in self.fund_data.items():
            fund_data = fund_info["data"]
            # 搜索基金名称、代码等
            if query in fund_code or any(query in str(value) for value in fund_data.values()):
                results.append({
                    "fund_code": fund_code,
                    "data": fund_data
                })
        
        return results
    
    def clean_expired_data(self):
        """清理过期数据"""
        expired_count = 0
        
        # 清理过期基金数据
        expired_funds = []
        for fund_code, fund_info in self.fund_data.items():
            if time.time() - fund_info["timestamp"] > self.cache_ttl:
                expired_funds.append(fund_code)
        
        for fund_code in expired_funds:
            del self.fund_data[fund_code]
            # 删除文件
            file_path = os.path.join(self.data_dir, "funds", f"{fund_code}.json")
            if os.path.exists(file_path):
                os.remove(file_path)
            expired_count += 1
        
        logger.info(f"清理了 {expired_count} 个过期基金数据")
        return expired_count
    
    def _generate_hash(self, data: Dict) -> str:
        """生成数据哈希"""
        data_str = json.dumps(data, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(data_str.encode('utf-8')).hexdigest()
    
    def get_stats(self) -> Dict:
        """获取知识库统计信息"""
        return {
            "fund_count": len(self.fund_data),
            "announcement_count": sum(len(anns) for anns in self.announcements.values()),
            "news_count": sum(len(news) for news in self.news.values()),
            "data_dir": self.data_dir
        }

# 测试代码
if __name__ == "__main__":
    agent = KnowledgeAgent()
    
    # 添加基金数据
    fund_data = {
        "fund_name": "易方达蓝筹精选",
        "net_value": "1.5678",
        "day_growth": "1.23",
        "date": "2024-01-01"
    }
    agent.add_fund_data("005827", fund_data)
    
    # 添加公告
    announcement = {
        "title": "基金净值更新公告",
        "content": "易方达蓝筹精选基金净值已更新",
        "date": "2024-01-01"
    }
    agent.add_announcement("005827", announcement)
    
    # 添加新闻
    news = {
        "title": "易方达蓝筹精选表现优异",
        "content": "易方达蓝筹精选基金近期表现优异",
        "source": "东方财富网",
        "date": "2024-01-01"
    }
    agent.add_news("005827", news)
    
    # 获取数据
    print("基金数据:", agent.get_fund_data("005827"))
    print("公告:", agent.get_announcements("005827"))
    print("新闻:", agent.get_news("005827"))
    
    # 搜索基金
    print("搜索结果:", agent.search_fund("易方达"))
    
    # 获取统计信息
    print("统计信息:", agent.get_stats())