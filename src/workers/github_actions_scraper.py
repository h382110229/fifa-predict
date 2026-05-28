"""
500.com GitHub Actions 赔率采集脚本
适用于云端定时运行
"""

import sys
import os
import time
import json
import re
import requests
from datetime import datetime
from typing import Dict, List, Optional

sys.stdout.reconfigure(encoding='utf-8')

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

# 配置
API_BASE_URL = os.environ.get("API_BASE_URL", "https://api.fifa-predict.hawkren.online")
JCLQ_URL = "https://trade.500.com/jczq/"

# 世界杯关键词
WORLD_CUP_KEYWORDS = ["世界杯", "FIFA", "World Cup", "卡塔尔", "2026"]


def create_driver():
    """创建 Chrome 浏览器驱动（GitHub Actions 环境）"""
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    # GitHub Actions 环境使用系统 ChromeDriver
    service = Service('/usr/bin/chromedriver')
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def fetch_all_odds() -> List[Dict]:
    """获取所有在售比赛赔率"""
    matches = []
    driver = None
    
    try:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 启动浏览器...")
        driver = create_driver()
        
        print("访问 500.com 竞彩页面...")
        driver.get(JCLQ_URL)
        time.sleep(8)
        
        # 查找所有比赛行
        rows = driver.find_elements(By.CSS_SELECTOR, "tr.bet-tb-tr")
        print(f"找到 {len(rows)} 场在售比赛")
        
        for row in rows:
            try:
                home_team = row.get_attribute("data-homesxname") or ""
                away_team = row.get_attribute("data-awaysxname") or ""
                match_id = row.get_attribute("data-fixtureid") or ""
                match_num = row.get_attribute("data-matchnum") or ""
                match_date = row.get_attribute("data-matchdate") or ""
                match_time = row.get_attribute("data-matchtime") or ""
                league = row.get_attribute("data-simpleleague") or ""
                
                # 提取赔率
                nspf_btns = row.find_elements(By.CSS_SELECTOR, ".betbtn[data-type='nspf']")
                if len(nspf_btns) >= 3:
                    home_odds = float(nspf_btns[0].get_attribute("data-sp") or 0)
                    draw_odds = float(nspf_btns[1].get_attribute("data-sp") or 0)
                    away_odds = float(nspf_btns[2].get_attribute("data-sp") or 0)
                    
                    if home_odds > 0 and draw_odds > 0 and away_odds > 0:
                        matches.append({
                            "500_match_id": match_id,
                            "match_num": match_num,
                            "home_team": home_team,
                            "away_team": away_team,
                            "match_date": match_date,
                            "match_time": match_time,
                            "league": league,
                            "home_win_odds": home_odds,
                            "draw_odds": draw_odds,
                            "away_win_odds": away_odds,
                            "source": "500.com"
                        })
            except Exception as e:
                continue
        
    except Exception as e:
        print(f"爬取失败: {e}")
    finally:
        if driver:
            driver.quit()
    
    return matches


def is_world_cup_match(match: Dict) -> bool:
    """判断是否为世界杯比赛"""
    league = match.get("league", "").lower()
    
    for keyword in WORLD_CUP_KEYWORDS:
        if keyword.lower() in league:
            return True
    
    return False


def get_db_matches() -> List[Dict]:
    """获取数据库中的比赛"""
    try:
        url = f"{API_BASE_URL}/api/matches?status=pending&limit=100"
        response = requests.get(url, timeout=30)
        result = response.json()
        if result.get("success"):
            return result.get("data", [])
    except Exception as e:
        print(f"获取数据库比赛失败: {e}")
    return []


def match_teams(odds_match: Dict, db_matches: List[Dict]) -> Optional[str]:
    """匹配 500.com 比赛与数据库比赛"""
    odds_home = odds_match.get("home_team", "").lower()
    odds_away = odds_match.get("away_team", "").lower()
    
    # 球队名称映射
    team_mapping = {
        "爱尔兰": "Ireland", "卡塔尔": "Qatar",
        "尼斯": "Nice", "圣埃蒂安": "Saint-Etienne",
        "巴西": "Brazil", "德国": "Germany",
        "阿根廷": "Argentina", "法国": "France",
        "英格兰": "England", "西班牙": "Spain",
        "荷兰": "Netherlands", "葡萄牙": "Portugal",
        "日本": "Japan", "韩国": "Korea Republic",
        "墨西哥": "Mexico", "美国": "USA",
        "摩洛哥": "Morocco", "瑞士": "Switzerland",
        "塞内加尔": "Senegal", "澳大利亚": "Australia",
        "加拿大": "Canada", "厄瓜多尔": "Ecuador",
        "乌拉圭": "Uruguay", "哥伦比亚": "Colombia",
        "丹麦": "Denmark", "波兰": "Poland",
        "克罗地亚": "Croatia", "比利时": "Belgium",
        "塞尔维亚": "Serbia", "威尔士": "Wales",
        "捷克": "Czechia", "苏格兰": "Scotland",
        "挪威": "Norway", "土耳其": "Turkey",
        "瑞典": "Sweden", "沙特": "Saudi Arabia",
        "伊朗": "Iran", "埃及": "Egypt",
    }
    
    for db_match in db_matches:
        db_home = (db_match.get("home_team_en") or db_match.get("home_team", "")).lower()
        db_away = (db_match.get("away_team_en") or db_match.get("away_team", "")).lower()
        
        # 精确匹配
        if (odds_home in db_home or db_home in odds_home) and \
           (odds_away in db_away or db_away in odds_away):
            return db_match.get("match_id")
        
        # 中文名匹配
        for cn_name, en_name in team_mapping.items():
            if cn_name in odds_home and en_name.lower() in db_home:
                if cn_name in odds_away and en_name.lower() in db_away:
                    return db_match.get("match_id")
    
    return None


