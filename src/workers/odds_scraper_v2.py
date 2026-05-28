"""
500.com 竞彩赔率爬虫 v2
使用 Selenium 或 requests 获取真实赔率数据
"""

import requests
import re
import json
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional

sys.stdout.reconfigure(encoding='utf-8')

# 配置
API_BASE_URL = "https://api.fifa-predict.hawkren.online"

# 500.com 竞彩足球胜平负页面
JCLQ_URL = "https://trade.500.com/jczq/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://www.500.com/",
    "Cookie": "PHPSESSID=abc123; UniqueKey=xyz789"
}

# 世界杯比赛映射（500.com比赛ID -> 我们的match_id）
MATCH_MAPPING = {
    # 需要根据实际500.com的比赛ID进行映射
}


def fetch_500_page() -> Optional[str]:
    """获取500.com竞彩页面"""
    try:
        session = requests.Session()
        session.headers.update(HEADERS)
        
        # 先访问主页获取cookies
        session.get("https://www.500.com/", timeout=10)
        time.sleep(1)
        
        # 访问竞彩页面
        response = session.get(JCLQ_URL, timeout=15)
        response.encoding = 'gbk'
        return response.text
    except Exception as e:
        print(f"获取页面失败: {e}")
        return None


def parse_odds_from_html(html: str) -> List[Dict]:
    """从HTML解析赔率数据"""
    matches = []
    
    try:
        # 查找比赛数据（500.com使用JavaScript渲染，需要找到数据变量）
        
        # 方法1: 查找内嵌的JSON数据
        json_pattern = r'var\s+matchData\s*=\s*(\[.*?\]);'
        json_match = re.search(json_pattern, html, re.DOTALL)
        
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                for item in data:
                    matches.append({
                        "match_id": str(item.get("matchid", "")),
                        "home_team": item.get("homesxname", ""),
                        "away_team": item.get("awaysxname", ""),
                        "home_win_odds": float(item.get("win", 0)),
                        "draw_odds": float(item.get("draw", 0)),
                        "away_win_odds": float(item.get("lost", 0)),
                        "source": "500.com"
                    })
            except json.JSONDecodeError:
                pass
        
        # 方法2: 查找表格中的赔率数据
        if not matches:
            # 查找类似 <td class="odds">2.15</td> 的模式
            row_pattern = r'<tr[^>]*data-matchid="(\d+)"[^>]*>(.*?)</tr>'
            rows = re.findall(row_pattern, html, re.DOTALL)
            
            for match_id, row in rows:
                odds_pattern = r'<td[^>]*class="[^"]*sp[^"]*"[^>]*>([\d.]+)</td>'
                odds = re.findall(odds_pattern, row)
                
                if len(odds) >= 3:
                    # 提取队名
                    team_pattern = r'<td[^>]*class="[^"]*team[^"]*"[^>]*>.*?<a[^>]*>(.*?)</a>'
                    teams = re.findall(team_pattern, row, re.DOTALL)
                    
                    if len(teams) >= 2:
                        matches.append({
                            "match_id": match_id,
                            "home_team": teams[0].strip(),
                            "away_team": teams[1].strip(),
                            "home_win_odds": float(odds[0]),
                            "draw_odds": float(odds[1]),
                            "away_win_odds": float(odds[2]),
                            "source": "500.com"
                        })
        
        # 方法3: 查找JavaScript变量
        if not matches:
            js_patterns = [
                r'"win":\s*"?([\d.]+)"?.*?"draw":\s*"?([\d.]+)"?.*?"lost":\s*"?([\d.]+)"?',
                r'sp_f\s*=\s*"([\d.]+),([\d.]+),([\d.]+)"',
            ]
            
            for pattern in js_patterns:
                js_match = re.search(pattern, html)
                if js_match:
                    print(f"找到赔率数据模式: {pattern}")
                    print(f"数据: {js_match.groups()}")
                    
    except Exception as e:
        print(f"解析HTML失败: {e}")
    
    return matches


def fetch_500_api_data() -> List[Dict]:
    """尝试通过API获取数据"""
    matches = []
    
    # 可能的API端点
    api_urls = [
        "https://trade.500.com/jczq/data/match.json",
        "https://trade.500.com/jczq/getmatch.php?playid=269",
        "https://trade.500.com/jczq/xml/spf.xml",
        "https://trade.500.com/kaijiang/jczq.php",
    ]
    
    session = requests.Session()
    session.headers.update(HEADERS)
    session.get("https://www.500.com/", timeout=10)
    
    for url in api_urls:
        try:
            print(f"尝试API: {url}")
            response = session.get(url, timeout=10)
            
            if response.status_code == 200:
                print(f"  状态: {response.status_code}")
                print(f"  内容类型: {response.headers.get('content-type', 'unknown')}")
                print(f"  内容长度: {len(response.content)} bytes")
                
                # 尝试解析JSON
                try:
                    data = response.json()
                    print(f"  JSON数据: {str(data)[:200]}...")
                except:
                    # 尝试解析XML
                    content = response.content.decode('gbk', errors='ignore')
                    print(f"  文本内容: {content[:200]}...")
                    
        except Exception as e:
            print(f"  失败: {e}")
    
    return matches


