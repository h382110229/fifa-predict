"""
FIFA Predict 2026 - AI分析模块
整合LongCat API，进行比赛预测分析
"""

import json
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime

from math_models import MatchPredictor, MatchPrediction, KellyStake
from search_service import SearchService, SearchResponse


@dataclass
class AnalysisFactors:
    """分析因素"""
    # 赔率市场
    odds_change_trend: Optional[str] = None  # 赔率变化趋势
    euro_odds_avg: Optional[Tuple[float, float, float]] = None  # 欧赔均值
    kelly_index: Optional[Tuple[float, float, float]] = None  # 凯利指数
    asian_handicap: Optional[str] = None  # 亚盘
    
    # 球队实力
    fifa_ranking: Optional[Tuple[int, int]] = None  # FIFA排名
    recent_form: Optional[Tuple[str, str]] = None  # 近期战绩
    home_away_performance: Optional[Dict] = None  # 主客场表现
    
    # 历史交锋
    head_to_head: Optional[List[Dict]] = None  # 历史交锋记录
    
    # 球员状态
    injury_news: Optional[str] = None  # 伤停新闻
    key_player_status: Optional[Dict] = None  # 核心球员状态
    
    # 外部因素
    weather: Optional[str] = None  # 天气
    venue_info: Optional[str] = None  # 场地信息
    
    # 战意分析
    motivation_analysis: Optional[str] = None  # 战意分析
    group_standings: Optional[str] = None  # 积分情况
    qualification_status: Optional[str] = None  # 出线形势


@dataclass
class AIAnalysisResult:
    """AI分析结果"""
    match_id: str
    
    # 数学模型概率
    math_home_win_prob: float
    math_draw_prob: float
    math_away_win_prob: float
    
    # AI调整后概率
    ai_home_win_prob: float
    ai_draw_prob: float
    ai_away_win_prob: float
    
    # 预测结果
    predicted_result: str  # home_win/draw/away_win
    confidence_level: str  # low/medium/high
    overall_score: int  # 0-100
    
    # 凯利指数分析
    kelly_index_home: Optional[float] = None
    kelly_index_draw: Optional[float] = None
    kelly_index_away: Optional[float] = None
    recommended_bet: Optional[str] = None
    
    # 分析报告
    ai_analysis: Optional[str] = None
    key_factors: Optional[str] = None  # JSON格式
    motivation_analysis: Optional[str] = None
    
    # 元数据
    model_used: Optional[str] = None
    analysis_time: str = None
    
    def __post_init__(self):
        if self.analysis_time is None:
            self.analysis_time = datetime.now().isoformat()


