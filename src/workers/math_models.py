"""
FIFA Predict 2026 - 数学计算模块
包含ELO计算、泊松分布预测、凯利公式等核心数学模型
"""

import math
from dataclasses import dataclass
from typing import List, Tuple, Optional


@dataclass
class MatchPrediction:
    """比赛预测结果"""
    home_win_prob: float  # 主胜概率
    draw_prob: float      # 平局概率
    away_win_prob: float  # 客胜概率
    expected_goals_home: float  # 预期主队进球
    expected_goals_away: float  # 预期客队进球
    top_scores: List[Tuple[str, float]]  # 最可能的比分及概率


@dataclass
class KellyStake:
    """凯利指数投注建议"""
    direction: str  # 投注方向 (home/draw/away)
    kelly_index: float  # 凯利指数
    edge: float  # 优势值
    recommended_stake: float  # 建议投注比例
    confidence: str  # 置信度


# ==================== ELO计算模块 ====================

class ELOCalculator:
    """
    ELO等级分计算器
    用于评估球队实力，计算比赛基础概率
    """
    
    # 默认ELO参数
    DEFAULT_ELO = 1500  # 默认ELO分数
    K_FACTOR = 32  # K因子，决定分数变动幅度
    
    @staticmethod
    def calculate_expected_score(rating_a: float, rating_b: float) -> float:
        """
        计算A队对B队的预期得分
        
        Args:
            rating_a: A队的ELO分数
            rating_b: B队的ELO分数
            
        Returns:
            A队的预期得分 (0-1)
        """
        return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))
    
    @staticmethod
    def update_elo(
        rating_winner: float, 
        rating_loser: float, 
        is_draw: bool = False,
        k_factor: int = 32
    ) -> Tuple[float, float]:
        """
        根据比赛结果更新ELO分数
        
        Args:
            rating_winner: 赢家的ELO分数
            rating_loser: 输家的ELO分数
            is_draw: 是否平局
            k_factor: K因子
            
        Returns:
            更新后的 (赢家分数, 输家分数)
        """
        expected_winner = ELOCalculator.calculate_expected_score(rating_winner, rating_loser)
        expected_loser = 1 - expected_winner
        
        if is_draw:
            # 平局：双方都按0.5计算
            new_winner = rating_winner + k_factor * (0.5 - expected_winner)
            new_loser = rating_loser + k_factor * (0.5 - expected_loser)
        else:
            # 分出胜负
            new_winner = rating_winner + k_factor * (1 - expected_winner)
            new_loser = rating_loser + k_factor * (0 - expected_loser)
        
        return round(new_winner, 2), round(new_loser, 2)
    
    @staticmethod
    def elo_to_probability(elo_diff: float) -> Tuple[float, float, float]:
        """
        将ELO差值转换为胜平负概率
        
        Args:
            elo_diff: 主队ELO - 客队ELO
            
        Returns:
            (主胜概率, 平局概率, 客胜概率)
        """
        # 使用标准ELO公式
        expected_home = 1 / (1 + 10 ** (-elo_diff / 400))
        
        # 平局概率估算（基于经验公式）
        # 当两队实力接近时，平局概率更高
        draw_prob = 0.25 * math.exp(-abs(elo_diff) / 200)
        
        # 归一化
        home_win = expected_home * (1 - draw_prob)
        away_win = (1 - expected_home) * (1 - draw_prob)
        
        # 确保概率总和为1
        total = home_win + draw_prob + away_win
        return home_win / total, draw_prob / total, away_win / total


# ==================== 泊松分布预测模块 ====================

