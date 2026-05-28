import { Hono } from 'hono'
import { cors } from 'hono/cors'

type Bindings = {
  DB: D1Database
  CACHE: KVNamespace
  ENVIRONMENT: string
  TAVILY_API_KEY: string
  SERPER_API_KEY: string
  LONGCAT_API_KEY: string
  LONGCAT_API_URL: string
}

const app = new Hono<{ Bindings: Bindings }>()

// 中间件
app.use('*', cors())

// ==================== 健康检查 ====================

app.get('/', (c) => {
  return c.json({ 
    status: 'ok', 
    service: 'fifa-predict-api',
    version: '1.0.0',
    environment: c.env.ENVIRONMENT,
    timestamp: new Date().toISOString()
  })
})

// ==================== 比赛API ====================

// 获取所有比赛
app.get('/api/matches', async (c) => {
  try {
    const status = c.req.query('status')
    const group = c.req.query('group')
    const limit = parseInt(c.req.query('limit') || '100')
    
    let query = 'SELECT * FROM matches'
    const params: any[] = []
    const conditions: string[] = []
    
    if (status) {
      conditions.push('status = ?')
      params.push(status)
    }
    
    if (group) {
      conditions.push('group_name = ?')
      params.push(group)
    }
    
    if (conditions.length > 0) {
      query += ' WHERE ' + conditions.join(' AND ')
    }
    
    query += ' ORDER BY match_time ASC LIMIT ?'
    params.push(limit)
    
    const { results } = await c.env.DB.prepare(query).bind(...params).all()
    
    return c.json({ 
      success: true, 
      data: results,
      count: results.length
    })
  } catch (error) {
    console.error('获取比赛列表失败:', error)
    return c.json({ success: false, error: '获取比赛列表失败' }, 500)
  }
})

// 获取单场比赛详情
app.get('/api/matches/:id', async (c) => {
  try {
    const id = c.req.param('id')
    const match = await c.env.DB.prepare(
      'SELECT * FROM matches WHERE match_id = ?'
    ).bind(id).first()
    
    if (!match) {
      return c.json({ success: false, error: '比赛不存在' }, 404)
    }
    
    // 获取最新赔率
    const odds = await c.env.DB.prepare(
      'SELECT * FROM odds WHERE match_id = ? ORDER BY snapshot_time DESC LIMIT 1'
    ).bind(id).first()
    
    // 获取最新预测
    const prediction = await c.env.DB.prepare(
      'SELECT * FROM predictions WHERE match_id = ? ORDER BY analysis_time DESC LIMIT 1'
    ).bind(id).first()
    
    return c.json({ 
      success: true, 
      data: {
        ...match,
        odds: odds || null,
        prediction: prediction || null
      }
    })
  } catch (error) {
    console.error('获取比赛详情失败:', error)
    return c.json({ success: false, error: '获取比赛详情失败' }, 500)
  }
})

