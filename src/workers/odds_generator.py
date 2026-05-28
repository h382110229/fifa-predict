"""
基于数学模型的赔率生成器
使用 FIFA 排名和 ELO 评分计算理论赔率
"""

import requests
import json
import time
import sys
from datetime import datetime
from typing import Dict, List, Optional

# 修复编码问题
sys.stdout.reconfigure(encoding='utf-8')

# 配置
API_BASE_URL = "https://api.fifa-predict.hawkren.online"

# FIFA 排名数据（2024年更新）
FIFA_RANKINGS = {
    "Argentina": 1, "France": 2, "Brazil": 3, "England": 4, "Belgium": 5,
    "Croatia": 6, "Netherlands": 7, "Portugal": 8, "Italy": 9, "Spain": 10,
    "Morocco": 11, "Switzerland": 12, "USA": 13, "Germany": 14, "Mexico": 15,
    "Uruguay": 16, "Colombia": 17, "Japan": 18, "Denmark": 19, "Senegal": 20,
    "Iran": 21, "Ukraine": 22, "Australia": 23, "Austria": 24, "Korea Republic": 25,
    "Canada": 26, "Ecuador": 27, "Egypt": 28, "Turkey": 29, "Sweden": 30,
    "Qatar": 31, "Saudi Arabia": 32, "Poland": 33, "Wales": 34, "Serbia": 35,
    "Czechia": 36, "Scotland": 37, "Norway": 38, "Peru": 39, "Chile": 40,
    "Nigeria": 41, "Cameroon": 42, "Ghana": 43, "Ivory Coast": 44, "Algeria": 45,
    "Tunisia": 46, "Paraguay": 47, "Bosnia-H.": 48, "Haiti": 49, "Cape Verde": 50,
    "Cura?ao": 80, "Jordan": 65, "New Zealand": 100, "Iraq": 55
}

# 球队中文名映射
TEAM_NAME_CN = {
    "Argentina": "阿根廷", "France": "法国", "Brazil": "巴西", "England": "英格兰",
    "Belgium": "比利时", "Croatia": "克罗地亚", "Netherlands": "荷兰", "Portugal": "葡萄牙",
    "Italy": "意大利", "Spain": "西班牙", "Morocco": "摩洛哥", "Switzerland": "瑞士",
    "USA": "美国", "Germany": "德国", "Mexico": "墨西哥", "Uruguay": "乌拉圭",
    "Colombia": "哥伦比亚", "Japan": "日本", "Denmark": "丹麦", "Senegal": "塞内加尔",
    "Iran": "伊朗", "Australia": "澳大利亚", "Korea Republic": "韩国", "Canada": "加拿大",
    "Turkey": "土耳其", "Sweden": "瑞典", "Qatar": "卡塔尔", "Poland": "波兰",
    "Saudi Arabia": "沙特", "Serbia": "塞尔维亚", "Czechia": "捷克", "Scotland": "苏格兰",
    "Norway": "挪威", "Ecuador": "厄瓜多尔", "Egypt": "埃及", "Wales": "威尔士",
    "Nigeria": "尼日利亚", "Cameroon": "喀麦隆", "Ghana": "加纳", "Ivory Coast": "科特迪瓦",
    "Algeria": "阿尔及利亚", "Tunisia": "突尼斯", "Paraguay": "巴拉圭", "Bosnia-H.": "波黑",
    "Haiti": "海地", "Cape Verde": "佛得角", "Cura?ao": "库拉索", "Jordan": "约旦",
    "New Zealand": "新西兰", "Iraq": "伊拉克"
}


def calculate_elo_rating(home_rank: int, away_rank: int) -> tuple:
    """
    基于 FIFA 排名计算 ELO 评分差异
    
    Args:
        home_rank: 主队排名
        away_rank: 客队排名
        
    Returns:
        (主队ELO, 客队ELO)
    """
    # 基础 ELO 评分（排名越高评分越高）
    base_elo = 1600
    home_elo = base_elo + (100 - home_rank) * 5
    away_elo = base_elo + (100 - away_rank) * 5
    
    # 主场优势加成
    home_elo += 100
    
    return home_elo, away_elo


def elo_to_probabilities(home_elo: int, away_elo: int) -> tuple:
    """
    将 ELO 评分转换为胜平负概率
    
    Args:
        home_elo: 主队 ELO
        away_elo: 客队 ELO
        
    Returns:
        (主胜概率, 平局概率, 客胜概率)
    """
    # 计算期望胜率
    home_expected = 1 / (1 + 10 ** ((away_elo - home_elo) / 400))
    away_expected = 1 - home_expected
    
    # 平局概率（基于实力差距）
    elo_diff = abs(home_elo - away_elo)
    draw_prob = max(0.15, 0.35 - elo_diff / 2000)
    
    # 调整胜平负概率
    total = home_expected + away_expected
    home_prob = home_expected / total * (1 - draw_prob)
    away_prob = away_expected / total * (1 - draw_prob)
    
    return round(home_prob, 4), round(draw_prob, 4), round(away_prob, 4)