class PoissonPredictor:
    """
    泊松分布预测器
    基于球队攻防能力预测比分概率
    """
    
    @staticmethod
    def poisson_probability(k: int, lambda_val: float) -> float:
        """
        计算泊松分布概率
        
        Args:
            k: 事件发生次数（进球数）
            lambda_val: 平均发生率（预期进球数）
            
        Returns:
            概率值
        """
        if lambda_val <= 0:
            return 1.0 if k == 0 else 0.0
        return (lambda_val ** k) * math.exp(-lambda_val) / math.factorial(k)
    
    @staticmethod
    def calculate_expected_goals(
        home_attack: float,
        home_defense: float,
        away_attack: float,
        away_defense: float,
        home_advantage: float = 1.2
    ) -> Tuple[float, float]:
        """
        计算预期进球数
        
        Args:
            home_attack: 主队进攻能力 (0-3)
            home_defense: 主队防守能力 (0-3)
            away_attack: 客队进攻能力 (0-3)
            away_defense: 客队防守能力 (0-3)
            home_advantage: 主场优势系数
            
        Returns:
            (主队预期进球, 客队预期进球)
        """
        # 世界杯平均进球数
        avg_goals = 2.8
        
        # 计算主队预期进球
        expected_home = (
            home_attack * away_defense * avg_goals * home_advantage
        ) / 3
        
        # 计算客队预期进球
        expected_away = (
            away_attack * home_defense * avg_goals
        ) / 3
        
        return round(expected_home, 2), round(expected_away, 2)
    
    @staticmethod
    def predict_score_matrix(
        expected_home: float, 
        expected_away: float,
        max_goals: int = 6
    ) -> List[List[float]]:
        """
        生成比分概率矩阵
        
        Args:
            expected_home: 主队预期进球
            expected_away: 客队预期进球
            max_goals: 最大进球数
            
        Returns:
            比分概率矩阵 (home_goals x away_goals)
        """
        matrix = []
        for i in range(max_goals + 1):
            row = []
            for j in range(max_goals + 1):
                prob = (
                    PoissonPredictor.poisson_probability(i, expected_home) *
                    PoissonPredictor.poisson_probability(j, expected_away)
                )
                row.append(round(prob, 4))
            matrix.append(row)
        return matrix
    
    @staticmethod
    def calculate_match_probabilities(
        expected_home: float, 
        expected_away: float,
        max_goals: int = 6
    ) -> Tuple[float, float, float]:
        """
        计算胜平负概率
        
        Args:
            expected_home: 主队预期进球
            expected_away: 客队预期进球
            max_goals: 最大进球数
            
        Returns:
            (主胜概率, 平局概率, 客胜概率)
        """
        matrix = PoissonPredictor.predict_score_matrix(expected_home, expected_away, max_goals)
        
        home_win = 0.0
        draw = 0.0
        away_win = 0.0
        
        for i in range(max_goals + 1):
            for j in range(max_goals + 1):
                if i > j:
                    home_win += matrix[i][j]
                elif i == j:
                    draw += matrix[i][j]
                else:
                    away_win += matrix[i][j]
        
        return round(home_win, 4), round(draw, 4), round(away_win, 4)
    
    @staticmethod
    def get_top_scores(
        expected_home: float, 
        expected_away: float,
        n: int = 3,
        max_goals: int = 6
    ) -> List[Tuple[str, float]]:
        """
        获取最可能的N个比分
        
        Args:
            expected_home: 主队预期进球
            expected_away: 客队预期进球
            n: 返回的比分数量
            max_goals: 最大进球数
            
        Returns:
            [(比分, 概率), ...]
        """
        matrix = PoissonPredictor.predict_score_matrix(expected_home, expected_away, max_goals)
        
        scores = []
        for i in range(max_goals + 1):
            for j in range(max_goals + 1):
                scores.append((f"{i}-{j}", matrix[i][j]))
        
        # 按概率排序
        scores.sort(key=lambda x: x[1], reverse=True)
        
        return scores[:n]


# ==================== 凯利公式模块 ====================

