"""
FIFA Predict 2026 - 搜索模块
支持Tavily和Serper.dev免费搜索API
"""

import json
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any
from datetime import datetime


@dataclass
class SearchResult:
    """搜索结果"""
    title: str
    url: str
    snippet: str
    score: Optional[float] = None
    published_date: Optional[str] = None


@dataclass
class SearchResponse:
    """搜索响应"""
    query: str
    results: List[SearchResult]
    source: str
    timestamp: str = None
    total_results: int = 0
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()
        if self.total_results == 0:
            self.total_results = len(self.results)


class SearchService:
    """
    搜索服务
    支持Tavily和Serper.dev两种搜索API
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化搜索服务
        
        Args:
            config: 配置信息，包含API密钥
        """
        self.config = config or {}
        
        # API密钥
        self.tavily_api_key = self.config.get("tavily_api_key", "")
        self.serper_api_key = self.config.get("serper_api_key", "")
        
        # 请求头
        self.tavily_headers = {
            "Content-Type": "application/json"
        }
        
        self.serper_headers = {
            "Content-Type": "application/json",
            "X-API-KEY": self.serper_api_key
        }
    
    # ==================== Tavily搜索 ====================
    
    async def search_tavily(
        self, 
        query: str, 
        max_results: int = 5,
        search_depth: str = "basic"
    ) -> Optional[SearchResponse]:
        """
        使用Tavily API进行搜索
        
        Args:
            query: 搜索查询
            max_results: 最大结果数
            search_depth: 搜索深度 (basic/advanced)
            
        Returns:
            搜索响应
        """
        try:
            url = "https://api.tavily.com/search"
            
            payload = {
                "api_key": self.tavily_api_key,
                "query": query,
                "max_results": max_results,
                "search_depth": search_depth,
                "include_answer": True,
                "include_raw_content": False
            }
            
            print(f"[Tavily] 正在搜索: {query[:50]}...")
            
            # 注意：实际实现需要使用httpx发送请求
            # async with httpx.AsyncClient() as client:
            #     response = await client.post(url, json=payload, headers=self.tavily_headers)
            #     data = response.json()
            
            # 模拟返回数据
            results = [
                SearchResult(
                    title="世界杯最新伤停信息",
                    url="https://example.com/news1",
                    snippet="巴西主力前锋内马尔因伤缺席训练...",
                    score=0.95
                ),
                SearchResult(
                    title="世界杯天气预报",
                    url="https://example.com/weather",
                    snippet="比赛当天卢塞尔体育场气温约32°C...",
                    score=0.88
                )
            ]
            
            return SearchResponse(
                query=query,
                results=results,
                source="tavily"
            )
            
        except Exception as e:
            print(f"[Tavily] 搜索失败: {e}")
            return None
    
    # ==================== Serper.dev搜索 ====================
    
    async def search_serper(
        self, 
        query: str, 
        max_results: int = 5,
        country: str = "CN",
        language: str = "zh"
    ) -> Optional[SearchResponse]:
        """
        使用Serper.dev API进行搜索（Google搜索）
        
        Args:
            query: 搜索查询
            max_results: 最大结果数
            country: 国家代码
            language: 语言代码
            
        Returns:
            搜索响应
        """
        try:
            url = "https://google.serper.dev/search"
            
            payload = {
                "q": query,
                "num": max_results,
                "gl": country,
                "hl": language
            }
            
            print(f"[Serper] 正在搜索: {query[:50]}...")
            
            # 注意：实际实现需要使用httpx发送请求
            # async with httpx.AsyncClient() as client:
            #     response = await client.post(url, json=payload, headers=self.serper_headers)
            #     data = response.json()
            
            # 模拟返回数据
            results = [
                SearchResult(
                    title="世界杯积分榜分析",
                    url="https://example.com/standings",
                    snippet="目前A组巴西两战全胜积6分...",
                    score=0.92
                ),
                SearchResult(
                    title="世界杯裁判执法风格",
                    url="https://example.com/referee",
                    snippet="本场比赛主裁判来自西班牙...",
                    score=0.85
                )
            ]
            
            return SearchResponse(
                query=query,
                results=results,
                source="serper"
            )
            
        except Exception as e:
            print(f"[Serper] 搜索失败: {e}")
            return None
    
    # ==================== 综合搜索 ====================
    
    async def search(
        self, 
        query: str, 
        primary_source: str = "tavily",
        max_results: int = 5
    ) -> Optional[SearchResponse]:
        """
        综合搜索（带兜底机制）
        
        Args:
            query: 搜索查询
            primary_source: 主要搜索源
            max_results: 最大结果数
            
        Returns:
            搜索响应
        """
        # 按优先级尝试搜索
        sources = [
            ("tavily", self.search_tavily),
            ("serper", self.search_serper)
        ]
        
        # 调整顺序
        if primary_source != "tavily":
            sources.insert(0, (primary_source, self.search_serper))
        
        for source_name, search_func in sources:
            try:
                response = await search_func(query, max_results)
                if response and response.results:
                    print(f"[成功] 从 {source_name} 获取到 {len(response.results)} 条结果")
                    return response
            except Exception as e:
                print(f"[失败] {source_name} 搜索失败: {e}")
                continue
        
        print(f"[警告] 所有搜索源都无法完成查询: {query[:50]}")
        return None
    
    # ==================== 专项搜索 ====================
    
    async def search_injury_news(
        self, 
        team_name: str, 
        max_results: int = 3
    ) -> Optional[SearchResponse]:
        """
        搜索球队伤停新闻
        
        Args:
            team_name: 球队名称
            max_results: 最大结果数
            
        Returns:
            搜索响应
        """
        query = f"{team_name} 世界杯 伤停 伤病 最新消息"
        return await self.search(query, max_results=max_results)
    
    async def search_weather(
        self, 
        venue: str, 
        match_time: str,
        max_results: int = 3
    ) -> Optional[SearchResponse]:
        """
        搜索比赛场地天气
        
        Args:
            venue: 比赛场地
            match_time: 比赛时间
            max_results: 最大结果数
            
        Returns:
            搜索响应
        """
        query = f"{venue} {match_time} 天气预报 温度"
        return await self.search(query, max_results=max_results)
    
    async def search_motivation(
        self, 
        team_name: str, 
        group_name: str,
        standings: str,
        max_results: int = 3
    ) -> Optional[SearchResponse]:
        """
        搜索球队战意分析
        
        Args:
            team_name: 球队名称
            group_name: 小组名称
            standings: 当前积分情况
            max_results: 最大结果数
            
        Returns:
            搜索响应
        """
        query = f"{team_name} {group_name} 积分 {standings} 战意 出线形势分析"
        return await self.search(query, max_results=max_results)
    
    async def search_referee(
        self, 
        referee_name: str,
        max_results: int = 3
    ) -> Optional[SearchResponse]:
        """
        搜索裁判信息
        
        Args:
            referee_name: 裁判姓名
            max_results: 最大结果数
            
        Returns:
            搜索响应
        """
        query = f"{referee_name} 裁判 执法风格 红黄牌 历史"
        return await self.search(query, max_results=max_results)
    
    # ==================== 批量搜索 ====================
    
    async def search_match_factors(
        self,
        home_team: str,
        away_team: str,
        venue: str,
        match_time: str,
        group_name: str = None,
        standings: str = None
    ) -> Dict[str, Optional[SearchResponse]]:
        """
        批量搜索比赛相关因素
        
        Args:
            home_team: 主队名称
            away_team: 客队名称
            venue: 比赛场地
            match_time: 比赛时间
            group_name: 小组名称
            standings: 积分情况
            
        Returns:
            各因素的搜索结果
        """
        results = {}
        
        # 搜索主队伤停
        results["home_injury"] = await self.search_injury_news(home_team)
        
        # 搜索客队伤停
        results["away_injury"] = await self.search_injury_news(away_team)
        
        # 搜索天气
        results["weather"] = await self.search_weather(venue, match_time)
        
        # 搜索战意（如果有积分信息）
        if group_name and standings:
            results["home_motivation"] = await self.search_motivation(
                home_team, group_name, standings
            )
            results["away_motivation"] = await self.search_motivation(
                away_team, group_name, standings
            )
        
        return results
    
    # ==================== 工具方法 ====================
    
    def format_search_results(self, response: SearchResponse) -> str:
        """
        格式化搜索结果为文本
        
        Args:
            response: 搜索响应
            
        Returns:
            格式化的文本
        """
        if not response or not response.results:
            return "未找到相关结果"
        
        lines = [f"搜索查询: {response.query}"]
        lines.append(f"数据来源: {response.source}")
        lines.append(f"结果数量: {response.total_results}")
        lines.append("-" * 50)
        
        for i, result in enumerate(response.results, 1):
            lines.append(f"\n{i}. {result.title}")
            lines.append(f"   链接: {result.url}")
            lines.append(f"   摘要: {result.snippet}")
            if result.score:
                lines.append(f"   相关度: {result.score:.2f}")
        
        return "\n".join(lines)
    
    def results_to_context(self, response: SearchResponse) -> str:
        """
        将搜索结果转换为LLM上下文
        
        Args:
            response: 搜索响应
            
        Returns:
            LLM上下文文本
        """
        if not response or not response.results:
            return ""
        
        context_parts = []
        for result in response.results:
            context_parts.append(f"[{result.title}] {result.snippet}")
        
        return "\n".join(context_parts)


# ==================== 使用示例 ====================

async def main():
    """示例：搜索比赛相关信息"""
    
    # 初始化搜索服务
    search_service = SearchService(config={
        "tavily_api_key": "YOUR_TAVILY_API_KEY",
        "serper_api_key": "YOUR_SERPER_API_KEY"
    })
    
    # 搜索伤停新闻
    injury_news = await search_service.search_injury_news("巴西")
    if injury_news:
        print("=== 巴西伤停新闻 ===")
        print(search_service.format_search_results(injury_news))
    
    # 搜索天气
    weather = await search_service.search_weather(
        "卢塞尔体育场", 
        "2026-06-20"
    )
    if weather:
        print("\n=== 天气预报 ===")
        print(search_service.format_search_results(weather))
    
    # 批量搜索比赛因素
    match_factors = await search_service.search_match_factors(
        home_team="巴西",
        away_team="德国",
        venue="卢塞尔体育场",
        match_time="2026-06-20T03:00:00",
        group_name="A",
        standings="巴西6分，德国3分"
    )
    
    print("\n=== 比赛因素搜索结果 ===")
    for factor, response in match_factors.items():
        if response:
            print(f"\n{factor}:")
            print(f"  结果数量: {response.total_results}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