def probabilities_to_odds(home_prob: float, draw_prob: float, away_prob: float, margin: float = 0.08) -> tuple:
    """
    将概率转换为赔率（含庄家利润）
    
    Args:
        home_prob: 主胜概率
        draw_prob: 平局概率
        away_prob: 客胜概率
        margin: 庄家利润率（默认8%）
        
    Returns:
        (主胜赔率, 平局赔率, 客胜赔率)
    """
    # 添加庄家利润
    total = home_prob + draw_prob + away_prob
    adjusted_total = total * (1 + margin)
    
    home_odds = adjusted_total / home_prob
    draw_odds = adjusted_total / draw_prob
    away_odds = adjusted_total / away_prob
    
    return round(home_odds, 2), round(draw_odds, 2), round(away_odds, 2)


def calculate_kelly_index(odds: float, prob: float) -> float:
    """
    计算凯利指数
    
    Args:
        odds: 赔率
        prob: 概率
        
    Returns:
        凯利指数
    """
    return round(odds * prob, 4)


def generate_match_odds(home_team: str, away_team: str, match_id: str) -> Optional[Dict]:
    """
    生成比赛赔率
    
    Args:
        home_team: 主队名称
        away_team: 客队名称
        match_id: 比赛ID
        
    Returns:
        赔率数据
    """
    # 获取 FIFA 排名
    home_rank = FIFA_RANKINGS.get(home_team, 50)
    away_rank = FIFA_RANKINGS.get(away_team, 50)
    
    # 计算 ELO 评分
    home_elo, away_elo = calculate_elo_rating(home_rank, away_rank)
    
    # 计算概率
    home_prob, draw_prob, away_prob = elo_to_probabilities(home_elo, away_elo)
    
    # 计算赔率
    home_odds, draw_odds, away_odds = probabilities_to_odds(home_prob, draw_prob, away_prob)
    
    # 计算凯利指数
    kelly_home = calculate_kelly_index(home_odds, home_prob)
    kelly_draw = calculate_kelly_index(draw_odds, draw_prob)
    kelly_away = calculate_kelly_index(away_odds, away_prob)
    
    # 获取中文名
    home_cn = TEAM_NAME_CN.get(home_team, home_team)
    away_cn = TEAM_NAME_CN.get(away_team, away_team)
    
    return {
        "match_id": match_id,
        "source": "math_model",
        "home_win_odds": home_odds,
        "draw_odds": draw_odds,
        "away_win_odds": away_odds,
        "kelly_home_win": kelly_home,
        "kelly_draw": kelly_draw,
        "kelly_away_win": kelly_away
    }


def get_pending_matches() -> List[Dict]:
    """获取待采集赔率的比赛"""
    try:
        url = f"{API_BASE_URL}/api/matches?status=pending&limit=100"
        response = requests.get(url, timeout=10)
        result = response.json()
        if result.get("success"):
            return result.get("data", [])
    except Exception as e:
        print(f"获取比赛列表失败: {e}")
    return []


def upload_odds_to_api(odds_data: Dict) -> bool:
    """上传赔率数据到API"""
    try:
        url = f"{API_BASE_URL}/api/odds"
        response = requests.post(url, json=odds_data, timeout=30)
        result = response.json()
        return result.get("success", False)
    except Exception as e:
        print(f"上传赔率失败: {e}")
        return False


def main():
    """主函数"""
    print("=" * 50)
    print("数学模型赔率生成器")
    print("=" * 50)
    
    # 获取待处理比赛
    print("\n1. 获取比赛列表...")
    matches = get_pending_matches()
    print(f"   找到 {len(matches)} 场比赛")
    
    if not matches:
        print("   没有需要处理的比赛")
        return
    
    # 生成并上传赔率
    print("\n2. 生成赔率数据...")
    success_count = 0
    
    for match in matches:  # 处理所有比赛
        home = match.get("home_team_en") or match.get("home_team")
        away = match.get("away_team_en") or match.get("away_team")
        match_id = match.get("match_id")
        
        print(f"\n   {home} vs {away}")
        
        # 生成赔率
        odds = generate_match_odds(home, away, match_id)
        if odds:
            print(f"   主胜: {odds['home_win_odds']} | 平局: {odds['draw_odds']} | 客胜: {odds['away_win_odds']}")
            print(f"   凯利: {odds['kelly_home_win']} / {odds['kelly_draw']} / {odds['kelly_away_win']}")
            
            # 上传到API
            if upload_odds_to_api(odds):
                print(f"   [OK] 上传成功")
                success_count += 1
            else:
                print(f"   [FAIL] 上传失败")
        
        time.sleep(0.3)
    
    print(f"\n3. 完成! 成功处理 {success_count}/{min(10, len(matches))} 场比赛")


if __name__ == "__main__":
    main()
