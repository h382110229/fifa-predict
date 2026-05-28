"""
FIFA Predict 2026 - 数学计算模块单元测试
"""

import sys
import os

# 添加父目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from workers.math_models import (
    ELOCalculator, 
    PoissonPredictor, 
    KellyCriterion, 
    MatchPredictor,
    calculate_implied_probability,
    calculate_overround,
    normalize_probabilities
)


# ==================== ELO计算器测试 ====================

class TestELOCalculator:
    """ELO计算器测试"""
    
    def test_calculate_expected_score_equal(self):
        """测试相同ELO的预期得分"""
        score = ELOCalculator.calculate_expected_score(1500, 1500)
        assert abs(score - 0.5) < 0.001
    
    def test_calculate_expected_score_stronger(self):
        """测试强队对弱队的预期得分"""
        score = ELOCalculator.calculate_expected_score(1800, 1500)
        assert score > 0.5
    
    def test_calculate_expected_score_weaker(self):
        """测试弱队对强队的预期得分"""
        score = ELOCalculator.calculate_expected_score(1500, 1800)
        assert score < 0.5
    
    def test_update_elo_winner(self):
        """测试赢方ELO更新"""
        new_winner, new_loser = ELOCalculator.update_elo(1500, 1500)
        assert new_winner > 1500
        assert new_loser < 1500
    
    def test_update_elo_draw(self):
        """测试平局ELO更新"""
        new_a, new_b = ELOCalculator.update_elo(1500, 1500, is_draw=True)
        # 平局时，相同ELO的两队分数应该保持不变
        assert abs(new_a - 1500) < 0.01
        assert abs(new_b - 1500) < 0.01
    
    def test_elo_to_probability_equal(self):
        """测试相同ELO的胜平负概率"""
        home, draw, away = ELOCalculator.elo_to_probability(0)
        assert abs(home - away) < 0.1  # 接近相等
        assert draw > 0.2  # 平局概率应该较高
    
    def test_elo_to_probability_sum_to_one(self):
        """测试概率总和为1"""
        home, draw, away = ELOCalculator.elo_to_probability(200)
        assert abs(home + draw + away - 1.0) < 0.001


# ==================== 泊松分布预测器测试 ====================

class TestPoissonPredictor:
    """泊松分布预测器测试"""
    
    def test_poisson_probability_zero(self):
        """测试泊松分布概率（0球）"""
        prob = PoissonPredictor.poisson_probability(0, 1.5)
        assert prob > 0
    
    def test_poisson_probability_peak(self):
        """测试泊松分布概率峰值"""
        # 当lambda=1.5时，最可能的进球数应该是1
        prob_0 = PoissonPredictor.poisson_probability(0, 1.5)
        prob_1 = PoissonPredictor.poisson_probability(1, 1.5)
        prob_2 = PoissonPredictor.poisson_probability(2, 1.5)
        assert prob_1 > prob_0
        assert prob_1 > prob_2
    
    def test_calculate_expected_goals(self):
        """测试预期进球计算"""
        expected_home, expected_away = PoissonPredictor.calculate_expected_goals(
            home_attack=2.5,
            home_defense=1.8,
            away_attack=2.3,
            away_defense=1.9,
            home_advantage=1.2
        )
        assert expected_home > 0
        assert expected_away > 0
    
    def test_predict_score_matrix_shape(self):
        """测试比分矩阵形状"""
        matrix = PoissonPredictor.predict_score_matrix(1.5, 1.2, max_goals=5)
        assert len(matrix) == 6  # 0-5球
        assert len(matrix[0]) == 6
    
    def test_calculate_match_probabilities_sum_to_one(self):
        """测试胜平负概率总和为1"""
        home, draw, away = PoissonPredictor.calculate_match_probabilities(1.5, 1.2)
        assert abs(home + draw + away - 1.0) < 0.001
    
    def test_get_top_scores_length(self):
        """测试获取最可能比分数量"""
        scores = PoissonPredictor.get_top_scores(1.5, 1.2, n=3)
        assert len(scores) == 3
    
    def test_get_top_scores_sorted(self):
        """测试比分按概率排序"""
        scores = PoissonPredictor.get_top_scores(1.5, 1.2, n=5)
        for i in range(len(scores) - 1):
            assert scores[i][1] >= scores[i + 1][1]


