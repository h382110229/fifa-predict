"""
FIFA Predict 2026 - 数据采集Worker
负责定时采集赔率数据和比赛信息
"""

from typing import Any
from datetime import datetime

from odds_collector import OddsCollector
from storage import Storage


class OddsCollectorWorker:
    """
    赔率采集Worker
    处理定时任务和手动触发的数据采集
    """
    
    def __init__(self, env: Any):
        """
        初始化Worker
        
        Args:
            env: Cloudflare Workers环境变量
        """
        self.env = env
        
        # 初始化存储
        self.storage = Storage(db=env.DB, kv=env.CACHE)
        
        # 初始化赔率采集器
        self.collector = OddsCollector(config={
            "football_api_key": env.FOOTBALL_API_KEY if hasattr(env, 'FOOTBALL_API_KEY') else "",
            "juhe_api_key": env.JUHE_API_KEY if hasattr(env, 'JUHE_API_KEY') else ""
        })
    
    async def collect_all_matches(self) -> dict:
        """
        采集所有比赛数据
        
        Returns:
            执行结果
        """
        print(f"[{datetime.now()}] 开始采集比赛数据...")
        
        try:
            # 获取所有比赛
            matches = await self.collector.collect_all_matches()
            
            if not matches:
                return {
                    "success": False,
                    "message": "未获取到比赛数据",
                    "count": 0
                }
            
            # 转换为字典格式
            matches_dict = [self.collector.match_to_dict(m) for m in matches]
            
            # 存入数据库
            count = await self.storage.insert_matches(matches_dict)
            
            print(f"[成功] 采集到 {len(matches)} 场比赛，成功存入 {count} 场")
            
            return {
                "success": True,
                "message": f"成功采集 {count} 场比赛",
                "count": count,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"[失败] 采集比赛数据出错: {e}")
            return {
                "success": False,
                "message": str(e),
                "count": 0
            }
    
    async def collect_match_odds(self, match_id: str = None) -> dict:
        """
        采集赔率数据
        
        Args:
            match_id: 指定比赛ID，为空则采集所有比赛
            
        Returns:
            执行结果
        """
        print(f"[{datetime.now()}] 开始采集赔率数据...")
        
        try:
            if match_id:
                # 采集单场比赛赔率
                odds = await self.collector.collect_match_odds(match_id)
                if odds:
                    odds_dict = self.collector.odds_to_dict(odds)
                    await self.storage.insert_odds(odds_dict)
                    return {
                        "success": True,
                        "message": f"成功采集比赛 {match_id} 的赔率",
                        "count": 1
                    }
                else:
                    return {
                        "success": False,
                        "message": f"未获取到比赛 {match_id} 的赔率",
                        "count": 0
                    }
            else:
                # 采集所有比赛赔率
                matches = await self.storage.get_all_matches(status="pending")
                
                count = 0
                for match in matches:
                    odds = await self.collector.collect_match_odds(match["match_id"])
                    if odds:
                        odds_dict = self.collector.odds_to_dict(odds)
                        await self.storage.insert_odds(odds_dict)
                        count += 1
                
                print(f"[成功] 采集了 {count} 场比赛的赔率")
                
                return {
                    "success": True,
                    "message": f"成功采集 {count} 场比赛的赔率",
                    "count": count,
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"[失败] 采集赔率数据出错: {e}")
            return {
                "success": False,
                "message": str(e),
                "count": 0
            }
    
    async def update_match_results(self) -> dict:
        """
        更新比赛结果
        
        Returns:
            执行结果
        """
        print(f"[{datetime.now()}] 开始更新比赛结果...")
        
        try:
            # 获取所有进行中的比赛
            ongoing_matches = await self.storage.get_all_matches(status="ongoing")
            
            count = 0
            for match in ongoing_matches:
                # 这里应该从数据源获取比赛结果
                # 目前使用模拟数据
                print(f"  检查比赛 {match['match_id']} 的结果...")
                # 实际实现需要调用数据源API获取比赛结果
            
            return {
                "success": True,
                "message": f"更新了 {count} 场比赛的结果",
                "count": count,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"[失败] 更新比赛结果出错: {e}")
            return {
                "success": False,
                "message": str(e),
                "count": 0
            }
    
    async def run_scheduled_task(self, task_type: str) -> dict:
        """
        执行定时任务
        
        Args:
            task_type: 任务类型
                - "daily": 每日采集
                - "pre_match": 赛前密集采集
                - "match_day": 比赛日采集
                - "update_results": 更新比赛结果
        
        Returns:
            执行结果
        """
        print(f"\n{'='*60}")
        print(f"执行定时任务: {task_type}")
        print(f"时间: {datetime.now().isoformat()}")
        print(f"{'='*60}\n")
        
        results = {}
        
        if task_type == "daily":
            # 每日采集：采集比赛列表和赔率
            matches_result = await self.collect_all_matches()
            odds_result = await self.collect_match_odds()
            results = {
                "matches": matches_result,
                "odds": odds_result
            }
            
        elif task_type == "pre_match":
            # 赛前密集采集：只采集赔率
            odds_result = await self.collect_match_odds()
            results = {"odds": odds_result}
            
        elif task_type == "match_day":
            # 比赛日采集：采集赔率和更新结果
            odds_result = await self.collect_match_odds()
            results_result = await self.update_match_results()
            results = {
                "odds": odds_result,
                "results": results_result
            }
            
        elif task_type == "update_results":
            # 更新比赛结果
            results_result = await self.update_match_results()
            results = {"results": results_result}
            
        else:
            results = {
                "success": False,
                "message": f"未知的任务类型: {task_type}"
            }
        
        print(f"\n{'='*60}")
        print(f"任务完成: {task_type}")
        print(f"{'='*60}\n")
        
        return results


# ==================== Workers入口 ====================

async def handle_scheduled(env: Any, event: Any) -> dict:
    """
    处理定时触发器
    
    Args:
        env: 环境变量
        event: 触发事件
        
    Returns:
        执行结果
    """
    worker = OddsCollectorWorker(env)
    
    # 根据cron表达式判断任务类型
    # 0 0,8,16 * * * 对应每日采集
    task_type = "daily"
    
    return await worker.run_scheduled_task(task_type)


async def handle_manual_trigger(env: Any, request: Any) -> dict:
    """
    处理手动触发
    
    Args:
        env: 环境变量
        request: 请求对象
        
    Returns:
        执行结果
    """
    worker = OddsCollectorWorker(env)
    
    # 从请求中获取任务类型
    body = await request.json()
    task_type = body.get("task_type", "daily")
    match_id = body.get("match_id")
    
    if match_id:
        return await worker.collect_match_odds(match_id)
    else:
        return await worker.run_scheduled_task(task_type)


# ==================== 测试代码 ====================

if __name__ == "__main__":
    print("数据采集Worker已加载")
    print("请在Cloudflare Workers环境中使用")
