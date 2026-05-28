"""
批量 AI 分析脚本
为所有未分析的比赛调用 LongCat API 生成预测
"""

import requests
import time
import sys
import json

sys.stdout.reconfigure(encoding='utf-8')

API_BASE_URL = "https://api.fifa-predict.hawkren.online"


def get_unanalyzed_matches():
    """获取未分析的比赛"""
    try:
        url = f"{API_BASE_URL}/api/matches?status=pending&limit=100"
        response = requests.get(url, timeout=30)
        result = response.json()
        if result.get("success"):
            matches = result.get("data", [])
            # 过滤掉已有预测的比赛
            unanalyzed = []
            for match in matches:
                match_id = match.get("match_id")
                pred_url = f"{API_BASE_URL}/api/matches/{match_id}/predictions/latest"
                try:
                    pred_resp = requests.get(pred_url, timeout=10)
                    pred_result = pred_resp.json()
                    if not pred_result.get("success"):
                        unanalyzed.append(match)
                except:
                    unanalyzed.append(match)
            return unanalyzed
    except Exception as e:
        print(f"获取比赛列表失败: {e}")
    return []


def analyze_match(match_id):
    """分析单场比赛"""
    try:
        url = f"{API_BASE_URL}/api/analyze/{match_id}"
        response = requests.post(url, timeout=60)
        result = response.json()
        return result.get("success", False)
    except Exception as e:
        print(f"分析失败: {e}")
        return False


def main():
    print("=" * 50)
    print("批量 AI 分析")
    print("=" * 50)
    
    # 获取未分析的比赛
    print("\n1. 获取未分析比赛...")
    matches = get_unanalyzed_matches()
    print(f"   找到 {len(matches)} 场待分析比赛")
    
    if not matches:
        print("   所有比赛已分析完成")
        return
    
    # 批量分析
    print("\n2. 开始分析...")
    success_count = 0
    
    for i, match in enumerate(matches, 1):
        match_id = match.get("match_id")
        home = match.get("home_team")
        away = match.get("away_team")
        
        print(f"\n   [{i}/{len(matches)}] {home} vs {away}")
        
        if analyze_match(match_id):
            print(f"   [OK] 分析成功")
            success_count += 1
        else:
            print(f"   [FAIL] 分析失败")
        
        # 避免请求过快
        time.sleep(2)
    
    print(f"\n3. 完成! 成功分析 {success_count}/{len(matches)} 场比赛")


if __name__ == "__main__":
    main()
