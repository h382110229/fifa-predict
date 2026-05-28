"""
500.com 竞彩赔率爬虫
爬取竞彩足球赔率数据并上传到 Workers API
"""

import requests
import re
import json
import time
from datetime import datetime
from typing import Optional, Dict, List

# 配置
API_BASE_URL = "https://api.fifa-predict.hawkren.online"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://trade.500.com/jczq/"
}


def fetch_500_odds_page() -> Optional[str]:
    """
    获取500.com竞彩赔率页面
    
    Returns:
        HTML内容
    """
    try:
        url = "https://trade.500.com/jczq/"
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.encoding = 'gbk'  # 500.com 使用 GBK 编码
        return response.text
    except Exception as e:
        print(f"获取500.com页面失败: {e}")
        return None


def parse_match_odds(html: str) -> List[Dict]:
    """
    解析比赛赔率数据
    
    Args:
        html: HTML内容
        
    Returns:
        赔率数据列表
    """
    matches = []
    
    try:
        # 匹配比赛数据的正则表达式
        # 500.com 的 HTML 结构可能会变化，需要根据实际情况调整
        
        # 查找比赛行
        match_pattern = r'<tr[^>]*class="[^"]*item[^"]*"[^>]*>(.*?)</tr>'
        match_rows = re.findall(match_pattern, html, re.DOTALL)
        
        for row in match_rows:
            try:
                # 提取比赛ID
                id_match = re.search(r'matchid=(\d+)', row)
                if not id_match:
                    continue
                match_id = id_match.group(1)
                
                # 提取球队名称
                team_pattern = r'<td[^>]*class="[^"]*team[^"]*"[^>]*>.*?<a[^>]*>(.*?)</a>.*?<a[^>]*>(.*?)</a>'
                team_match = re.search(team_pattern, row, re.DOTALL)
                if not team_match:
                    continue
                
                home_team = team_match.group(1).strip()
                away_team = team_match.group(2).strip()
                
                # 提取赔率
                odds_pattern = r'<td[^>]*class="[^"]*odds[^"]*"[^>]*>([\d.]+)</td>'
                odds_matches = re.findall(odds_pattern, row)
                
                if len(odds_matches) >= 3:
                    home_win_odds = float(odds_matches[0])
                    draw_odds = float(odds_matches[1])
                    away_win_odds = float(odds_matches[2])
                    
                    # 计算凯利指数（简化计算）
                    # 凯利指数 = 赔率 × 概率
                    total = 1/home_win_odds + 1/draw_odds + 1/away_win_odds
                    home_prob = (1/home_win_odds) / total
                    draw_prob = (1/draw_odds) / total
                    away_prob = (1/away_win_odds) / total
                    
                    kelly_home = home_win_odds * home_prob
                    kelly_draw = draw_odds * draw_prob
                    kelly_away = away_win_odds * away_prob
                    
                    matches.append({
                        "match_id": match_id,
                        "home_team": home_team,
                        "away_team": away_team,
                        "source": "500.com",
                        "home_win_odds": home_win_odds,
                        "draw_odds": draw_odds,
                        "away_win_odds": away_win_odds,
                        "kelly_home_win": round(kelly_home, 4),
                        "kelly_draw": round(kelly_draw, 4),
                        "kelly_away_win": round(kelly_away, 4),
                        "snapshot_time": datetime.now().isoformat()
                    })
                    
            except Exception as e:
                print(f"解析比赛行失败: {e}")
                continue
                
    except Exception as e:
        print(f"解析HTML失败: {e}")
    
    return matches


def upload_odds_to_api(odds_data: Dict) -> bool:
    """
    上传赔率数据到API
    
    Args:
        odds_data: 赔率数据
        
    Returns:
        是否成功
    """
    try:
        url = f"{API_BASE_URL}/api/odds"
        response = requests.post(url, json=odds_data, timeout=10)
        result = response.json()
        return result.get("success", False)
    except Exception as e:
        print(f"上传赔率失败: {e}")
        return False


def get_pending_matches() -> List[Dict]:
    """
    获取待采集赔率的比赛列表
    
    Returns:
        比赛列表
    """
    try:
        url = f"{API_BASE_URL}/api/matches?status=pending&limit=100"
        response = requests.get(url, timeout=10)
        result = response.json()
        if result.get("success"):
            return result.get("data", [])
    except Exception as e:
        print(f"获取比赛列表失败: {e}")
    return []


def main():
    """主函数"""
    print("=" * 50)
    print("500.com 竞彩赔率爬虫")
    print("=" * 50)
    
    # 获取待采集的比赛
    print("\n1. 获取待采集比赛列表...")
    pending_matches = get_pending_matches()
    print(f"   找到 {len(pending_matches)} 场待采集比赛")
    
    if not pending_matches:
        print("   没有需要采集的比赛")
        return
    
    # 获取500.com赔率页面
    print("\n2. 获取500.com赔率页面...")
    html = fetch_500_odds_page()
    if not html:
        print("   获取页面失败")
        return
    
    # 解析赔率数据
    print("\n3. 解析赔率数据...")
    odds_list = parse_match_odds(html)
    print(f"   解析到 {len(odds_list)} 场比赛赔率")
    
    if not odds_list:
        print("   没有解析到赔率数据")
        print("   注意: 500.com 页面结构可能已变化，需要更新解析规则")
        return
    
    # 上传赔率数据
    print("\n4. 上传赔率数据到API...")
    success_count = 0
    for odds in odds_list[:5]:  # 先测试前5场
        print(f"   上传 {odds['home_team']} vs {odds['away_team']}...")
        if upload_odds_to_api(odds):
            success_count += 1
            print(f"   ✓ 成功")
        else:
            print(f"   ✗ 失败")
        time.sleep(0.5)  # 避免请求过快
    
    print(f"\n5. 完成! 成功上传 {success_count}/{min(5, len(odds_list))} 场赔率数据")


if __name__ == "__main__":
    main()