class AIAnalyzer:
    """
    AI分析器
    整合数学模型、搜索结果和LLM进行比赛分析
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化AI分析器
        
        Args:
            config: 配置信息
        """
        self.config = config or {}
        
        # API配置
        self.longcat_api_key = self.config.get("longcat_api_key", "")
        self.longcat_api_url = self.config.get(
            "longcat_api_url",
            "https://api.longcat.chat/openai/v1/chat/completions"
        )
        self.longcat_model = self.config.get("longcat_model", "LongCat-2.0-Preview")
        
        # 初始化子模块
        self.predictor = MatchPredictor()
        self.search_service = SearchService(config)
    
    # ==================== Prompt模板 ====================
    
    def build_analysis_prompt(
        self,
        home_team: str,
        away_team: str,
        math_prediction: MatchPrediction,
        odds: Tuple[float, float, float],
        search_context: str,
        match_info: Dict
    ) -> str:
        """
        构建分析Prompt
        
        Args:
            home_team: 主队名称
            away_team: 客队名称
            math_prediction: 数学模型预测结果
            odds: 赔率 (主胜, 平局, 客胜)
            search_context: 搜索结果上下文
            match_info: 比赛信息
            
        Returns:
            完整的Prompt
        """
        prompt = f"""你是一位专业的足球分析师，擅长分析世界杯比赛。

## 比赛信息
- 主队: {home_team}
- 客队: {away_team}
- 比赛时间: {match_info.get('match_time', '未知')}
- 比赛场地: {match_info.get('venue', '未知')}
- 小组: {match_info.get('group_name', '未知')}

## 数学模型预测
- 主胜概率: {math_prediction.home_win_prob:.2%}
- 平局概率: {math_prediction.draw_prob:.2%}
- 客胜概率: {math_prediction.away_win_prob:.2%}
- 预期进球: 主队 {math_prediction.expected_goals_home} - 客队 {math_prediction.expected_goals_away}
- 最可能比分: {', '.join([f"{s[0]}({s[1]:.2%})" for s in math_prediction.top_scores])}

## 中国足彩赔率
- 主胜: {odds[0]}
- 平局: {odds[1]}
- 客胜: {odds[2]}

## 联网搜索信息
{search_context if search_context else "暂无额外信息"}

## 分析要求
请基于以上信息，进行深入分析：

1. **概率调整**：根据搜索到的实时信息（伤停、天气、战意等），对数学模型的概率进行微调
2. **关键因子**：列出影响比赛结果的3-5个关键因素
3. **战意分析**：分析两队的战意（谁必须抢分，谁可以接受平局）
4. **投注建议**：结合赔率和调整后的概率，给出投注建议
5. **置信度评估**：评估你对预测结果的信心程度

请按以下JSON格式输出：
{{
    "adjusted_probabilities": {{
        "home_win": 0.00,
        "draw": 0.00,
        "away_win": 0.00
    }},
    "key_factors": ["因素1", "因素2", "因素3"],
    "motivation_analysis": "战意分析内容",
    "betting_advice": "投注建议内容",
    "confidence": "low/medium/high",
    "confidence_score": 0-100,
    "analysis_summary": "分析摘要"
}}"""
        
        return prompt
    
    # ==================== LongCat API调用 ====================
    
    async def call_longcat_api(
        self, 
        prompt: str, 
        max_tokens: int = 2000,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        调用LongCat API
        
        Args:
            prompt: 输入提示
            max_tokens: 最大token数
            temperature: 温度参数
            
        Returns:
            API响应文本
        """
        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.longcat_api_key}"
            }
            
            payload = {
                "model": self.longcat_model,
                "messages": [
                    {
                        "role": "system",
                        "content": "你是一位专业的足球分析师，擅长分析世界杯比赛赔率和影响因素。请以JSON格式输出分析结果。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            
            print(f"[LongCat] 正在调用API进行分析...")
            
            # 注意：实际实现需要使用httpx发送请求
            # async with httpx.AsyncClient() as client:
            #     response = await client.post(
            #         self.longcat_api_url,
            #         json=payload,
            #         headers=headers,
            #         timeout=60.0
            #     )
            #     data = response.json()
            #     return data["choices"][0]["message"]["content"]
            
            # 模拟返回数据
            mock_response = {
                "adjusted_probabilities": {
                    "home_win": 0.48,
                    "draw": 0.27,
                    "away_win": 0.25
                },
                "key_factors": [
                    "巴西近期5连胜状态出色",
                    "德国主力中场伤停",
                    "巴西主场优势明显",
                    "世界杯历史交锋巴西占优"
                ],
                "motivation_analysis": "巴西需要确保小组第一出线，战意强烈；德国已经基本出线，可能轮换部分主力。",
                "betting_advice": "推荐巴西胜，让球盘值得关注。凯利指数显示主胜有价值。",
                "confidence": "medium",
                "confidence_score": 72,
                "analysis_summary": "综合数学模型和实时信息分析，巴西获胜概率较高，建议关注主胜方向。"
            }
            
            return json.dumps(mock_response, ensure_ascii=False)
            
        except Exception as e:
            print(f"[LongCat] API调用失败: {e}")
            return None
    
    # ==================== 分析流程 ====================
    
    async def analyze_match(
        self,
        match_id: str,
        home_team: str,
        away_team: str,
        home_elo: float,
        away_elo: float,
        home_attack: float,
        home_defense: float,
        away_attack: float,
        away_defense: float,
        odds: Tuple[float, float, float],
        match_info: Dict = None
    ) -> Optional[AIAnalysisResult]:
        """
        分析单场比赛
        
        Args:
            match_id: 比赛ID
            home_team: 主队名称
            away_team: 客队名称
            home_elo: 主队ELO
            away_elo: 客队ELO
            home_attack: 主队进攻能力
            home_defense: 主队防守能力
            away_attack: 客队进攻能力
            away_defense: 客队防守能力
            odds: 赔率 (主胜, 平局, 客胜)
            match_info: 比赛信息
            
        Returns:
            AI分析结果
        """
        if match_info is None:
            match_info = {}
        
        print(f"\n{'='*60}")
        print(f"开始分析比赛: {home_team} vs {away_team}")
        print(f"{'='*60}")
        
        # 1. 数学模型计算基础概率
        print("\n[步骤1] 计算数学模型基础概率...")
        math_prediction = self.predictor.predict_match(
            home_elo, away_elo,
            home_attack, home_defense,
            away_attack, away_defense
        )
        
        print(f"  主胜概率: {math_prediction.home_win_prob:.2%}")
        print(f"  平局概率: {math_prediction.draw_prob:.2%}")
        print(f"  客胜概率: {math_prediction.away_win_prob:.2%}")
        
        # 2. 搜索实时信息
        print("\n[步骤2] 搜索实时信息...")
        search_context = ""
        
        try:
            # 搜索伤停信息
            injury_result = await self.search_service.search_injury_news(home_team)
            if injury_result:
                search_context += f"主队伤停: {self.search_service.results_to_context(injury_result)}\n"
            
            injury_result = await self.search_service.search_injury_news(away_team)
            if injury_result:
                search_context += f"客队伤停: {self.search_service.results_to_context(injury_result)}\n"
            
            # 搜索天气
            venue = match_info.get("venue", "")
            match_time = match_info.get("match_time", "")
            if venue and match_time:
                weather_result = await self.search_service.search_weather(venue, match_time)
                if weather_result:
                    search_context += f"天气信息: {self.search_service.results_to_context(weather_result)}\n"
            
            # 搜索战意
            group_name = match_info.get("group_name", "")
            standings = match_info.get("standings", "")
            if group_name and standings:
                motivation_result = await self.search_service.search_motivation(
                    home_team, group_name, standings
                )
                if motivation_result:
                    search_context += f"战意分析: {self.search_service.results_to_context(motivation_result)}\n"
                    
        except Exception as e:
            print(f"  搜索信息时出错: {e}")
        
        # 3. 调用LLM进行分析
        print("\n[步骤3] 调用AI进行深度分析...")
        prompt = self.build_analysis_prompt(
            home_team, away_team,
            math_prediction, odds,
            search_context, match_info
        )
        
        llm_response = await self.call_longcat_api(prompt)
        
        # 4. 解析LLM响应
        print("\n[步骤4] 解析分析结果...")
        ai_adjustments = self._parse_llm_response(llm_response)
        
        # 5. 计算凯利指数
        print("\n[步骤5] 计算凯利指数...")
        kelly_bets = self.predictor.calculate_kelly_bets(math_prediction, odds)
        
        # 6. 组装最终结果
        result = self._build_analysis_result(
            match_id=match_id,
            math_prediction=math_prediction,
            ai_adjustments=ai_adjustments,
            kelly_bets=kelly_bets,
            model_used="LongCat-2.0-Preview"
        )
        
        print(f"\n{'='*60}")
        print(f"分析完成!")
        print(f"预测结果: {result.predicted_result}")
        print(f"置信度: {result.confidence_level} ({result.overall_score}/100)")
        print(f"{'='*60}\n")
        
        return result
    
    def _parse_llm_response(self, response: str) -> Dict:
        """
        解析LLM响应
        
        Args:
            response: LLM响应文本
            
        Returns:
            解析后的字典
        """
        if not response:
            return {}
        
        try:
            # 尝试解析JSON
            data = json.loads(response)
            return data
        except json.JSONDecodeError:
            # 尝试提取JSON部分
            try:
                start = response.find("{")
                end = response.rfind("}") + 1
                if start != -1 and end != -1:
                    json_str = response[start:end]
                    return json.loads(json_str)
            except:
                pass
            
            print(f"  警告: 无法解析LLM响应")
            return {}
    
    def _build_analysis_result(
        self,
        match_id: str,
        math_prediction: MatchPrediction,
        ai_adjustments: Dict,
        kelly_bets: List[KellyStake],
        model_used: str
    ) -> AIAnalysisResult:
        """
        构建分析结果
        
        Args:
            match_id: 比赛ID
            math_prediction: 数学模型预测
            ai_adjustments: AI调整
            kelly_bets: 凯利投注建议
            model_used: 使用的模型
            
        Returns:
            AI分析结果
        """
        # 获取AI调整后的概率
        adjusted_probs = ai_adjustments.get("adjusted_probabilities", {})
        
        ai_home_win = adjusted_probs.get("home_win", math_prediction.home_win_prob)
        ai_draw = adjusted_probs.get("draw", math_prediction.draw_prob)
        ai_away_win = adjusted_probs.get("away_win", math_prediction.away_win_prob)
        
        # 归一化概率
        total = ai_home_win + ai_draw + ai_away_win
        if total > 0:
            ai_home_win /= total
            ai_draw /= total
            ai_away_win /= total
        
        # 确定预测结果
        probs = [ai_home_win, ai_draw, ai_away_win]
        results = ["home_win", "draw", "away_win"]
        predicted_result = results[probs.index(max(probs))]
        
        # 获取凯利指数
        kelly_home = next((b.kelly_index for b in kelly_bets if b.direction == "home"), None)
        kelly_draw = next((b.kelly_index for b in kelly_bets if b.direction == "draw"), None)
        kelly_away = next((b.kelly_index for b in kelly_bets if b.direction == "away"), None)
        
        # 获取推荐投注
        recommended_bet = kelly_bets[0].direction if kelly_bets else None
        
        return AIAnalysisResult(
            match_id=match_id,
            math_home_win_prob=math_prediction.home_win_prob,
            math_draw_prob=math_prediction.draw_prob,
            math_away_win_prob=math_prediction.away_win_prob,
            ai_home_win_prob=ai_home_win,
            ai_draw_prob=ai_draw,
            ai_away_win_prob=ai_away_win,
            predicted_result=predicted_result,
            confidence_level=ai_adjustments.get("confidence", "medium"),
            overall_score=ai_adjustments.get("confidence_score", 50),
            kelly_index_home=kelly_home,
            kelly_index_draw=kelly_draw,
            kelly_index_away=kelly_away,
            recommended_bet=recommended_bet,
            ai_analysis=ai_adjustments.get("analysis_summary", ""),
            key_factors=json.dumps(ai_adjustments.get("key_factors", []), ensure_ascii=False),
            motivation_analysis=ai_adjustments.get("motivation_analysis", ""),
            model_used=model_used
        )


# ==================== 使用示例 ====================

async def main():
    """示例：分析比赛"""
    
    # 初始化分析器
    analyzer = AIAnalyzer(config={
        "longcat_api_key": "YOUR_LONGCAT_API_KEY",
        "tavily_api_key": "YOUR_TAVILY_API_KEY",
        "serper_api_key": "YOUR_SERPER_API_KEY"
    })
    
    # 分析巴西 vs 德国
    result = await analyzer.analyze_match(
        match_id="FIFA2026_001",
        home_team="巴西",
        away_team="德国",
        home_elo=1850,
        away_elo=1800,
        home_attack=2.5,
        home_defense=1.8,
        away_attack=2.3,
        away_defense=1.9,
        odds=(2.15, 3.40, 3.10),
        match_info={
            "match_time": "2026-06-20T03:00:00",
            "venue": "卢塞尔体育场",
            "group_name": "A",
            "standings": "巴西6分，德国3分"
        }
    )
    
    if result:
        print("\n=== 分析结果 ===")
        print(f"预测结果: {result.predicted_result}")
        print(f"主胜概率: {result.ai_home_win_prob:.2%}")
        print(f"平局概率: {result.ai_draw_prob:.2%}")
        print(f"客胜概率: {result.ai_away_win_prob:.2%}")
        print(f"置信度: {result.confidence_level}")
        print(f"综合评分: {result.overall_score}/100")
        print(f"推荐投注: {result.recommended_bet}")
        print(f"\nAI分析: {result.ai_analysis}")
        print(f"关键因子: {result.key_factors}")
        print(f"战意分析: {result.motivation_analysis}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