class KellyCriterion:
    """
    凯利公式计算器
    用于计算最优投注比例
    """
    
    @staticmethod
    def calculate_kelly_index(
        probability: float, 
        odds: float
    ) -> float:
        """
        计算凯利指数
        
        凯利指数 = 概率 × 赔率
        
        Args:
            probability: 预测概率
            odds: 赔率
            
        Returns:
            凯利指数 (>1表示有价值)
        """
        return probability * odds
    
    @staticmethod
    def calculate_edge(
        probability: float, 
        odds: float
    ) -> float:
        """
        计算优势值
        
        优势值 = 概率 × 赔率 - 1
        
        Args:
            probability: 预测概率
            odds: 赔率
            
        Returns:
            优势值 (正数表示有优势)
        """
        return probability * odds - 1
    
    @staticmethod
    def calculate_optimal_stake(
        probability: float, 
        odds: float,
        fraction: float = 0.5
    ) -> float:
        """
        计算最优投注比例（凯利公式）
        
        f* = (p × b - q) / b
        其中：p=胜率, q=败率, b=赔率-1
        
        Args:
            probability: 预测概率
            odds: 赔率
            fraction: 凯利分数（降低风险）
            
        Returns:
            最优投注比例 (0-1)
        """
        if odds <= 1:
            return 0.0
        
        b = odds - 1  # 净赔率
        q = 1 - probability  # 败率
        
        kelly_fraction = (probability * b - q) / b
        
        # 应用凯利分数降低风险
        return max(0, kelly_fraction * fraction)
    
    @staticmethod
    def analyze_betting_options(
        predictions: Tuple[float, float, float],
        odds: Tuple[float, float, float],
        min_edge: float = 0.05
    ) -> List[KellyStake]:
        """
        分析所有投注选项
        
        Args:
            predictions: (主胜概率, 平局概率, 客胜概率)
            odds: (主胜赔率, 平局赔率, 客胜赔率)
            min_edge: 最小优势阈值
            
        Returns:
            推荐的投注选项列表
        """
        directions = ['home', 'draw', 'away']
        results = []
        
        for i, direction in enumerate(directions):
            prob = predictions[i]
            odd = odds[i]
            
            kelly_idx = KellyCriterion.calculate_kelly_index(prob, odd)
            edge = KellyCriterion.calculate_edge(prob, odd)
            stake = KellyCriterion.calculate_optimal_stake(prob, odd)
            
            # 判断置信度
            if edge >= 0.15:
                confidence = "high"
            elif edge >= 0.05:
                confidence = "medium"
            else:
                confidence = "low"
            
            # 只返回有优势的选项
            if edge >= min_edge:
                results.append(KellyStake(
                    direction=direction,
                    kelly_index=round(kelly_idx, 4),
                    edge=round(edge, 4),
                    recommended_stake=round(stake, 4),
                    confidence=confidence
                ))
        
        # 按优势值排序
        results.sort(key=lambda x: x.edge, reverse=True)
        
        return results


# ==================== 综合预测模块 ====================