// 创建/更新比赛
app.post('/api/matches', async (c) => {
  try {
    const body = await c.req.json()
    const {
      match_id, home_team, away_team, home_team_en, away_team_en,
      match_time, group_name, stage, venue, status, home_score, away_score
    } = body
    
    if (!match_id || !home_team || !away_team || !match_time) {
      return c.json({ success: false, error: '缺少必要参数' }, 400)
    }
    
    await c.env.DB.prepare(`
      INSERT OR REPLACE INTO matches (
        match_id, home_team, away_team, home_team_en, away_team_en,
        match_time, group_name, stage, venue, status, home_score, away_score
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).bind(
      match_id, home_team, away_team, home_team_en || null, away_team_en || null,
      match_time, group_name || null, stage || null, venue || null,
      status || 'pending', home_score || null, away_score || null
    ).run()
    
    return c.json({ success: true, message: '比赛数据已保存' })
  } catch (error) {
    console.error('保存比赛数据失败:', error)
    return c.json({ success: false, error: '保存比赛数据失败' }, 500)
  }
})

// 更新比赛结果
app.put('/api/matches/:id/result', async (c) => {
  try {
    const id = c.req.param('id')
    const body = await c.req.json()
    const { home_score, away_score } = body
    
    if (home_score === undefined || away_score === undefined) {
      return c.json({ success: false, error: '缺少比分参数' }, 400)
    }
    
    await c.env.DB.prepare(`
      UPDATE matches 
      SET home_score = ?, away_score = ?, status = 'finished', updated_at = CURRENT_TIMESTAMP
      WHERE match_id = ?
    `).bind(home_score, away_score, id).run()
    
    return c.json({ success: true, message: '比赛结果已更新' })
  } catch (error) {
    console.error('更新比赛结果失败:', error)
    return c.json({ success: false, error: '更新比赛结果失败' }, 500)
  }
})

// ==================== 赔率API ====================

// 获取比赛赔率历史
app.get('/api/matches/:id/odds', async (c) => {
  try {
    const id = c.req.param('id')
    const limit = parseInt(c.req.query('limit') || '50')
    
    const { results } = await c.env.DB.prepare(
      'SELECT * FROM odds WHERE match_id = ? ORDER BY snapshot_time DESC LIMIT ?'
    ).bind(id, limit).all()
    
    return c.json({ 
      success: true, 
      data: results,
      count: results.length
    })
  } catch (error) {
    console.error('获取赔率历史失败:', error)
    return c.json({ success: false, error: '获取赔率历史失败' }, 500)
  }
})

// 获取最新赔率
app.get('/api/matches/:id/odds/latest', async (c) => {
  try {
    const id = c.req.param('id')
    const odds = await c.env.DB.prepare(
      'SELECT * FROM odds WHERE match_id = ? ORDER BY snapshot_time DESC LIMIT 1'
    ).bind(id).first()
    
    if (!odds) {
      return c.json({ success: false, error: '未找到赔率数据' }, 404)
    }
    
    return c.json({ success: true, data: odds })
  } catch (error) {
    console.error('获取最新赔率失败:', error)
    return c.json({ success: false, error: '获取最新赔率失败' }, 500)
  }
})

// 保存赔率数据
app.post('/api/odds', async (c) => {
  try {
    const body = await c.req.json()
    const {
      match_id, source,
      home_win_odds, draw_odds, away_win_odds,
      euro_home_win, euro_draw, euro_away_win,
      kelly_home_win, kelly_draw, kelly_away_win,
      asian_handicap, home_water, away_water
    } = body
    
    if (!match_id || !source) {
      return c.json({ success: false, error: '缺少必要参数' }, 400)
    }
    
    await c.env.DB.prepare(`
      INSERT INTO odds (
        match_id, source,
        home_win_odds, draw_odds, away_win_odds,
        euro_home_win, euro_draw, euro_away_win,
        kelly_home_win, kelly_draw, kelly_away_win,
        asian_handicap, home_water, away_water
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).bind(
      match_id, source,
      home_win_odds || null, draw_odds || null, away_win_odds || null,
      euro_home_win || null, euro_draw || null, euro_away_win || null,
      kelly_home_win || null, kelly_draw || null, kelly_away_win || null,
      asian_handicap || null, home_water || null, away_water || null
    ).run()
    
    return c.json({ success: true, message: '赔率数据已保存' })
  } catch (error) {
    console.error('保存赔率数据失败:', error)
    return c.json({ success: false, error: '保存赔率数据失败' }, 500)
  }
})

// ==================== 预测API ====================

// 获取比赛预测
app.get('/api/matches/:id/predictions', async (c) => {
  try {
    const id = c.req.param('id')
    const limit = parseInt(c.req.query('limit') || '10')
    
    const { results } = await c.env.DB.prepare(
      'SELECT * FROM predictions WHERE match_id = ? ORDER BY analysis_time DESC LIMIT ?'
    ).bind(id, limit).all()
    
    return c.json({ 
      success: true, 
      data: results,
      count: results.length
    })
  } catch (error) {
    console.error('获取预测历史失败:', error)
    return c.json({ success: false, error: '获取预测历史失败' }, 500)
  }
})

// 获取最新预测
app.get('/api/matches/:id/predictions/latest', async (c) => {
  try {
    const id = c.req.param('id')
    const prediction = await c.env.DB.prepare(
      'SELECT * FROM predictions WHERE match_id = ? ORDER BY analysis_time DESC LIMIT 1'
    ).bind(id).first()
    
    if (!prediction) {
      return c.json({ success: false, error: '未找到预测数据' }, 404)
    }
    
    return c.json({ success: true, data: prediction })
  } catch (error) {
    console.error('获取最新预测失败:', error)
    return c.json({ success: false, error: '获取最新预测失败' }, 500)
  }
})

// 保存预测结果
app.post('/api/predictions', async (c) => {
  try {
    const body = await c.req.json()
    const {
      match_id,
      math_home_win_prob, math_draw_prob, math_away_win_prob,
      ai_home_win_prob, ai_draw_prob, ai_away_win_prob,
      predicted_result, confidence_level, overall_score,
      kelly_index_home, kelly_index_draw, kelly_index_away,
      recommended_bet, ai_analysis, key_factors, motivation_analysis,
      model_used
    } = body
    
    if (!match_id) {
      return c.json({ success: false, error: '缺少match_id参数' }, 400)
    }
    
    await c.env.DB.prepare(`
      INSERT INTO predictions (
        match_id,
        math_home_win_prob, math_draw_prob, math_away_win_prob,
        ai_home_win_prob, ai_draw_prob, ai_away_win_prob,
        predicted_result, confidence_level, overall_score,
        kelly_index_home, kelly_index_draw, kelly_index_away,
        recommended_bet, ai_analysis, key_factors, motivation_analysis,
        model_used
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).bind(
      match_id,
      math_home_win_prob || null, math_draw_prob || null, math_away_win_prob || null,
      ai_home_win_prob || null, ai_draw_prob || null, ai_away_win_prob || null,
      predicted_result || null, confidence_level || null, overall_score || null,
      kelly_index_home || null, kelly_index_draw || null, kelly_index_away || null,
      recommended_bet || null, ai_analysis || null, key_factors || null,
      motivation_analysis || null, model_used || null
    ).run()
    
    return c.json({ success: true, message: '预测数据已保存' })
  } catch (error) {
    console.error('保存预测数据失败:', error)
    return c.json({ success: false, error: '保存预测数据失败' }, 500)
  }
})

// ==================== 球队API ====================

// 获取所有球队
app.get('/api/teams', async (c) => {
  try {
    const group = c.req.query('group')
    
    let query = 'SELECT * FROM teams'
    const params: any[] = []
    
    if (group) {
      query += ' WHERE group_name = ?'
      params.push(group)
    }
    
    query += ' ORDER BY fifa_ranking ASC'
    
    const { results } = await c.env.DB.prepare(query).bind(...params).all()
    
    return c.json({ 
      success: true, 
      data: results,
      count: results.length
    })
  } catch (error) {
    console.error('获取球队列表失败:', error)
    return c.json({ success: false, error: '获取球队列表失败' }, 500)
  }
})

// 获取单个球队
app.get('/api/teams/:name', async (c) => {
  try {
    const name = c.req.param('name')
    const team = await c.env.DB.prepare(
      'SELECT * FROM teams WHERE team_name = ?'
    ).bind(name).first()
    
    if (!team) {
      return c.json({ success: false, error: '球队不存在' }, 404)
    }
    
    return c.json({ success: true, data: team })
  } catch (error) {
    console.error('获取球队信息失败:', error)
    return c.json({ success: false, error: '获取球队信息失败' }, 500)
  }
})

// 保存球队信息
app.post('/api/teams', async (c) => {
  try {
    const body = await c.req.json()
    const {
      team_name, team_name_en, fifa_ranking, elo_rating,
      group_name, flag_emoji, recent_form,
      avg_goals_scored, avg_goals_conceded
    } = body
    
    if (!team_name) {
      return c.json({ success: false, error: '缺少team_name参数' }, 400)
    }
    
    await c.env.DB.prepare(`
      INSERT OR REPLACE INTO teams (
        team_name, team_name_en, fifa_ranking, elo_rating,
        group_name, flag_emoji, recent_form,
        avg_goals_scored, avg_goals_conceded
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).bind(
      team_name, team_name_en || null, fifa_ranking || null, elo_rating || null,
      group_name || null, flag_emoji || null, recent_form || null,
      avg_goals_scored || null, avg_goals_conceded || null
    ).run()
    
    return c.json({ success: true, message: '球队信息已保存' })
  } catch (error) {
    console.error('保存球队信息失败:', error)
    return c.json({ success: false, error: '保存球队信息失败' }, 500)
  }
})

// ==================== 统计API ====================

// 获取统计数据
app.get('/api/statistics', async (c) => {
  try {
    const totalMatches = await c.env.DB.prepare(
      'SELECT COUNT(*) as count FROM matches'
    ).first()
    
    const finishedMatches = await c.env.DB.prepare(
      "SELECT COUNT(*) as count FROM matches WHERE status = 'finished'"
    ).first()
    
    const totalPredictions = await c.env.DB.prepare(
      'SELECT COUNT(*) as count FROM predictions'
    ).first()
    
    const totalOdds = await c.env.DB.prepare(
      'SELECT COUNT(*) as count FROM odds'
    ).first()
    
    const totalTeams = await c.env.DB.prepare(
      'SELECT COUNT(*) as count FROM teams'
    ).first()
    
    return c.json({
      success: true,
      data: {
        totalMatches: totalMatches?.count || 0,
        finishedMatches: finishedMatches?.count || 0,
        totalPredictions: totalPredictions?.count || 0,
        totalOddsSnapshots: totalOdds?.count || 0,
        totalTeams: totalTeams?.count || 0
      }
    })
  } catch (error) {
    console.error('获取统计数据失败:', error)
    return c.json({ success: false, error: '获取统计数据失败' }, 500)
  }
})

// ==================== 历史交锋API ====================

// 获取历史交锋记录
app.get('/api/head-to-head', async (c) => {
  try {
    const homeTeam = c.req.query('home')
    const awayTeam = c.req.query('away')
    const limit = parseInt(c.req.query('limit') || '10')
    
    if (!homeTeam || !awayTeam) {
      return c.json({ success: false, error: '缺少主客队参数' }, 400)
    }
    
    const { results } = await c.env.DB.prepare(`
      SELECT * FROM head_to_head 
      WHERE (home_team = ? AND away_team = ?) 
         OR (home_team = ? AND away_team = ?)
      ORDER BY match_date DESC LIMIT ?
    `).bind(homeTeam, awayTeam, awayTeam, homeTeam, limit).all()
    
    return c.json({ 
      success: true, 
      data: results,
      count: results.length
    })
  } catch (error) {
    console.error('获取历史交锋记录失败:', error)
    return c.json({ success: false, error: '获取历史交锋记录失败' }, 500)
  }
})

// 保存历史交锋记录
app.post('/api/head-to-head', async (c) => {
  try {
    const body = await c.req.json()
    const {
      home_team, away_team, match_date,
      tournament, home_score, away_score, venue
    } = body
    
    if (!home_team || !away_team || !match_date) {
      return c.json({ success: false, error: '缺少必要参数' }, 400)
    }
    
    await c.env.DB.prepare(`
      INSERT INTO head_to_head (
        home_team, away_team, match_date,
        tournament, home_score, away_score, venue
      ) VALUES (?, ?, ?, ?, ?, ?, ?)
    `).bind(
      home_team, away_team, match_date,
      tournament || null, home_score || null, away_score || null, venue || null
    ).run()
    
    return c.json({ success: true, message: '历史交锋记录已保存' })
  } catch (error) {
    console.error('保存历史交锋记录失败:', error)
    return c.json({ success: false, error: '保存历史交锋记录失败' }, 500)
  }
})

// ==================== AI分析API ====================

// 分析单场比赛
app.post('/api/analyze/:id', async (c) => {
  try {
    const matchId = c.req.param('id')
    
    // 获取比赛信息
    const match = await c.env.DB.prepare(
      'SELECT * FROM matches WHERE match_id = ?'
    ).bind(matchId).first()
    
    if (!match) {
      return c.json({ success: false, error: '比赛不存在' }, 404)
    }
    
    // 获取最新赔率
    const odds = await c.env.DB.prepare(
      'SELECT * FROM odds WHERE match_id = ? ORDER BY snapshot_time DESC LIMIT 1'
    ).bind(matchId).first()
    
    // 构建 prompt
    const prompt = `你是一个专业的足球分析师。请分析以下2026世界杯比赛：

比赛: ${match.home_team} vs ${match.away_team}
小组: ${match.group_name}
时间: ${match.match_time}
${odds ? `竞彩赔率: 主胜 ${odds.home_win_odds} / 平局 ${odds.draw_odds} / 客胜 ${odds.away_win_odds}` : '赔率数据暂无'}

请从以下维度分析并给出预测：
1. 球队实力对比（FIFA排名、近期状态）
2. 历史交锋记录
3. 战意分析（小组出线形势）
4. 关键因素（伤停、天气、场地等）

请用JSON格式返回分析结果：
{
  "home_win_prob": 0.45,
  "draw_prob": 0.25,
  "away_win_prob": 0.30,
  "predicted_result": "home_win",
  "confidence_level": "medium",
  "overall_score": 72,
  "recommended_bet": "home",
  "analysis": "详细分析文字...",
  "key_factors": ["因素1", "因素2"]
}`

    // 调用 LongCat API
    const response = await fetch(c.env.LONGCAT_API_URL + '/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${c.env.LONGCAT_API_KEY}`
      },
      body: JSON.stringify({
        model: 'LongCat-2.0-Preview',
        messages: [
          { role: 'system', content: '你是一个专业的足球分析师，擅长分析比赛并给出预测。请用JSON格式返回分析结果。' },
          { role: 'user', content: prompt }
        ],
        temperature: 0.7,
        max_tokens: 1000
      })
    })
    
    if (!response.ok) {
      throw new Error(`LongCat API error: ${response.status}`)
    }
    
    const aiResult = await response.json()
    const aiContent = aiResult.choices[0]?.message?.content
    
    // 解析 AI 返回的 JSON
    let prediction
    try {
      // 提取 JSON 部分（AI 可能会返回额外文字）
      const jsonMatch = aiContent.match(/\{[\s\S]*\}/)
      if (jsonMatch) {
        prediction = JSON.parse(jsonMatch[0])
      } else {
        throw new Error('无法解析 AI 返回的 JSON')
      }
    } catch (parseError) {
      console.error('解析 AI 结果失败:', parseError)
      // 使用默认值
      prediction = {
        home_win_prob: 0.40,
        draw_prob: 0.30,
        away_win_prob: 0.30,
        predicted_result: 'draw',
        confidence_level: 'low',
        overall_score: 50,
        recommended_bet: 'draw',
        analysis: aiContent || 'AI 分析失败',
        key_factors: ['数据不足']
      }
    }
    
    // 保存预测结果
    await c.env.DB.prepare(`
      INSERT INTO predictions (
        match_id,
        math_home_win_prob, math_draw_prob, math_away_win_prob,
        ai_home_win_prob, ai_draw_prob, ai_away_win_prob,
        predicted_result, confidence_level, overall_score,
        recommended_bet, ai_analysis, key_factors, model_used
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).bind(
      matchId,
      prediction.home_win_prob, prediction.draw_prob, prediction.away_win_prob,
      prediction.home_win_prob, prediction.draw_prob, prediction.away_win_prob,
      prediction.predicted_result, prediction.confidence_level, prediction.overall_score,
      prediction.recommended_bet, prediction.analysis,
      JSON.stringify(prediction.key_factors || []),
      'LongCat-2.0-Preview'
    ).run()
    
    return c.json({
      success: true,
      data: {
        match_id: matchId,
        prediction: prediction,
        ai_model: 'LongCat-2.0-Preview'
      }
    })
  } catch (error) {
    console.error('AI 分析失败:', error)
    return c.json({ success: false, error: 'AI 分析失败: ' + error.message }, 500)
  }
})

// 批量分析所有待分析比赛
app.post('/api/analyze-all', async (c) => {
  try {
    // 获取所有没有预测的比赛
    const matches = await c.env.DB.prepare(`
      SELECT m.match_id, m.home_team, m.away_team 
      FROM matches m 
      LEFT JOIN predictions p ON m.match_id = p.match_id 
      WHERE p.id IS NULL AND m.status = 'pending'
      LIMIT 5
    `).all()
    
    const results = []
    
    for (const match of matches.results) {
      // 这里简化处理，实际应该调用上面的分析逻辑
      results.push({
        match_id: match.match_id,
        status: 'pending',
        message: '需要调用 /api/analyze/{id} 进行分析'
      })
    }
    
    return c.json({
      success: true,
      data: {
        total: matches.results.length,
        matches: results
      }
    })
  } catch (error) {
    console.error('批量分析失败:', error)
    return c.json({ success: false, error: '批量分析失败' }, 500)
  }
})

// ==================== 404和错误处理 ====================

app.notFound((c) => {
  return c.json({ success: false, error: 'API端点不存在' }, 404)
})

app.onError((err, c) => {
  console.error('服务器错误:', err)
  return c.json({ success: false, error: '服务器内部错误' }, 500)
})

// ==================== 定时任务处理 ====================

async function handleScheduled(env: Bindings) {
  console.log('定时任务开始执行...')
  
  try {
    // 1. 获取所有待分析的比赛
    const matches = await env.DB.prepare(`
      SELECT m.match_id, m.home_team, m.away_team 
      FROM matches m 
      LEFT JOIN predictions p ON m.match_id = p.match_id 
      WHERE p.id IS NULL AND m.status = 'pending'
      LIMIT 5
    `).all()
    
    console.log(`找到 ${matches.results.length} 场待分析比赛`)
    
    // 2. 为每场比赛生成赔率（如果没有）
    for (const match of matches.results) {
      const odds = await env.DB.prepare(
        'SELECT * FROM odds WHERE match_id = ? LIMIT 1'
      ).bind(match.match_id).first()
      
      if (!odds) {
        // 生成基于数学模型的赔率
        const homeRank = getFifaRanking(match.home_team)
        const awayRank = getFifaRanking(match.away_team)
        
        const homeElo = 1600 + (100 - homeRank) * 5 + 100
        const awayElo = 1600 + (100 - awayRank) * 5
        
        const homeExpected = 1 / (1 + Math.pow(10, (awayElo - homeElo) / 400))
        const drawProb = Math.max(0.15, 0.35 - Math.abs(homeElo - awayElo) / 2000)
        const homeProb = homeExpected * (1 - drawProb)
        const awayProb = (1 - homeExpected) * (1 - drawProb)
        
        const total = 1.08
        const homeOdds = total / homeProb
        const drawOdds = total / drawProb
        const awayOdds = total / awayProb
        
        await env.DB.prepare(`
          INSERT INTO odds (match_id, source, home_win_odds, draw_odds, away_win_odds, 
                           kelly_home_win, kelly_draw, kelly_away_win)
          VALUES (?, 'math_model', ?, ?, ?, ?, ?, ?)
        `).bind(
          match.match_id,
          Math.round(homeOdds * 100) / 100,
          Math.round(drawOdds * 100) / 100,
          Math.round(awayOdds * 100) / 100,
          Math.round(homeOdds * homeProb * 10000) / 10000,
          Math.round(drawOdds * drawProb * 10000) / 10000,
          Math.round(awayOdds * awayProb * 10000) / 10000
        ).run()
        
        console.log(`为 ${match.home_team} vs ${match.away_team} 生成赔率`)
      }
    }
    
    // 3. 调用 AI 分析（取第一场）
    if (matches.results.length > 0) {
      const matchToAnalyze = matches.results[0]
      console.log(`准备 AI 分析: ${matchToAnalyze.home_team} vs ${matchToAnalyze.away_team}`)
      
      // 构建 prompt
      const prompt = `分析2026世界杯比赛: ${matchToAnalyze.home_team} vs ${matchToAnalyze.away_team}
      
请返回JSON格式预测:
{
  "home_win_prob": 0.45,
  "draw_prob": 0.25,
  "away_win_prob": 0.30,
  "predicted_result": "home_win",
  "confidence_level": "medium",
  "overall_score": 72,
  "recommended_bet": "home",
  "analysis": "分析内容"
}`
      
      try {
        const response = await fetch(env.LONGCAT_API_URL + '/chat/completions', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${env.LONGCAT_API_KEY}`
          },
          body: JSON.stringify({
            model: 'LongCat-2.0-Preview',
            messages: [
              { role: 'system', content: '你是足球分析师，用JSON返回预测结果。' },
              { role: 'user', content: prompt }
            ],
            temperature: 0.7,
            max_tokens: 500
          })
        })
        
        if (response.ok) {
          const aiResult = await response.json()
          const content = aiResult.choices[0]?.message?.content
          
          // 解析 AI 结果
          const jsonMatch = content.match(/\{[\s\S]*\}/)
          if (jsonMatch) {
            const prediction = JSON.parse(jsonMatch[0])
            
            await env.DB.prepare(`
              INSERT INTO predictions (match_id, ai_home_win_prob, ai_draw_prob, ai_away_win_prob,
                                       predicted_result, confidence_level, overall_score, 
                                       recommended_bet, ai_analysis, model_used)
              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'LongCat-2.0-Preview')
            `).bind(
              matchToAnalyze.match_id,
              prediction.home_win_prob,
              prediction.draw_prob,
              prediction.away_win_prob,
              prediction.predicted_result,
              prediction.confidence_level,
              prediction.overall_score,
              prediction.recommended_bet,
              prediction.analysis
            ).run()
            
            console.log(`AI 分析完成: ${matchToAnalyze.home_team} vs ${matchToAnalyze.away_team}`)
          }
        }
      } catch (aiError) {
        console.error('AI 分析失败:', aiError)
      }
    }
    
    console.log('定时任务执行完成')
  } catch (error) {
    console.error('定时任务执行失败:', error)
  }
}

