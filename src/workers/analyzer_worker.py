"""
FIFA Predict 2026 - AI分析Worker
负责调用AI进行比赛预测分析
"""

from typing import Any, Dict, List
from datetime import datetime

from ai_analyzer import AIAnalyzer, AIAnalysisResult
from storage import Storage


class AIAnalyzerWorker:
    """
    AI分析Worker
    处理比赛预测分析任务
    """
    
    def __init__(self, env: Any):
        """
        初始化Worker
        
        Args:
            env: Cloudflare Workers环境变量
        """
        self.env = env
        
        # 初始化存储
        self.storage = Storage(db=env.DB, kv=env.CACHE)
        
        # 初始化AI分析器
        self.analyzer = AIAnalyzer(config={
            "longcat_api_key": env.LONGCAT_API_KEY,
            "longcat_api_url": "https://api.longcat.chat/openai/v1",
            "longcat_model": "LongCat-2.0-Preview",
            "tavily_api_key": env.TAVILY_API_KEY,
            "serper_api_key": env.SERPER_API_KEY
        })
    
    async def analyze_single_match(self, match_id: str) -> dict:
        """
        分析单场比赛
        
        Args:
            match_id: 比赛ID
            
        Returns:
            分析结果
        """
        print(f"\n[{datetime.now()}] 开始分析比赛 {match_id}...")
        
        try:
            # 获取比赛信息
            match = await self.storage.get_match(match_id)
            if not match:
                return {
                    "success": False,
                    "message": f"未找到比赛 {match_id}"
                }
            
            # 获取球队信息
            home_team = await self.storage.get_team(match["home_team"])
            away_team = await self.storage.get_team(match["away_team"])
            
            # 获取最新赔率
            odds = await self.storage.get_latest_odds(match_id)
            
            # 准备参数
            home_elo = home_team.get("elo_rating", 1500) if home_team else 1500
            away_elo = away_team.get("elo_rating", 1500) if away_team else 1500
            
            # 使用默认值（实际应该从球队数据中获取）
            home_attack = 2.0
            home_defense = 2.0
            away_attack = 2.0
            away_defense = 2.0
            
            odds_tuple = (
                odds.get("home_win_odds", 2.0) if odds else 2.0,
                odds.get("draw_odds", 3.0) if odds else 3.0,
                odds.get("away_win_odds", 3.0) if odds else 3.0
            )
            
            match_info = {
                "match_time": match.get("match_time"),
                "venue": match.get("venue"),
                "group_name": match.get("group_name"),
                "stage": match.get("stage")
            }
            
            # 执行分析
            result = await self.analyzer.analyze_match(
                match_id=match_id,
                home_team=match["home_team"],
                away_team=match["away_team"],
                home_elo=home_elo,
                away_elo=away_elo,
                home_attack=home_attack,
                home_defense=home_defense,
                away_attack=away_attack,
                away_defense=away_defense,
                odds=odds_tuple,
                match_info=match_info
            )
            
            if result:
                # 存储分析结果
                await self._save_analysis_result(result)
                
                return {
                    "success": True,
                    "match_id": match_id,
                    "predicted_result": result.predicted_result,
                    "confidence_level": result.confidence_level,
                    "overall_score": result.overall_score,
                    "ai_home_win_prob": result.ai_home_win_prob,
                    "ai_draw_prob": result.ai_draw_prob,
                    "ai_away_win_prob": result.ai_away_win_prob
                }
            else:
                return {
                    "success": False,
                    "message": f"分析比赛 {match_id} 失败"
                }
                
        except Exception as e:
            print(f"[失败] 分析比赛 {match_id} 出错: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def analyze_pending_matches(self) -> dict:
        """
        分析所有待分析的比赛
        
        Returns:
            执行结果
        """
        print(f"\n[{datetime.now()}] 开始批量分析待处理比赛...")
        
        try:
            # 获取所有待分析的比赛
            # 这里假设status='pending'表示需要分析
            matches = await self.storage.get_all_matches(status="pending")
            
            if not matches:
                return {
                    "success": True,
                    "message": "没有待分析的比赛",
                    "analyzed_count": 0
                }
            
            analyzed_count = 0
            failed_count = 0
            
            for match in matches:
                match_id = match["match_id"]
                
                # 检查是否已有最新分析
                existing = await self.storage.get_latest_prediction(match_id)
                if existing:
                    # 如果已有分析且分析时间在24小时内，跳过
                    # 实际实现应该检查时间戳
                    print(f"  跳过比赛 {match_id}（已有最新分析）")
                    continue
                
                # 执行分析
                result = await self.analyze_single_match(match_id)
                
                if result["success"]:
                    analyzed_count += 1
                else:
                    failed_count += 1
            
            return {
                "success": True,
                "message": f"分析完成：成功 {analyzed_count} 场，失败 {failed_count} 场",
                "analyzed_count": analyzed_count,
                "failed_count": failed_count,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"[失败] 批量分析出错: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def reanalyze_match(self, match_id: str) -> dict:
        """
        重新分析比赛
        
        Args:
            match_id: 比赛ID
            
        Returns:
            分析结果
        """
        print(f"\n[{datetime.now()}] 重新分析比赛 {match_id}...")
        
        # 清除现有分析缓存
        await self.storage.cache_delete(f"prediction:{match_id}")
        
        # 重新分析
        return await self.analyze_single_match(match_id)
    
    async def _save_analysis_result(self, result: AIAnalysisResult) -> bool:
        """
        保存分析结果
        
        Args:
            result: 分析结果
            
        Returns:
            是否成功
        """
        try:
            prediction_data = {
                "match_id": result.match_id,
                "math_home_win_prob": result.math_home_win_prob,
                "math_draw_prob": result.math_draw_prob,
                "math_away_win_prob": result.math_away_win_prob,
                "ai_home_win_prob": result.ai_home_win_prob,
                "ai_draw_prob": result.ai_draw_prob,
                "ai_away_win_prob": result.ai_away_win_prob,
                "predicted_result": result.predicted_result,
                "confidence_level": result.confidence_level,
                "overall_score": result.overall_score,
                "kelly_index_home": result.kelly_index_home,
                "kelly_index_draw": result.kelly_index_draw,
                "kelly_index_away": result.kelly_index_away,
                "recommended_bet": result.recommended_bet,
                "ai_analysis": result.ai_analysis,
                "key_factors": result.key_factors,
                "motivation_analysis": result.motivation_analysis,
                "model_used": result.model_used
            }
            
            success = await self.storage.insert_prediction(prediction_data)
            
            if success:
                # 同时更新缓存
                cache_key = f"prediction:{result.match_id}"
                cache_value = json.dumps(prediction_data, ensure_ascii=False)
                await self.storage.cache_set(cache_key, cache_value, expiration=3600)
            
            return success
            
        except Exception as e:
            print(f"保存分析结果失败: {e}")
            return False
    
    async def get_analysis_summary(self) -> dict:
        """
        获取分析摘要
        
        Returns:
            分析摘要
        """
        try:
            stats = await self.storage.get_statistics()
            
            return {
                "success": True,
                "statistics": stats,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": str(e)
            }


# ==================== Workers入口 ====================

async def handle_request(env: Any, request: Any) -> dict:
    """
    处理HTTP请求
    
    Args:
        env: 环境变量
        request: 请求对象
        
    Returns:
        响应结果
    """
    worker = AIAnalyzerWorker(env)
    
    # 解析请求URL
    url = new URL(request.url)
    path = url.pathname
    
    # POST /api/analyze - 分析单场比赛
    if request.method == "POST" and path == "/api/analyze":
        body = await request.json()
        match_id = body.get("match_id")
        
        if not match_id:
            return {"error": "缺少match_id参数"}
        
        return await worker.analyze_single_match(match_id)
    
    # POST /api/analyze/batch - 批量分析
    if request.method == "POST" and path == "/api/analyze/batch":
        return await worker.analyze_pending_matches()
    
    # POST /api/analyze/reanalyze - 重新分析
    if request.method == "POST" and path == "/api/analyze/reanalyze":
        body = await request.json()
        match_id = body.get("match_id")
        
        if not match_id:
            return {"error": "缺少match_id参数"}
        
        return await worker.reanalyze_match(match_id)
    
    # GET /api/analysis/summary - 获取分析摘要
    if request.method == "GET" and path == "/api/analysis/summary":
        return await worker.get_analysis_summary()
    
    return {"error": "未知的API端点"}


# ==================== 测试代码 ====================

if __name__ == "__main__":
    print("AI分析Worker已加载")
    print("请在Cloudflare Workers环境中使用")
