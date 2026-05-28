"""
FIFA Predict 2026 - 数据存储模块
支持Cloudflare D1数据库和KV缓存
"""

import json
from dataclasses import asdict
from typing import List, Optional, Dict, Any
from datetime import datetime


class Storage:
    """
    数据存储器
    支持D1数据库和KV缓存操作
    """
    
    def __init__(self, db: Any, kv: Any = None):
        """
        初始化存储器
        
        Args:
            db: D1数据库实例
            kv: KV命名空间实例（可选）
        """
        self.db = db
        self.kv = kv
    
    # ==================== 比赛数据操作 ====================
    
    async def insert_match(self, match_data: Dict[str, Any]) -> bool:
        """
        插入比赛数据
        
        Args:
            match_data: 比赛数据字典
            
        Returns:
            是否成功
        """
        try:
            await self.db.prepare("""
                INSERT OR REPLACE INTO matches (
                    match_id, home_team, away_team, home_team_en, away_team_en,
                    match_time, group_name, stage, venue, status,
                    home_score, away_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """).bind(
                match_data.get("match_id"),
                match_data.get("home_team"),
                match_data.get("away_team"),
                match_data.get("home_team_en"),
                match_data.get("away_team_en"),
                match_data.get("match_time"),
                match_data.get("group_name"),
                match_data.get("stage"),
                match_data.get("venue"),
                match_data.get("status", "pending"),
                match_data.get("home_score"),
                match_data.get("away_score")
            ).run()
            
            return True
            
        except Exception as e:
            print(f"插入比赛数据失败: {e}")
            return False
    
    async def insert_matches(self, matches: List[Dict[str, Any]]) -> int:
        """
        批量插入比赛数据
        
        Args:
            matches: 比赛数据列表
            
        Returns:
            成功插入的数量
        """
        count = 0
        for match in matches:
            if await self.insert_match(match):
                count += 1
        return count
    
    async def get_match(self, match_id: str) -> Optional[Dict[str, Any]]:
        """
        获取单场比赛数据
        
        Args:
            match_id: 比赛ID
            
        Returns:
            比赛数据字典
        """
        try:
            result = await self.db.prepare(
                "SELECT * FROM matches WHERE match_id = ?"
            ).bind(match_id).first()
            
            return result
            
        except Exception as e:
            print(f"获取比赛数据失败: {e}")
            return None
    
    async def get_all_matches(
        self, 
        status: str = None,
        limit: int = None
    ) -> List[Dict[str, Any]]:
        """
        获取所有比赛数据
        
        Args:
            status: 比赛状态筛选
            limit: 返回数量限制
            
        Returns:
            比赛数据列表
        """
        try:
            query = "SELECT * FROM matches"
            params = []
            
            if status:
                query += " WHERE status = ?"
                params.append(status)
            
            query += " ORDER BY match_time ASC"
            
            if limit:
                query += f" LIMIT {limit}"
            
            if params:
                result = await self.db.prepare(query).bind(*params).all()
            else:
                result = await self.db.prepare(query).all()
            
            return result.get("results", [])
            
        except Exception as e:
            print(f"获取比赛列表失败: {e}")
            return []
    
    async def update_match_result(
        self, 
        match_id: str, 
        home_score: int, 
        away_score: int,
        status: str = "finished"
    ) -> bool:
        """
        更新比赛结果
        
        Args:
            match_id: 比赛ID
            home_score: 主队进球
            away_score: 客队进球
            status: 比赛状态
            
        Returns:
            是否成功
        """
        try:
            await self.db.prepare("""
                UPDATE matches 
                SET home_score = ?, away_score = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE match_id = ?
            """).bind(home_score, away_score, status, match_id).run()
            
            return True
            
        except Exception as e:
            print(f"更新比赛结果失败: {e}")
            return False
    
    # ==================== 赔率数据操作 ====================
    
    async def insert_odds(self, odds_data: Dict[str, Any]) -> bool:
        """
        插入赔率数据
        
        Args:
            odds_data: 赔率数据字典
            
        Returns:
            是否成功
        """
        try:
            await self.db.prepare("""
                INSERT INTO odds (
                    match_id, source,
                    home_win_odds, draw_odds, away_win_odds,
                    euro_home_win, euro_draw, euro_away_win,
                    kelly_home_win, kelly_draw, kelly_away_win,
                    asian_handicap, home_water, away_water
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """).bind(
                odds_data.get("match_id"),
                odds_data.get("source"),
                odds_data.get("home_win_odds"),
                odds_data.get("draw_odds"),
                odds_data.get("away_win_odds"),
                odds_data.get("euro_home_win"),
                odds_data.get("euro_draw"),
                odds_data.get("euro_away_win"),
                odds_data.get("kelly_home_win"),
                odds_data.get("kelly_draw"),
                odds_data.get("kelly_away_win"),
                odds_data.get("asian_handicap"),
                odds_data.get("home_water"),
                odds_data.get("away_water")
            ).run()
            
            return True
            
        except Exception as e:
            print(f"插入赔率数据失败: {e}")
            return False
    
    async def get_odds_history(
        self, 
        match_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取赔率历史
        
        Args:
            match_id: 比赛ID
            limit: 返回数量限制
            
        Returns:
            赔率数据列表
        """
        try:
            result = await self.db.prepare(
                "SELECT * FROM odds WHERE match_id = ? ORDER BY snapshot_time DESC LIMIT ?"
            ).bind(match_id, limit).all()
            
            return result.get("results", [])
            
        except Exception as e:
            print(f"获取赔率历史失败: {e}")
            return []
    
    async def get_latest_odds(self, match_id: str) -> Optional[Dict[str, Any]]:
        """
        获取最新赔率
        
        Args:
            match_id: 比赛ID
            
        Returns:
            最新赔率数据
        """
        try:
            result = await self.db.prepare(
                "SELECT * FROM odds WHERE match_id = ? ORDER BY snapshot_time DESC LIMIT 1"
            ).bind(match_id).first()
            
            return result
            
        except Exception as e:
            print(f"获取最新赔率失败: {e}")
            return None
    
    # ==================== 预测数据操作 ====================
    
    async def insert_prediction(self, prediction_data: Dict[str, Any]) -> bool:
        """
        插入预测数据
        
        Args:
            prediction_data: 预测数据字典
            
        Returns:
            是否成功
        """
        try:
            await self.db.prepare("""
                INSERT INTO predictions (
                    match_id,
                    math_home_win_prob, math_draw_prob, math_away_win_prob,
                    ai_home_win_prob, ai_draw_prob, ai_away_win_prob,
                    predicted_result, confidence_level, overall_score,
                    kelly_index_home, kelly_index_draw, kelly_index_away,
                    recommended_bet,
                    ai_analysis, key_factors, motivation_analysis,
                    model_used
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """).bind(
                prediction_data.get("match_id"),
                prediction_data.get("math_home_win_prob"),
                prediction_data.get("math_draw_prob"),
                prediction_data.get("math_away_win_prob"),
                prediction_data.get("ai_home_win_prob"),
                prediction_data.get("ai_draw_prob"),
                prediction_data.get("ai_away_win_prob"),
                prediction_data.get("predicted_result"),
                prediction_data.get("confidence_level"),
                prediction_data.get("overall_score"),
                prediction_data.get("kelly_index_home"),
                prediction_data.get("kelly_index_draw"),
                prediction_data.get("kelly_index_away"),
                prediction_data.get("recommended_bet"),
                prediction_data.get("ai_analysis"),
                prediction_data.get("key_factors"),
                prediction_data.get("motivation_analysis"),
                prediction_data.get("model_used")
            ).run()
            
            return True
            
        except Exception as e:
            print(f"插入预测数据失败: {e}")
            return False
    
    async def get_latest_prediction(self, match_id: str) -> Optional[Dict[str, Any]]:
        """
        获取最新预测
        
        Args:
            match_id: 比赛ID
            
        Returns:
            最新预测数据
        """
        try:
            result = await self.db.prepare(
                "SELECT * FROM predictions WHERE match_id = ? ORDER BY analysis_time DESC LIMIT 1"
            ).bind(match_id).first()
            
            return result
            
        except Exception as e:
            print(f"获取最新预测失败: {e}")
            return None
    
    async def get_prediction_history(
        self, 
        match_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取预测历史
        
        Args:
            match_id: 比赛ID
            limit: 返回数量限制
            
        Returns:
            预测数据列表
        """
        try:
            result = await self.db.prepare(
                "SELECT * FROM predictions WHERE match_id = ? ORDER BY analysis_time DESC LIMIT ?"
            ).bind(match_id, limit).all()
            
            return result.get("results", [])
            
        except Exception as e:
            print(f"获取预测历史失败: {e}")
            return []
    
    # ==================== 球队数据操作 ====================
    
    async def insert_team(self, team_data: Dict[str, Any]) -> bool:
        """
        插入球队数据
        
        Args:
            team_data: 球队数据字典
            
        Returns:
            是否成功
        """
        try:
            await self.db.prepare("""
                INSERT OR REPLACE INTO teams (
                    team_name, team_name_en, fifa_ranking, elo_rating,
                    group_name, flag_emoji, recent_form,
                    avg_goals_scored, avg_goals_conceded
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """).bind(
                team_data.get("team_name"),
                team_data.get("team_name_en"),
                team_data.get("fifa_ranking"),
                team_data.get("elo_rating"),
                team_data.get("group_name"),
                team_data.get("flag_emoji"),
                team_data.get("recent_form"),
                team_data.get("avg_goals_scored"),
                team_data.get("avg_goals_conceded")
            ).run()
            
            return True
            
        except Exception as e:
            print(f"插入球队数据失败: {e}")
            return False
    
    async def get_team(self, team_name: str) -> Optional[Dict[str, Any]]:
        """
        获取球队数据
        
        Args:
            team_name: 球队名称
            
        Returns:
            球队数据字典
        """
        try:
            result = await self.db.prepare(
                "SELECT * FROM teams WHERE team_name = ?"
            ).bind(team_name).first()
            
            return result
            
        except Exception as e:
            print(f"获取球队数据失败: {e}")
            return None
    
    async def get_teams_by_group(self, group_name: str) -> List[Dict[str, Any]]:
        """
        获取小组内所有球队
        
        Args:
            group_name: 小组名称
            
        Returns:
            球队列表
        """
        try:
            result = await self.db.prepare(
                "SELECT * FROM teams WHERE group_name = ? ORDER BY fifa_ranking ASC"
            ).bind(group_name).all()
            
            return result.get("results", [])
            
        except Exception as e:
            print(f"获取小组球队失败: {e}")
            return []
    
    # ==================== 历史交锋数据操作 ====================
    
    async def insert_head_to_head(self, h2h_data: Dict[str, Any]) -> bool:
        """
        插入历史交锋数据
        
        Args:
            h2h_data: 历史交锋数据字典
            
        Returns:
            是否成功
        """
        try:
            await self.db.prepare("""
                INSERT INTO head_to_head (
                    home_team, away_team, match_date,
                    tournament, home_score, away_score, venue
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """).bind(
                h2h_data.get("home_team"),
                h2h_data.get("away_team"),
                h2h_data.get("match_date"),
                h2h_data.get("tournament"),
                h2h_data.get("home_score"),
                h2h_data.get("away_score"),
                h2h_data.get("venue")
            ).run()
            
            return True
            
        except Exception as e:
            print(f"插入历史交锋数据失败: {e}")
            return False
    
    async def get_head_to_head(
        self, 
        home_team: str, 
        away_team: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取历史交锋记录
        
        Args:
            home_team: 主队
            away_team: 客队
            limit: 返回数量限制
            
        Returns:
            历史交锋列表
        """
        try:
            result = await self.db.prepare("""
                SELECT * FROM head_to_head 
                WHERE (home_team = ? AND away_team = ?) 
                   OR (home_team = ? AND away_team = ?)
                ORDER BY match_date DESC LIMIT ?
            """).bind(home_team, away_team, away_team, home_team, limit).all()
            
            return result.get("results", [])
            
        except Exception as e:
            print(f"获取历史交锋记录失败: {e}")
            return []
    
    # ==================== 统计数据操作 ====================
    
    async def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计数据
        
        Returns:
            统计数据字典
        """
        try:
            # 总比赛数
            total_matches = await self.db.prepare(
                "SELECT COUNT(*) as count FROM matches"
            ).first()
            
            # 已完成比赛数
            finished_matches = await self.db.prepare(
                "SELECT COUNT(*) as count FROM matches WHERE status = 'finished'"
            ).first()
            
            # 总预测数
            total_predictions = await self.db.prepare(
                "SELECT COUNT(*) as count FROM predictions"
            ).first()
            
            # 总赔率快照数
            total_odds = await self.db.prepare(
                "SELECT COUNT(*) as count FROM odds"
            ).first()
            
            return {
                "total_matches": total_matches.get("count", 0) if total_matches else 0,
                "finished_matches": finished_matches.get("count", 0) if finished_matches else 0,
                "total_predictions": total_predictions.get("count", 0) if total_predictions else 0,
                "total_odds_snapshots": total_odds.get("count", 0) if total_odds else 0
            }
            
        except Exception as e:
            print(f"获取统计数据失败: {e}")
            return {}
    
    # ==================== KV缓存操作 ====================
    
    async def cache_get(self, key: str) -> Optional[str]:
        """
        从缓存获取数据
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值
        """
        if not self.kv:
            return None
        
        try:
            value = await self.kv.get(key)
            return value
            
        except Exception as e:
            print(f"缓存读取失败: {e}")
            return None
    
    async def cache_set(
        self, 
        key: str, 
        value: str, 
        expiration: int = 3600
    ) -> bool:
        """
        设置缓存
        
        Args:
            key: 缓存键
            value: 缓存值
            expiration: 过期时间（秒）
            
        Returns:
            是否成功
        """
        if not self.kv:
            return False
        
        try:
            await self.kv.put(key, value, {expirationTtl: expiration})
            return True
            
        except Exception as e:
            print(f"缓存写入失败: {e}")
            return False
    
    async def cache_delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            是否成功
        """
        if not self.kv:
            return False
        
        try:
            await self.kv.delete(key)
            return True
            
        except Exception as e:
            print(f"缓存删除失败: {e}")
            return False


# ==================== 使用示例 ====================

async def main():
    """示例：数据存储操作"""
    
    # 注意：以下代码需要在Cloudflare Workers环境中运行
    # 这里只是展示API用法
    
    print("数据存储模块已加载")
    print("请在Cloudflare Workers环境中使用")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