// FIFA 排名辅助函数
function getFifaRanking(teamName: string): number {
  const rankings: Record<string, number> = {
    "Argentina": 1, "France": 2, "Brazil": 3, "England": 4, "Belgium": 5,
    "Croatia": 6, "Netherlands": 7, "Portugal": 8, "Italy": 9, "Spain": 10,
    "Morocco": 11, "Switzerland": 12, "USA": 13, "Germany": 14, "Mexico": 15,
    "Uruguay": 16, "Colombia": 17, "Japan": 18, "Denmark": 19, "Senegal": 20,
    "Iran": 21, "Australia": 23, "Korea Republic": 25, "Canada": 26,
    "Turkey": 29, "Sweden": 30, "Qatar": 31, "Saudi Arabia": 32,
    "Czechia": 36, "Scotland": 37, "Norway": 38, "Ecuador": 27,
    "Egypt": 28, "Nigeria": 41, "Cameroon": 42, "Ghana": 43, "Ivory Coast": 44,
    "Algeria": 45, "Tunisia": 46, "Paraguay": 47, "Bosnia-H.": 48, "Haiti": 49,
    "Cape Verde": 50, "Curaçao": 80, "Jordan": 65, "New Zealand": 100, "Iraq": 55
  }
  return rankings[teamName] || 50
}

// 导出定时任务处理器
export default {
  fetch: app.fetch,
  scheduled: handleScheduled
}
