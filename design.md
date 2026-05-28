# FIFA Predict 2026 - 架构设计文档

## 系统架构总览

```
┌─────────────────────────────────────────────────────────────┐
│                        前端 (React)                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │ 总览页   │  │ 单场详情 │  │ 统计仪表盘│                  │
│  └──────────┘  └──────────┘  └──────────┘                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Cloudflare Workers (API)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │ 赔率采集 │  │ AI分析   │  │ 数据查询 │                  │
│  └──────────┘  └──────────┘  └──────────┘                  │
└─────────────────────────────────────────────────────────────┘
                              │
            ┌─────────────────┼─────────────────┐
            ▼                 ▼                 ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   Cloudflare D1 │ │  Cloudflare KV  │ │   LongCat API   │
│   (SQLite)      │ │   (缓存)        │ │   (LLM调用)     │
└─────────────────┘ └─────────────────┘ └─────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    搜索API（联网搜索）                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │  Tavily  │  │ Serper   │  │ 备用方案 │                  │
│  │ (主要)   │  │ (备用)   │  │          │                  │
│  └──────────┘  └──────────┘  └──────────┘                  │
└─────────────────────────────────────────────────────────────┘
```

## 数据库设计 (D1)

### 1. matches 表（比赛信息）

```sql
CREATE TABLE matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT UNIQUE NOT NULL,           -- 比赛唯一标识
    home_team TEXT NOT NULL,                 -- 主队名称
    away_team TEXT NOT NULL,                 -- 客队名称
    home_team_en TEXT,                       -- 主队英文名
    away_team_en TEXT,                       -- 客队英文名
    match_time DATETIME NOT NULL,           -- 比赛时间
    group_name TEXT,                         -- 小组名称
    stage TEXT,                              -- 赛制阶段（小组赛/16强/8强/半决赛/决赛）
    venue TEXT,                              -- 比赛场地
    status TEXT DEFAULT 'pending',          -- 状态（pending/ongoing/finished）
    home_score INTEGER,                      -- 主队进球数
    away_score INTEGER,                      -- 客队进球数
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_matches_time ON matches(match_time);
CREATE INDEX idx_matches_status ON matches(status);
```

### 2. odds 表（赔率快照）

```sql
CREATE TABLE odds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,                  -- 关联比赛ID
    source TEXT NOT NULL,                    -- 数据来源（sporttery/500）
    
    -- 竞彩赔率
    home_win_odds DECIMAL(10,4),             -- 主胜赔率
    draw_odds DECIMAL(10,4),                 -- 平局赔率
    away_win_odds DECIMAL(10,4),             -- 客胜赔率
    
    -- 欧赔百家均值
    euro_home_win DECIMAL(10,4),
    euro_draw DECIMAL(10,4),
    euro_away_win DECIMAL(10,4),
    
    -- 凯利指数
    kelly_home_win DECIMAL(10,4),
    kelly_draw DECIMAL(10,4),
    kelly_away_win DECIMAL(10,4),
    
    -- 亚盘
    asian_handicap TEXT,                      -- 亚盘盘口
    home_water DECIMAL(10,4),                -- 主队水位
    away_water DECIMAL(10,4),                -- 客队水位
    
    snapshot_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE INDEX idx_odds_match ON odds(match_id);
CREATE INDEX idx_odds_time ON odds(snapshot_time);
```

### 3. predictions 表（AI预测结果）

```sql
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,                  -- 关联比赛ID
    
    -- 数学模型基础概率
    math_home_win_prob DECIMAL(5,4),         -- 基础主胜概率
    math_draw_prob DECIMAL(5,4),             -- 基础平局概率
    math_away_win_prob DECIMAL(5,4),         -- 基础客胜概率
    
    -- AI调整后概率
    ai_home_win_prob DECIMAL(5,4),           -- 调整后主胜概率
    ai_draw_prob DECIMAL(5,4),               -- 调整后平局概率
    ai_away_win_prob DECIMAL(5,4),           -- 调整后客胜概率
    
    -- 预测结果
    predicted_result TEXT,                    -- 预测结果（home_win/draw/away_win）
    confidence_level TEXT,                    -- 置信度（low/medium/high）
    overall_score INTEGER,                    -- 综合评分（0-100）
    
    -- 凯利指数分析
    kelly_index_home DECIMAL(10,4),
    kelly_index_draw DECIMAL(10,4),
    kelly_index_away DECIMAL(10,4),
    recommended_bet TEXT,                     -- 推荐投注方向
    
    -- AI分析报告
    ai_analysis TEXT,                         -- AI分析文字报告
    key_factors TEXT,                         -- 关键因子JSON
    motivation_analysis TEXT,                 -- 战意分析
    
    -- 元数据
    model_used TEXT,                          -- 使用的模型
    analysis_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE INDEX idx_predictions_match ON predictions(match_id);
CREATE INDEX idx_predictions_time ON predictions(analysis_time);
```

### 4. teams 表（球队信息）