class MatchPredictor:
    """
    综合比赛预测器
    整合ELO和泊松分布进行预测
    """
    
    def __init__(self):
        self.elo_calc = ELOCalculator()
        self.poisson = PoissonPredictor()
    
    def predict_match(
        self,
        home_elo: float,
        away_elo: float,
        home_attack: float,
        home_defense: float,
        away_attack: float,
        away_defense: float,
        home_advantage: float = 1.2
    ) -> MatchPrediction:
        """
        综合预测比赛结果
        
        Args:
            home_elo: 主队ELO分数
            away_elo: 客队ELO分数
            home_attack: 主队进攻能力 (0-3)
            home_defense: 主队防守能力 (0-3)
            away_attack: 客队进攻能力 (0-3)
            away_defense: 客队防守能力 (0-3)
            home_advantage: 主场优势系数
            
        Returns:
            MatchPrediction 包含所有预测结果
        """
        # 1. 使用泊松分布计算预期进球
        expected_home, expected_away = self.poisson.calculate_expected_goals(
            home_attack, home_defense,
            away_attack, away_defense,
            home_advantage
        )
        
        # 2. 计算胜平负概率
        home_win, draw, away_win = self.poisson.calculate_match_probabilities(
            expected_home, expected_away
        )
        
        # 3. 获取最可能的比分
        top_scores = self.poisson.get_top_scores(expected_home, expected_away)
        
        return MatchPrediction(
            home_win_prob=home_win,
            draw_prob=draw,
            away_win_prob=away_win,
            expected_goals_home=expected_home,
            expected_goals_away=expected_away,
            top_scores=top_scores
        )
    
    def calculate_kelly_bets(
        self,
        prediction: MatchPrediction,
        odds: Tuple[float, float, float]
    ) -> List[KellyStake]:
        """
        计算凯利投注建议
        
        Args:
            prediction: 比赛预测结果
            odds: (主胜赔率, 平局赔率, 客胜赔率)
            
        Returns:
            凯利投注建议列表
        """
        predictions = (
            prediction.home_win_prob,
            prediction.draw_prob,
            prediction.away_win_prob
        )
        
        return KellyCriterion.analyze_betting_options(predictions, odds)


# ==================== 工具函数 ====================

def calculate_implied_probability(odds: float) -> float:
    """
    计算隐含概率
    
    Args:
        odds: 赔率
        
    Returns:
        隐含概率
    """
    return 1 / odds


def calculate_overround(odds: Tuple[float, float, float]) -> float:
    """
    计算利润率（Overround）
    
    Args:
        odds: (主胜赔率, 平局赔率, 客胜赔率)
        
    Returns:
        利润率 (>0表示有利润空间)
    """
    implied = sum(calculate_implied_probability(o) for o in odds)
    return implied - 1


def normalize_probabilities(probs: Tuple[float, float, float]) -> Tuple[float, float, float]:
    """
    归一化概率使其总和为1
    
    Args:
        probs: (概率1, 概率2, 概率3)
        
    Returns:
        归一化后的概率
    """
    total = sum(probs)
    return tuple(p / total for p in probs)


# ==================== 使用示例 ====================

if __name__ == "__main__":
    # 示例：预测巴西 vs 德国
    
    # 创建预测器
    predictor = MatchPredictor()
    
    # 球队参数
    home_elo = 1850  # 巴西ELO
    away_elo = 1800  # 德国ELO
    
    home_attack = 2.5    # 巴西进攻能力
    home_defense = 1.8   # 巴西防守能力
    away_attack = 2.3    # 德国进攻能力
    away_defense = 1.9   # 德国防守能力
    
    # 进行预测
    prediction = predictor.predict_match(
        home_elo, away_elo,
        home_attack, home_defense,
        away_attack, away_defense
    )
    
    print("=" * 50)
    print("比赛预测结果")
    print("=" * 50)
    print(f"主胜概率: {prediction.home_win_prob:.2%}")
    print(f"平局概率: {prediction.draw_prob:.2%}")
    print(f"客胜概率: {prediction.away_win_prob:.2%}")
    print(f"预期进球: 主队 {prediction.expected_goals_home} - 客队 {prediction.expected_goals_away}")
    print(f"最可能比分: {prediction.top_scores}")
    
    # 计算凯利投注
    odds = (2.15, 3.40, 3.10)  # 中国足彩赔率
    kelly_bets = predictor.calculate_kelly_bets(prediction, odds)
    
    print("\n" + "=" * 50)
    print("凯利投注建议")
    print("=" * 50)
    for bet in kelly_bets:
        print(f"方向: {bet.direction}")
        print(f"凯利指数: {bet.kelly_index}")
        print(f"优势值: {bet.edge}")
        print(f"建议投注: {bet.recommended_stake:.2%}")
        print(f"置信度: {bet.confidence}")
        print("-" * 30)
