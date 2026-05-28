-- FIFA Predict 2026 数据库Schema

-- 比赛信息表
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT UNIQUE NOT NULL,
    home_team TEXT NOT NULL,
    away_team TEXT NOT NULL,
    home_team_en TEXT,
    away_team_en TEXT,
    match_time DATETIME NOT NULL,
    group_name TEXT,
    stage TEXT,
    venue TEXT,
    status TEXT DEFAULT 'pending',
    home_score INTEGER,
    away_score INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_matches_time ON matches(match_time);
CREATE INDEX IF NOT EXISTS idx_matches_status ON matches(status);

-- 赔率快照表
CREATE TABLE IF NOT EXISTS odds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,
    source TEXT NOT NULL,
    
    -- 竞彩赔率
    home_win_odds DECIMAL(10,4),
    draw_odds DECIMAL(10,4),
    away_win_odds DECIMAL(10,4),
    
    -- 欧赔百家均值
    euro_home_win DECIMAL(10,4),
    euro_draw DECIMAL(10,4),
    euro_away_win DECIMAL(10,4),
    
    -- 凯利指数
    kelly_home_win DECIMAL(10,4),
    kelly_draw DECIMAL(10,4),
    kelly_away_win DECIMAL(10,4),
    
    -- 亚盘
    asian_handicap TEXT,
    home_water DECIMAL(10,4),
    away_water DECIMAL(10,4),
    
    snapshot_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE INDEX IF NOT EXISTS idx_odds_match ON odds(match_id);
CREATE INDEX IF NOT EXISTS idx_odds_time ON odds(snapshot_time);

-- AI预测结果表
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,
    
    -- 数学模型基础概率
    math_home_win_prob DECIMAL(5,4),
    math_draw_prob DECIMAL(5,4),
    math_away_win_prob DECIMAL(5,4),
    
    -- AI调整后概率
    ai_home_win_prob DECIMAL(5,4),
    ai_draw_prob DECIMAL(5,4),
    ai_away_win_prob DECIMAL(5,4),
    
    -- 预测结果
    predicted_result TEXT,
    confidence_level TEXT,
    overall_score INTEGER,
    
    -- 凯利指数分析
    kelly_index_home DECIMAL(10,4),
    kelly_index_draw DECIMAL(10,4),
    kelly_index_away DECIMAL(10,4),
    recommended_bet TEXT,
    
    -- AI分析报告
    ai_analysis TEXT,
    key_factors TEXT,
    motivation_analysis TEXT,
    
    -- 元数据
    model_used TEXT,
    analysis_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE INDEX IF NOT EXISTS idx_predictions_match ON predictions(match_id);
CREATE INDEX IF NOT EXISTS idx_predictions_time ON predictions(analysis_time);

-- 球队信息表
CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_name TEXT UNIQUE NOT NULL,
    team_name_en TEXT,
    fifa_ranking INTEGER,
    elo_rating DECIMAL(10,2),
    group_name TEXT,
    flag_emoji TEXT,
    
    -- 统计数据
    recent_form TEXT,
    avg_goals_scored DECIMAL(5,2),
    avg_goals_conceded DECIMAL(5,2),
    
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 历史交锋表
CREATE TABLE IF NOT EXISTS head_to_head (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    home_team TEXT NOT NULL,
    away_team TEXT NOT NULL,
    match_date DATE,
    tournament TEXT,
    home_score INTEGER,
    away_score INTEGER,
    venue TEXT,
    
    FOREIGN KEY (home_team) REFERENCES teams(team_name),
    FOREIGN KEY (away_team) REFERENCES teams(team_name)
);

CREATE INDEX IF NOT EXISTS idx_h2h_teams ON head_to_head(home_team, away_team);
