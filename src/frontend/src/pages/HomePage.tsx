import { useState, useEffect } from 'react'
import { fetchMatches, fetchLatestPrediction, fetchLatestOdds } from '../services/api'

interface Match {
  match_id: string
  home_team: string
  away_team: string
  home_team_en?: string
  away_team_en?: string
  match_time: string
  group_name?: string
  stage?: string
  venue?: string
  status: string
  home_score?: number
  away_score?: number
}

interface Odds {
  home_win_odds?: number
  draw_odds?: number
  away_win_odds?: number
  kelly_home_win?: number
  kelly_draw?: number
  kelly_away_win?: number
}

interface Prediction {
  match_id: string
  ai_home_win_prob: number
  ai_draw_prob: number
  ai_away_win_prob: number
  predicted_result: string
  confidence_level: string
  overall_score: number
  recommended_bet?: string
  kelly_index_home?: number
  kelly_index_draw?: number
  kelly_index_away?: number
}

interface MatchWithPrediction extends Match {
  prediction?: Prediction
  odds?: Odds
}

export default function HomePage() {
  const [matches, setMatches] = useState<MatchWithPrediction[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState('all')
  const [groupFilter, setGroupFilter] = useState('all')
  const [sortBy, setSortBy] = useState('time')
  const [confidenceFilter, setConfidenceFilter] = useState('all')

  useEffect(() => {
    fetchMatchesData()
  }, [])

  const fetchMatchesData = async () => {
    try {
      setLoading(true)
      const data = await fetchMatches()
      
      if (data.success) {
        const matchesWithPredictions = await Promise.all(
          data.data.map(async (match: Match) => {
            try {
              const [predData, oddsData] = await Promise.all([
                fetchLatestPrediction(match.match_id),
                fetchLatestOdds(match.match_id)
              ])
              return {
                ...match,
                prediction: predData.success ? predData.data : undefined,
                odds: oddsData.success ? oddsData.data : undefined
              }
            } catch {
              return match
            }
          })
        )
        setMatches(matchesWithPredictions)
      } else {
        setError(data.error || '获取数据失败')
      }
    } catch (err) {
      setError('网络请求失败')
    } finally {
      setLoading(false)
    }
  }

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleDateString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const getFlagEmoji = (teamName: string) => {
    const flags: Record<string, string> = {
      '巴西': '🇧🇷', '德国': '🇩🇪', '阿根廷': '🇦🇷', '法国': '🇫🇷',
      '英格兰': '🏴󠁧󠁢󠁥󠁮󠁧󠁿', '西班牙': '🇪🇸', '意大利': '🇮🇹', '荷兰': '🇳🇱',
      '葡萄牙': '🇵🇹', '比利时': '🇧🇪', '日本': '🇯🇵', '韩国': '🇰🇷',
      '中国': '🇨🇳', '美国': '🇺🇸', '墨西哥': '🇲🇽', '澳大利亚': '🇦🇺'
    }
    return flags[teamName] || '🏳️'
  }

  const filteredAndSortedMatches = matches
    .filter(match => {
      // 状态筛选
      if (filter === 'pending' && match.status !== 'pending') return false
      if (filter === 'finished' && match.status !== 'finished') return false
      if (filter === 'analyzed' && !match.prediction) return false
      
      // 小组筛选
      if (groupFilter !== 'all' && match.group_name !== groupFilter) return false
      
      // 置信度筛选
      if (confidenceFilter !== 'all' && match.prediction?.confidence_level !== confidenceFilter) return false
      
      return true
    })
    .sort((a, b) => {
      // 排序
      switch (sortBy) {
        case 'time':
          return new Date(a.match_time).getTime() - new Date(b.match_time).getTime()
        case 'score':
          return (b.prediction?.overall_score || 0) - (a.prediction?.overall_score || 0)
        case 'confidence':
          const confOrder = { high: 3, medium: 2, low: 1 }
          return (confOrder[b.prediction?.confidence_level as keyof typeof confOrder] || 0) - 
                 (confOrder[a.prediction?.confidence_level as keyof typeof confOrder] || 0)
        default:
          return 0
      }
    })

  // 获取所有小组
  const groups = [...new Set(matches.map(m => m.group_name).filter(Boolean))].sort()

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl text-gray-600">加载中...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl text-red-600">错误: {error}</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-100">
      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {/* 筛选器 */}
        <div className="mb-6 space-y-4">
          {/* 状态筛选 */}
          <div className="flex flex-wrap gap-2">
            <span className="text-sm font-medium text-gray-700 py-2">状态:</span>
            {[
              { key: 'all', label: '全部' },
              { key: 'pending', label: '待分析' },
              { key: 'analyzed', label: '已分析' },
              { key: 'finished', label: '已完成' }
            ].map(item => (
              <button
                key={item.key}
                onClick={() => setFilter(item.key)}
                className={`px-3 py-1 rounded-lg text-sm ${
                  filter === item.key ? 'bg-blue-600 text-white' : 'bg-white text-gray-700 hover:bg-gray-50'
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
          
          {/* 小组筛选 */}
          <div className="flex flex-wrap gap-2">
            <span className="text-sm font-medium text-gray-700 py-2">小组:</span>
            <button
              onClick={() => setGroupFilter('all')}
              className={`px-3 py-1 rounded-lg text-sm ${
                groupFilter === 'all' ? 'bg-green-600 text-white' : 'bg-white text-gray-700 hover:bg-gray-50'
              }`}
            >
              全部
            </button>
            {groups.map(group => (
              <button
                key={group}
                onClick={() => setGroupFilter(group || 'all')}
                className={`px-3 py-1 rounded-lg text-sm ${
                  groupFilter === group ? 'bg-green-600 text-white' : 'bg-white text-gray-700 hover:bg-gray-50'
                }`}
              >
                {group}组
              </button>
            ))}
          </div>
          
          {/* 排序和置信度 */}
          <div className="flex flex-wrap gap-4">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium text-gray-700">排序:</span>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="px-3 py-1 rounded-lg text-sm border bg-white"
              >
                <option value="time">按时间</option>
                <option value="score">按评分</option>
                <option value="confidence">按置信度</option>
              </select>
            </div>
            
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium text-gray-700">置信度:</span>
              <select
                value={confidenceFilter}
                onChange={(e) => setConfidenceFilter(e.target.value)}
                className="px-3 py-1 rounded-lg text-sm border bg-white"
              >
                <option value="all">全部</option>
                <option value="high">高</option>
                <option value="medium">中</option>
                <option value="low">低</option>
              </select>
            </div>
            
            <div className="text-sm text-gray-500 py-1">
              共 {filteredAndSortedMatches.length} 场比赛
            </div>
          </div>
        </div>

        {/* 比赛列表 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredAndSortedMatches.map((match) => (
            <div key={match.match_id} className="bg-white rounded-lg shadow-md p-4 hover:shadow-lg transition-shadow">
              {/* 比赛头部 */}
              <div className="flex justify-between items-center mb-3">
                <span className="text-sm text-gray-500">{match.group_name || match.stage}</span>
                <span className="text-sm text-gray-500">{formatDate(match.match_time)}</span>
              </div>

              {/* 球队对阵 */}
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <span className="text-2xl">{getFlagEmoji(match.home_team)}</span>
                  <span className="font-medium">{match.home_team}</span>
                </div>
                <div className="text-lg font-bold text-gray-400">VS</div>
                <div className="flex items-center gap-2">
                  <span className="font-medium">{match.away_team}</span>
                  <span className="text-2xl">{getFlagEmoji(match.away_team)}</span>
                </div>
              </div>

              {/* 比分（如果已结束） */}
              {match.status === 'finished' && match.home_score !== undefined && (
                <div className="text-center text-2xl font-bold mb-4">
                  {match.home_score} - {match.away_score}
                </div>
              )}

              {/* 预测信息 */}
              {match.prediction && (
                <div className="border-t pt-3">
                  {/* 概率条 + 赔率 */}
                  <div className="space-y-2 mb-3">
                    <div className="flex items-center gap-2">
                      <span className="w-8 text-sm font-medium">胜</span>
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-green-500 h-2 rounded-full"
                          style={{ width: `${match.prediction.ai_home_win_prob * 100}%` }}
                        />
                      </div>
                      <span className="w-10 text-sm text-right font-medium">
                        {(match.prediction.ai_home_win_prob * 100).toFixed(0)}%
                      </span>
                      {match.odds?.home_win_odds && (
                        <span className="w-14 text-sm text-right text-orange-600 font-bold">
                          {match.odds.home_win_odds.toFixed(2)}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-8 text-sm font-medium">平</span>
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-yellow-500 h-2 rounded-full"
                          style={{ width: `${match.prediction.ai_draw_prob * 100}%` }}
                        />
                      </div>
                      <span className="w-10 text-sm text-right font-medium">
                        {(match.prediction.ai_draw_prob * 100).toFixed(0)}%
                      </span>
                      {match.odds?.draw_odds && (
                        <span className="w-14 text-sm text-right text-orange-600 font-bold">
                          {match.odds.draw_odds.toFixed(2)}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-8 text-sm font-medium">负</span>
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-red-500 h-2 rounded-full"
                          style={{ width: `${match.prediction.ai_away_win_prob * 100}%` }}
                        />
                      </div>
                      <span className="w-10 text-sm text-right font-medium">
                        {(match.prediction.ai_away_win_prob * 100).toFixed(0)}%
                      </span>
                      {match.odds?.away_win_odds && (
                        <span className="w-14 text-sm text-right text-orange-600 font-bold">
                          {match.odds.away_win_odds.toFixed(2)}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* 凯利指数 */}
                  {match.odds?.kelly_home_win && (
                    <div className="flex justify-between text-xs text-gray-500 mb-2">
                      <span>凯利指数:</span>
                      <span>
                        <span className={(match.odds.kelly_home_win ?? 0) > 1 ? 'text-red-500' : 'text-green-500'}>
                          {(match.odds.kelly_home_win ?? 0).toFixed(2)}
                        </span>
                        {' / '}
                        <span className={(match.odds.kelly_draw ?? 0) > 1 ? 'text-red-500' : 'text-green-500'}>
                          {(match.odds.kelly_draw ?? 0).toFixed(2)}
                        </span>
                        {' / '}
                        <span className={(match.odds.kelly_away_win ?? 0) > 1 ? 'text-red-500' : 'text-green-500'}>
                          {(match.odds.kelly_away_win ?? 0).toFixed(2)}
                        </span>
                      </span>
                    </div>
                  )}

                  {/* 综合评分 */}
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-gray-600">
                      综合评分: <span className="font-bold">{match.prediction.overall_score}/100</span>
                    </span>
                    <span className={`px-2 py-1 rounded text-xs ${
                      match.prediction.confidence_level === 'high' ? 'bg-green-100 text-green-800' :
                      match.prediction.confidence_level === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                      'bg-red-100 text-red-800'
                    }`}>
                      置信度: {match.prediction.confidence_level === 'high' ? '高' :
                               match.prediction.confidence_level === 'medium' ? '中' : '低'}
                    </span>
                  </div>

                  {/* 推荐方向 */}
                  {match.prediction.recommended_bet && (
                    <div className="mt-2 p-2 bg-blue-50 rounded text-sm">
                      <span className="text-blue-600 font-medium">
                        💡 推荐: {match.prediction.recommended_bet === 'home' ? '主胜' :
                                  match.prediction.recommended_bet === 'draw' ? '平局' : '客胜'}
                      </span>
                      {match.odds?.home_win_odds && (
                        <span className="text-gray-500 ml-2">
                          (赔率 {match.prediction.recommended_bet === 'home' ? match.odds.home_win_odds.toFixed(2) :
                                  match.prediction.recommended_bet === 'draw' ? (match.odds.draw_odds ?? 0).toFixed(2) :
                                  (match.odds.away_win_odds ?? 0).toFixed(2)})
                        </span>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* 无预测信息 */}
              {!match.prediction && match.status === 'pending' && (
                <div className="border-t pt-3 text-center text-gray-500">
                  待分析
                </div>
              )}
            </div>
          ))}
        </div>

        {/* 空状态 */}
        {filteredAndSortedMatches.length === 0 && (
          <div className="text-center py-12 text-gray-500">
            暂无符合条件的比赛数据
          </div>
        )}
      </main>
    </div>
  )
}