def calculate_kelly(odds: float, prob: float) -> float:
    """计算凯利指数"""
    return round(odds * prob, 4)


def generate_odds_from_model(home_team: str, away_team: str, match_id: str) -> Dict:
    """基于数学模型生成赔率（备用方案）"""
    # FIFA 排名
    rankings = {
        "Brazil": 3, "Germany": 14, "Argentina": 1, "France": 2,
        "England": 4, "Spain": 10, "Netherlands": 7, "Portugal": 8,
        "Belgium": 5, "Croatia": 6, "Japan": 18, "Korea Republic": 25,
        "Mexico": 15, "USA": 13, "Morocco": 11, "Switzerland": 12,
        "Senegal": 20, "Australia": 23, "Canada": 26, "Ecuador": 27,
        "Uruguay": 16, "Colombia": 17, "Denmark": 19, "Poland": 33,
        "Serbia": 35, "Wales": 34, "Czechia": 36, "Scotland": 37,
        "Norway": 38, "Turkey": 29, "Sweden": 30, "Qatar": 31,
        "Saudi Arabia": 32, "Iran": 21, "Egypt": 28, "Nigeria": 41,
        "Cameroon": 42, "Ghana": 43, "Ivory Coast": 44, "Algeria": 45,
        "Tunisia": 46, "Paraguay": 47, "Bosnia-H.": 48, "Haiti": 49,
        "Cape Verde": 50, "Curaçao": 80, "Jordan": 65, "New Zealand": 100,
        "Iraq": 55
    }
    
    home_rank = rankings.get(home_team, 50)
    away_rank = rankings.get(away_team, 50)
    
    # 计算ELO
    home_elo = 1600 + (100 - home_rank) * 5 + 100  # 主场优势
    away_elo = 1600 + (100 - away_rank) * 5
    
    # 计算概率
    home_expected = 1 / (1 + 10 ** ((away_elo - home_elo) / 400))
    draw_prob = max(0.15, 0.35 - abs(home_elo - away_elo) / 2000)
    home_prob = home_expected * (1 - draw_prob)
    away_prob = (1 - home_expected) * (1 - draw_prob)
    
    # 计算赔率（含8%利润率）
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
    """上传赔率到API"""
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
    print("500.com 竞彩赔率爬虫 v2")
    print("=" * 60)
    
    # 方法1: 尝试API获取
    print("\n[1] 尝试通过API获取赔率数据...")
    api_matches = fetch_500_api_data()
    
    if api_matches:
        print(f"\n获取到 {len(api_matches)} 场比赛赔率")
    else:
        print("\nAPI获取失败，尝试解析HTML...")
    
    # 方法2: 解析HTML
    print("\n[2] 获取500.com页面...")
    html = fetch_500_page()
    
    if html:
        print(f"页面大小: {len(html)} bytes")
        
        # 保存HTML用于调试
        with open("500_page.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("页面已保存到 500_page.html")
        
        html_matches = parse_odds_from_html(html)
        print(f"从HTML解析到 {len(html_matches)} 场比赛")
        
        if html_matches:
            api_matches.extend(html_matches)
    
    # 方法3: 使用数学模型生成（备用）
    if not api_matches:
        print("\n[3] 使用数学模型生成赔率...")
        
        pending = get_pending_matches()
        print(f"获取到 {len(pending)} 场待处理比赛")
        
        success_count = 0
        for match in pending:
            home = match.get("home_team_en") or match.get("home_team")
            away = match.get("away_team_en") or match.get("away_team")
            match_id = match.get("match_id")
            
            odds = generate_odds_from_model(home, away, match_id)
            print(f"\n{home} vs {away}")
            print(f"  赔率: {odds['home_win_odds']} / {odds['draw_odds']} / {odds['away_win_odds']}")
            
            if upload_odds(odds):
                print(f"  [OK] 上传成功")
                success_count += 1
            else:
                print(f"  [FAIL] 上传失败")
            
            time.sleep(0.5)
        
        print(f"\n完成! 成功处理 {success_count}/{len(pending)} 场比赛")
    else:
        # 上传从500.com获取的赔率
        print(f"\n上传 {len(api_matches)} 场比赛赔率...")
        success_count = 0
        
        for odds in api_matches[:10]:
            print(f"\n{odds.get('home_team', '?')} vs {odds.get('away_team', '?')}")
            print(f"  赔率: {odds.get('home_win_odds', 0)} / {odds.get('draw_odds', 0)} / {odds.get('away_win_odds', 0)}")
            
            if upload_odds(odds):
                print(f"  [OK] 上传成功")
                success_count += 1
            else:
                print(f"  [FAIL] 上传失败")
            
            time.sleep(0.5)
        
        print(f"\n完成! 成功上传 {success_count}/{min(10, len(api_matches))} 场赔率")


if __name__ == "__main__":
    main()
