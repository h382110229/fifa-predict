"""
500.com Selenium 竞彩赔率爬虫 v2
解析 data-sp 属性获取真实赔率
"""

import sys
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
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# 配置
API_BASE_URL = "https://api.fifa-predict.hawkren.online"
JCLQ_URL = "https://trade.500.com/jczq/"


def create_driver():
    """创建 Chrome 浏览器驱动"""
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def fetch_odds_with_selenium() -> List[Dict]:
    """使用 Selenium 获取赔率数据"""
    matches = []
    driver = None
    
    try:
        print("启动浏览器...")
        driver = create_driver()
        
        print("访问 500.com 竞彩页面...")
        driver.get(JCLQ_URL)
        
        # 等待页面加载
        time.sleep(8)
        
        print(f"页面标题: {driver.title}")
        
        # 查找所有比赛行
        rows = driver.find_elements(By.CSS_SELECTOR, "tr.bet-tb-tr")
        print(f"找到 {len(rows)} 场比赛")
        
        for row in rows:
            try:
                # 提取比赛信息
                home_team = row.get_attribute("data-homesxname") or ""
                away_team = row.get_attribute("data-awaysxname") or ""
                match_id = row.get_attribute("data-fixtureid") or row.get_attribute("data-matchid") or ""
                match_num = row.get_attribute("data-matchnum") or ""
                match_date = row.get_attribute("data-matchdate") or ""
                match_time = row.get_attribute("data-matchtime") or ""
                
                # 提取赔率（不让球胜平负）
                nspf_btns = row.find_elements(By.CSS_SELECTOR, ".betbtn[data-type='nspf']")
                if len(nspf_btns) >= 3:
                    home_odds = float(nspf_btns[0].get_attribute("data-sp") or 0)
                    draw_odds = float(nspf_btns[1].get_attribute("data-sp") or 0)
                    away_odds = float(nspf_btns[2].get_attribute("data-sp") or 0)
                    
                    if home_odds > 0 and draw_odds > 0 and away_odds > 0:
                        matches.append({
                            "match_id": match_id,
                            "match_num": match_num,
                            "home_team": home_team,
                            "away_team": away_team,
                            "match_date": match_date,
                            "match_time": match_time,
                            "home_win_odds": home_odds,
                            "draw_odds": draw_odds,
                            "away_win_odds": away_odds,
                            "source": "500.com"
                        })
                        print(f"  {match_num} {home_team} vs {away_team}: {home_odds}/{draw_odds}/{away_odds}")
                
            except Exception as e:
                continue
        
        # 如果没有找到，尝试解析页面源码
        if not matches:
            print("\n尝试解析页面源码...")
            page_source = driver.page_source
            
            # 使用正则表达式提取
            pattern = r'data-homesxname="([^"]*)".*?data-awaysxname="([^"]*)".*?data-fixtureid="([^"]*)".*?data-type="nspf".*?data-sp="([\d.]+)".*?data-sp="([\d.]+)".*?data-sp="([\d.]+)"'
            
            for match in re.finditer(pattern, page_source, re.DOTALL):
                try:
                    home_team, away_team, match_id, home_odds, draw_odds, away_odds = match.groups()
                    matches.append({
                        "match_id": match_id,
                        "home_team": home_team,
                        "away_team": away_team,
                        "home_win_odds": float(home_odds),
                        "draw_odds": float(draw_odds),
                        "away_win_odds": float(away_odds),
                        "source": "500.com"
                    })
                    print(f"  {home_team} vs {away_team}: {home_odds}/{draw_odds}/{away_odds}")
                except:
                    continue
        
    except Exception as e:
        print(f"爬取失败: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        if driver:
            driver.quit()
            print("\n浏览器已关闭")
    
    return matches


def upload_odds(odds_data: Dict) -> bool:
    """上传赔率到 API"""
    try:
        url = f"{API_BASE_URL}/api/odds"
        response = requests.post(url, json=odds_data, timeout=30)
        result = response.json()
        return result.get("success", False)
    except Exception as e:
        print(f"上传失败: {e}")
        return False


def get_pending_matches() -> List[Dict]:
    """获取待处理比赛"""
    try:
        url = f"{API_BASE_URL}/api/matches?status=pending&limit=100"
        response = requests.get(url, timeout=30)
        result = response.json()
        if result.get("success"):
            return result.get("data", [])
    except Exception as e:
        print(f"获取比赛失败: {e}")
    return []


def map_500_to_match_id(odds_match_id: str, pending_matches: List[Dict]) -> Optional[str]:
    """将 500.com 的比赛ID映射到我们的match_id"""
    # 这里需要根据实际情况进行映射
    # 暂时返回 None，需要手动匹配
    return None


def main():
    print("=" * 60)
    print("500.com Selenium 竞彩赔率爬虫 v2")
    print("=" * 60)
    
    # 获取真实赔率
    print("\n[1] 使用 Selenium 获取 500.com 赔率...")
    real_odds = fetch_odds_with_selenium()
    
    if real_odds:
        print(f"\n成功获取 {len(real_odds)} 场真实赔率")
        
        # 获取待处理比赛（用于映射）
        pending = get_pending_matches()
        
        # 保存赔率数据到文件
        with open("500_real_odds.json", "w", encoding="utf-8") as f:
            json.dump(real_odds, f, ensure_ascii=False, indent=2)
        print("赔率数据已保存到 500_real_odds.json")
        
        # 显示获取到的赔率
        print("\n获取到的真实竞彩赔率:")
        print("-" * 60)
        for odds in real_odds:
            print(f"{odds.get('match_num', '?')} {odds.get('home_team', '?')} vs {odds.get('away_team', '?')}")
            print(f"  竞彩赔率: {odds.get('home_win_odds', 0)} / {odds.get('draw_odds', 0)} / {odds.get('away_win_odds', 0)}")
            print(f"  比赛时间: {odds.get('match_date', '?')} {odds.get('match_time', '?')}")
        
        print("\n注意: 500.com 的比赛需要与数据库中的比赛进行匹配")
        print("请检查 500_real_odds.json 文件，手动匹配后上传")
    else:
        print("\n未获取到真实赔率")


if __name__ == "__main__":
    main()