def calculate_kelly(odds: float, prob: float) -> float:
    """计算凯利指数"""
    return round(odds * prob, 4)


def upload_odds(match_id: str, odds: Dict) -> bool:
    """上传赔率到 API"""
    try:
        url = f"{API_BASE_URL}/api/odds"
        data = {
            "match_id": match_id,
            "source": "500.com",
            "home_win_odds": odds["home_win_odds"],
            "draw_odds": odds["draw_odds"],
            "away_win_odds": odds["away_win_odds"],
            "kelly_home_win": calculate_kelly(odds["home_win_odds"], 0.33),
            "kelly_draw": calculate_kelly(odds["draw_odds"], 0.33),
            "kelly_away_win": calculate_kelly(odds["away_win_odds"], 0.33)
        }
        response = requests.post(url, json=data, timeout=30)
        result = response.json()
        return result.get("success", False)
    except Exception as e:
        print(f"上传失败: {e}")
        return False


def save_to_github_artifacts(matches: List[Dict]):
    """保存赔率数据（GitHub Actions 会自动上传为 artifacts）"""
    os.makedirs("logs", exist_ok=True)
    
    filename = f"logs/odds_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(matches, f, ensure_ascii=False, indent=2)
    
    print(f"已保存到 {filename}")


def main():
    print("=" * 60)
    print("500.com GitHub Actions 赔率采集")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"API: {API_BASE_URL}")
    print("=" * 60)
    
    # 获取所有在售比赛赔率
    print("\n[1] 获取 500.com 在售比赛赔率...")
    all_odds = fetch_all_odds()
    print(f"获取到 {len(all_odds)} 场比赛赔率")
    
    if not all_odds:
        print("未获取到赔率数据")
        return
    
    # 筛选世界杯比赛
    wc_odds = [m for m in all_odds if is_world_cup_match(m)]
    print(f"\n[2] 世界杯比赛: {len(wc_odds)} 场")
    
    if wc_odds:
        print("\n世界杯比赛赔率:")
        for odds in wc_odds:
            print(f"  {odds['match_num']} {odds['home_team']} vs {odds['away_team']}")
            print(f"    赔率: {odds['home_win_odds']}/{odds['draw_odds']}/{odds['away_win_odds']}")
    
    # 保存赔率数据
    print("\n[3] 保存赔率数据...")
    save_to_github_artifacts(all_odds)
    
    # 匹配数据库比赛并上传
    print("\n[4] 匹配数据库比赛...")
    db_matches = get_db_matches()
    print(f"数据库中有 {len(db_matches)} 场待处理比赛")
    
    success_count = 0
    for odds in all_odds:
        match_id = match_teams(odds, db_matches)
        if match_id:
            print(f"\n匹配成功: {odds['home_team']} vs {odds['away_team']}")
            print(f"  数据库 match_id: {match_id}")
            print(f"  竞彩赔率: {odds['home_win_odds']}/{odds['draw_odds']}/{odds['away_win_odds']}")
            
            if upload_odds(match_id, odds):
                print(f"  [OK] 上传成功")
                success_count += 1
            else:
                print(f"  [FAIL] 上传失败")
    
    print(f"\n" + "=" * 60)
    print(f"完成! 匹配并上传 {success_count} 场比赛赔率")
    
    # 统计
    print(f"\n统计:")
    print(f"  500.com 在售比赛: {len(all_odds)} 场")
    print(f"  世界杯比赛: {len(wc_odds)} 场")
    print(f"  数据库待处理: {len(db_matches)} 场")
    print(f"  成功匹配上传: {success_count} 场")


if __name__ == "__main__":
    main()
