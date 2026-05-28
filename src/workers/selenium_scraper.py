"""
500.com Selenium 竞彩赔率爬虫
使用浏览器自动化获取真实赔率数据
"""

import sys
import time
import json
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
    options.add_argument('--headless')  # 无头模式
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    # 自动下载并管理 ChromeDriver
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
        time.sleep(5)
        
        # 等待比赛列表出现
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CLASS_NAME, "match-list"))
            )
        except:
            print("等待超时，尝试继续...")
        
        # 打印页面标题
        print(f"页面标题: {driver.title}")
        
        # 保存页面截图
        driver.save_screenshot("500_screenshot.png")
        print("截图已保存到 500_screenshot.png")
        
        # 尝试查找比赛数据
        print("\n查找比赛数据...")
        
        # 方法1: 查找表格行
        rows = driver.find_elements(By.CSS_SELECTOR, "tr[data-mid], tr.match-item, tr.bet-item")
        print(f"找到 {len(rows)} 个比赛行")
        
        for row in rows:
            try:
                # 提取比赛ID
                match_id = row.get_attribute("data-mid") or row.get_attribute("data-matchid") or ""
                
                # 提取队名
                teams = row.find_elements(By.CSS_SELECTOR, ".team-name, .team, td.team a")
                if len(teams) >= 2:
                    home_team = teams[0].text.strip()
                    away_team = teams[1].text.strip()
                else:
                    # 尝试其他选择器
                    team_cells = row.find_elements(By.CSS_SELECTOR, "td")
                    if len(team_cells) >= 3:
                        home_team = team_cells[1].text.strip()
                        away_team = team_cells[2].text.strip()
                    else:
                        continue
                
                # 提取赔率
                odds_cells = row.find_elements(By.CSS_SELECTOR, ".sp, .odds, td.spf td")
                if len(odds_cells) >= 3:
                    try:
                        home_odds = float(odds_cells[0].text.strip())
                        draw_odds = float(odds_cells[1].text.strip())
                        away_odds = float(odds_cells[2].text.strip())
                        
                        matches.append({
                            "match_id": match_id,
                            "home_team": home_team,
                            "away_team": away_team,
                            "home_win_odds": home_odds,
                            "draw_odds": draw_odds,
                            "away_win_odds": away_odds,
                            "source": "500.com"
                        })
                        print(f"  {home_team} vs {away_team}: {home_odds}/{draw_odds}/{away_odds}")
                    except ValueError:
                        pass
            except Exception as e:
                continue
        
        # 方法2: 通过 JavaScript 获取数据
        if not matches:
            print("\n尝试通过 JavaScript 获取数据...")
            try:
                js_data = driver.execute_script("""
                    // 尝试获取比赛数据变量
                    if (typeof matchData !== 'undefined') return JSON.stringify(matchData);
                    if (typeof g_matchData !== 'undefined') return JSON.stringify(g_matchData);
                    
                    // 尝试从页面元素提取
                    var rows = document.querySelectorAll('tr[data-mid]');
                    var data = [];
                    rows.forEach(function(row) {
                        var mid = row.getAttribute('data-mid');
                        var teams = row.querySelectorAll('.team-name');
                        var odds = row.querySelectorAll('.sp');
                        if (teams.length >= 2 && odds.length >= 3) {
                            data.push({
                                match_id: mid,
                                home_team: teams[0].textContent,
                                away_team: teams[1].textContent,
                                home_win_odds: parseFloat(odds[0].textContent),
                                draw_odds: parseFloat(odds[1].textContent),
                                away_win_odds: parseFloat(odds[2].textContent)
                            });
                        }
                    });
                    return JSON.stringify(data);
                """)
                
                if js_data:
                    data = json.loads(js_data)
                    if isinstance(data, list):
                        matches.extend(data)
                        print(f"从 JavaScript 获取到 {len(data)} 场比赛")
            except Exception as e:
                print(f"JavaScript 获取失败: {e}")
        
        # 方法3: 解析页面源码
        if not matches:
            print("\n解析页面源码...")
            page_source = driver.page_source
            
            # 保存页面源码
            with open("500_source.html", "w", encoding="utf-8") as f:
                f.write(page_source)
            print("页面源码已保存到 500_source.html")
            
            # 查找数据模式
            import re
            
            # 查找 JSON 数据
            json_patterns = [
                r'var\s+matchData\s*=\s*(\[.*?\]);',
                r'var\s+g_matchData\s*=\s*(\[.*?\]);',
                r'"matches":\s*(\[.*?\])',
            ]
            
            for pattern in json_patterns:
                match = re.search(pattern, page_source, re.DOTALL)
                if match:
                    try:
                        data = json.loads(match.group(1))
                        print(f"找到数据模式: {pattern[:30]}...")
                        print(f"数据条数: {len(data)}")
                        if isinstance(data, list) and len(data) > 0:
                            print(f"第一条: {json.dumps(data[0], ensure_ascii=False)[:200]}")
                    except json.JSONDecodeError as e:
                        print(f"JSON 解析失败: {e}")
        
    except Exception as e:
        print(f"爬取失败: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        if driver:
            driver.quit()
            print("\n浏览器已关闭")
    
    return matches


def calculate_kelly(odds: float, prob: float) -> float:
    """计算凯利指数"""
    return round(odds * prob, 4)


def generate_odds_from_model(home_team: str, away_team: str, match_id: str) -> Dict:
    """基于数学模型生成赔率（备用方案）"""
    rankings = {
        "Brazil": 3, "Germany": 14, "Argentina": 1, "France": 2,
        "England": 4, "Spain": 10, "Netherlands": 7, "Portugal": 8,
        "Belgium": 5, "Croatia": 6, "Japan": 18, "Korea Republic": 25,
        "Mexico": 15, "USA": 13, "Morocco": 11, "Switzerland": 12,
        "Senegal": 20, "Australia": 23, "Canada": 26, "Ecuador": 27,
        "Uruguay": 16, "Colombia": 17, "Denmark": 19, "Poland": 33,
        "Czechia": 36, "Scotland": 37, "Turkey": 29, "Sweden": 30,
        "Qatar": 31, "Saudi Arabia": 32, "Iran": 21, "Egypt": 28,
        "Nigeria": 41, "Cameroon": 42, "Ghana": 43, "Ivory Coast": 44,
        "Algeria": 45, "Tunisia": 46, "Paraguay": 47, "Bosnia-H.": 48,
        "Haiti": 49, "Cape Verde": 50, "Curaçao": 80, "Jordan": 65,
        "New Zealand": 100, "Iraq": 55, "Serbia": 35, "Wales": 34,
        "Norway": 38, "Panama": 55, "Congo DR": 60, "Uzbekistan": 65
    }
    
    home_rank = rankings.get(home_team, 50)
    away_rank = rankings.get(away_team, 50)
    
    home_elo = 1600 + (100 - home_rank) * 5 + 100
    away_elo = 1600 + (100 - away_rank) * 5
    
    home_expected = 1 / (1 + 10 ** ((away_elo - home_elo) / 400))
    draw_prob = max(0.15, 0.35 - abs(home_elo - away_elo) / 2000)
    home_prob = home_expected * (1 - draw_prob)
    away_prob = (1 - home_expected) * (1 - draw_prob)
    
    total = 1.08
    home_odds = round(total / home_prob, 2)
    draw_odds = round(total / draw_prob, 2)
    away_odds = round(total / away_prob, 2)
    
    return {
        "match_id": match_id,
        "source": "math_model",
        "home_win_odds": home_odds,
        "draw_odds": draw_odds,
        "away_win_odds": away_odds,
        "kelly_home_win": calculate_kelly(home_odds, home_prob),
        "kelly_draw": calculate_kelly(draw_odds, draw_prob),
        "kelly_away_win": calculate_kelly(away_odds, away_prob)
    }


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


def main():
    print("=" * 60)
    print("500.com Selenium 竞彩赔率爬虫")
    print("=" * 60)
    
    # 方法1: 使用 Selenium 获取真实赔率
    print("\n[1] 使用 Selenium 获取 500.com 赔率...")
    real_odds = fetch_odds_with_selenium()
    
    if real_odds:
        print(f"\n成功获取 {len(real_odds)} 场真实赔率")
        
        # 上传真实赔率
        success_count = 0
        for odds in real_odds:
            print(f"\n{odds.get('home_team')} vs {odds.get('away_team')}")
            print(f"  竞彩赔率: {odds.get('home_win_odds')} / {odds.get('draw_odds')} / {odds.get('away_win_odds')}")
            
            if upload_odds(odds):
                print(f"  [OK] 上传成功")
                success_count += 1
            else:
                print(f"  [FAIL] 上传失败")
        
        print(f"\n完成! 上传 {success_count}/{len(real_odds)} 场真实赔率")
    else:
        print("\n无法获取真实赔率，使用数学模型生成...")
        
        # 方法2: 使用数学模型生成
        pending = get_pending_matches()
        print(f"获取到 {len(pending)} 场待处理比赛")
        
        success_count = 0
        for match in pending:
            home = match.get("home_team_en") or match.get("home_team")
            away = match.get("away_team_en") or match.get("away_team")
            match_id = match.get("match_id")
            
            odds = generate_odds_from_model(home, away, match_id)
            print(f"\n{home} vs {away}")
            print(f"  模型赔率: {odds['home_win_odds']} / {odds['draw_odds']} / {odds['away_win_odds']}")
            
            if upload_odds(odds):
                print(f"  [OK] 上传成功")
                success_count += 1
            else:
                print(f"  [FAIL] 上传失败")
            
            time.sleep(0.3)
        
        print(f"\n完成! 成功处理 {success_count}/{len(pending)} 场比赛")


if __name__ == "__main__":
    main()