```sql
CREATE TABLE teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_name TEXT UNIQUE NOT NULL,           -- 球队名称
    team_name_en TEXT,                        -- 英文名
    fifa_ranking INTEGER,                     -- FIFA排名
    elo_rating DECIMAL(10,2),                -- ELO评分
    group_name TEXT,                          -- 所在小组
    flag_emoji TEXT,                          -- 国旗emoji
    
    -- 统计数据
    recent_form TEXT,                         -- 近期战绩（W/D/L序列）
    avg_goals_scored DECIMAL(5,2),           -- 场均进球
    avg_goals_conceded DECIMAL(5,2),         -- 场均失球
    
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 5. head_to_head 表（历史交锋）

```sql
CREATE TABLE head_to_head (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    home_team TEXT NOT NULL,
    away_team TEXT NOT NULL,
    match_date DATE,
    tournament TEXT,                          -- 赛事名称
    home_score INTEGER,
    away_score INTEGER,
    venue TEXT,
    
    FOREIGN KEY (home_team) REFERENCES teams(team_name),
    FOREIGN KEY (away_team) REFERENCES teams(team_name)
);

CREATE INDEX idx_h2h_teams ON head_to_head(home_team, away_team);
```

## 核心模块设计

### 1. 数学计算模块 (math_models.py)

```python
# 主要功能：
# - ELO计算函数：更新和比较两队基础实力分
# - 泊松分布预测：输入攻防能力，输出胜平负概率和最可能比分
# - 凯利公式：计算最优投注比例
```

### 2. 赔率采集模块 (odds_collector.py)

```python
# 主要功能：
# - 500.com爬虫：爬取竞彩赔率、欧赔、凯利指数
# - 聚合数据API调用：获取赛事基础数据
# - football-data.org调用：兜底数据源
```

### 3. 搜索模块 (search_service.py)

```python
# 主要功能：
# - Tavily API调用：主要搜索（1000次/月免费，AI友好）
# - Serper.dev API调用：备用搜索（2500次/月免费，Google结果）
# - 搜索结果结构化处理
# - 搜索频率控制和配额管理
```

### 4. AI分析模块 (ai_analyzer.py)

```python
# 主要功能：
# - LongCat API调用：发送prompt获取AI分析
# - 影响因子分析：整合赔率、实力、历史、伤停、战意等
# - 概率微调：基于AI分析调整基础概率
```

### 5. 数据存储模块 (storage.py)

```python
# 主要功能：
# - D1数据库操作：CRUD
# - 缓存管理：KV操作
# - 数据查询优化
```

## 前端设计

### 页面结构

```
src/
├── components/
│   ├── MatchCard.tsx          # 比赛卡片组件
│   ├── OddsChart.tsx          # 赔率走势图
│   ├── ProbabilityBar.tsx     # 概率条形图
│   ├── RadarChart.tsx         # 影响因子雷达图
│   └── StatsDashboard.tsx     # 统计仪表盘
├── pages/
│   ├── HomePage.tsx           # 总览页（赛程表+预测摘要）
│   ├── MatchDetail.tsx        # 单场详情页
│   └── Statistics.tsx         # 统计仪表盘页
├── services/
│   └── api.ts                 # API调用
└── App.tsx                    # 主应用
```

### 比赛卡片设计

```
┌─────────────────────────────────────┐
│ 🇧🇷 巴西 vs 🇩🇪 德国    06-20 03:00  │
│─────────────────────────────────────│
│ 胜 42% ████████████░░░░░░░░░  2.15  │
│ 平 28% █████████░░░░░░░░░░░░  3.40  │
│ 负 30% ██████████░░░░░░░░░░░  3.10  │
│─────────────────────────────────────│
│ 综合评分: 72/100  置信度: 中高       │
│ 推荐方向: 巴西胜（让球）             │
│ 关键因子: 主场优势 + 近期5连胜       │
│ AI分析 >                            │
└─────────────────────────────────────┘
```

## 部署架构

```
Cloudflare Dashboard
├── Pages (前端)
│   └── fifa-predict.hawkren.online
├── Workers (后端API)
│   ├── odds-collector-worker
│   ├── ai-analyzer-worker
│   └── api-worker
├── D1 (数据库)
│   └── fifa-predict-db
├── KV (缓存)
│   └── fifa-predict-cache
└── Cron Triggers (定时任务)
    ├── odds-scheduler (每8小时)
    └── manual-trigger (手动)
```

## API设计

### 公开API

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/matches` | GET | 获取所有比赛列表 |
| `/api/matches/:id` | GET | 获取单场比赛详情 |
| `/api/matches/:id/odds` | GET | 获取比赛赔率历史 |
| `/api/matches/:id/predictions` | GET | 获取比赛预测结果 |
| `/api/statistics` | GET | 获取统计数据 |

### 内部API（Workers调用）

| 端点 | 方法 | 描述 |
|------|------|------|
| `/internal/collect-odds` | POST | 触发赔率采集 |
| `/internal/analyze-match` | POST | 触发AI分析 |
| `/internal/update-result` | POST | 更新比赛结果 |

## 安全设计

- Cloudflare Access Zero Trust保护
- 邮箱OTP登录：huangliang@hawkren.online
- API速率限制
- 敏感信息（API Key）存储在Workers环境变量中