# ==================== 凯利公式测试 ====================

class TestKellyCriterion:
    """凯利公式测试"""
    
    def test_calculate_kelly_index(self):
        """测试凯利指数计算"""
        kelly_idx = KellyCriterion.calculate_kelly_index(0.6, 2.0)
        assert kelly_idx == 1.2
    
    def test_calculate_edge_positive(self):
        """测试正优势值"""
        edge = KellyCriterion.calculate_edge(0.6, 2.0)
        assert abs(edge - 0.2) < 0.001
    
    def test_calculate_edge_negative(self):
        """测试负优势值"""
        edge = KellyCriterion.calculate_edge(0.4, 2.0)
        assert abs(edge - (-0.2)) < 0.001
    
    def test_calculate_optimal_stake_positive(self):
        """测试正向投注比例"""
        stake = KellyCriterion.calculate_optimal_stake(0.6, 2.0)
        assert stake > 0
    
    def test_calculate_optimal_stake_negative(self):
        """测试负向投注比例（不应投注）"""
        stake = KellyCriterion.calculate_optimal_stake(0.4, 2.0)
        assert stake == 0
    
    def test_analyze_betting_options(self):
        """测试投注选项分析"""
        # 使用有优势的赔率组合
        predictions = (0.6, 0.25, 0.15)  # 主胜概率较高
        odds = (1.8, 4.0, 5.0)  # 主胜赔率被低估
        options = KellyCriterion.analyze_betting_options(predictions, odds)
        assert len(options) > 0
        # 主胜应该有正优势
        assert any(opt.direction == 'home' for opt in options)


# ==================== 综合预测器测试 ====================

class TestMatchPredictor:
    """综合预测器测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.predictor = MatchPredictor()
    
    def test_predict_match_returns_prediction(self):
        """测试预测返回结果"""
        prediction = self.predictor.predict_match(
            home_elo=1800,
            away_elo=1500,
            home_attack=2.5,
            home_defense=1.8,
            away_attack=2.0,
            away_defense=2.0
        )
        assert prediction.home_win_prob > 0
        assert prediction.draw_prob > 0
        assert prediction.away_win_prob > 0
    
    def test_predict_match_stronger_team_wins_more(self):
        """测试强队胜率更高"""
        prediction = self.predictor.predict_match(
            home_elo=2000,  # 强队
            away_elo=1200,  # 弱队
            home_attack=3.0,
            home_defense=1.5,
            away_attack=1.5,
            away_defense=2.5
        )
        assert prediction.home_win_prob > prediction.away_win_prob
    
    def test_calculate_kelly_bets(self):
        """测试凯利投注计算"""
        prediction = self.predictor.predict_match(
            home_elo=1800,
            away_elo=1500,
            home_attack=2.5,
            home_defense=1.8,
            away_attack=2.0,
            away_defense=2.0
        )
        odds = (2.0, 3.5, 3.5)
        kelly_bets = self.predictor.calculate_kelly_bets(prediction, odds)
        assert isinstance(kelly_bets, list)


# ==================== 工具函数测试 ====================

class TestUtilityFunctions:
    """工具函数测试"""
    
    def test_calculate_implied_probability(self):
        """测试隐含概率计算"""
        prob = calculate_implied_probability(2.0)
        assert prob == 0.5
    
    def test_calculate_overround(self):
        """测试利润率计算"""
        overround = calculate_overround((2.0, 3.5, 3.5))
        assert overround > 0  # 正常赔率应该有正利润
    
    def test_normalize_probabilities(self):
        """测试概率归一化"""
        probs = (0.3, 0.4, 0.5)
        normalized = normalize_probabilities(probs)
        assert abs(sum(normalized) - 1.0) < 0.001


# ==================== 运行测试 ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
