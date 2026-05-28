import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { fetchMatchDetail, fetchOddsHistory } from '../services/api'

interface Match {
  match_id: string
  home_team: string
  away_team: string
  match_time: string
  group_name?: string
  stage?: string
  venue?: string
  status: string
  home_score?: number
  away_score?: number
  odds?: Odds
  prediction?: Prediction
}

interface Odds {
  home_win_odds: number
  draw_odds: number
  away_win_odds: number
  kelly_home_win?: number
  kelly_draw?: number
  kelly_away_win?: number
}

interface Prediction {
  math_home_win_prob: number
  math_draw_prob: number
  math_away_win_prob: number
  ai_home_win_prob: number
  ai_draw_prob: number
  ai_away_win_prob: number
  predicted_result: string
  confidence_level: string
  overall_score: number
  kelly_index_home?: number
  kelly_index_draw?: number
  kelly_index_away?: number
  recommended_bet?: string
  ai_analysis?: string
  key_factors?: string
  motivation_analysis?: string
}

interface OddsHistory {
  snapshot_time: string
  home_win_odds: number
  draw_odds: number
  away_win_odds: number
}

export default function MatchDetail() {
  const { id } = useParams<{ id: string }>()
  const [match, setMatch] = useState<Match | null>(null)
  const [oddsHistory, setOddsHistory] = useState<OddsHistory[]>([])
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState<'overview' | 'analysis' | 'odds'>('overview')

  useEffect(() => {
    if (id) {
      fetchMatchDetailData()
      fetchOddsHistoryData()
    }
  }, [id])

  const fetchMatchDetailData = async () => {
    try {
      const data = await fetchMatchDetail(id!)
      if (data.success) {
        setMatch(data.data)
      }
    } catch (err) {
      console.error('获取比赛详情失败:', err)
    } finally {
      setLoading(false)
    }
  }

  const fetchOddsHistoryData = async () => {
    try {
      const data = await fetchOddsHistory(id!)
      if (data.success) {
        setOddsHistory(data.data)
      }
    } catch (err) {
      console.error('获取赔率历史失败:', err)
    }
  }

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const getFlagEmoji = (teamName: string) => {
    const flags: Record<string, string> = {
      '巴西': '🇧🇷', '德国': '🇩🇪', '阿根廷': '🇦🇷', '法国': '🇫🇷',
      '英格兰': '🏴󠁧󠁢󠁥󠁮󠁧󠁿', '西班牙': '🇪🇸', '意大利': '🇮🇹', '荷兰': '🇳🇱'
    }
    return flags[teamName] || '🏳️'
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl text-gray-600">加载中...</div>
      </div>
    )
  }

  if (!match) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl text-red-600">比赛不存在</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-100">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto py-4 px-4 sm:px-6 lg:px-8">
          <a href="/" className="text-blue-600 hover:underline mb-2 inline-block">
            ← 返回列表
          </a>
          <h1 className="text-2xl font-bold text-gray-900">比赛详情</h1>
        </div>
      </header>

      <main className="max-w-4xl mx-auto py-6 sm:px-6 lg:px-8">
        {/* 比赛头部信息 */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex justify-between items-center mb-4">
            <span className="text-sm text-gray-500">{match.group_name || match.stage}</span>
            <span className="text-sm text-gray-500">{formatDate(match.match_time)}</span>
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <span className="text-4xl">{getFlagEmoji(match.home_team)}</span>
              <span className="text-xl font-bold">{match.home_team}</span>
            </div>
            
            <div className="text-center">
              {match.status === 'finished' ? (
                <div className="text-3xl font-bold">
                  {match.home_score} - {match.away_score}
                </div>
              ) : (
                <div className="text-xl text-gray-400">VS</div>
              )}
            </div>

            <div className="flex items-center gap-4">
              <span className="text-xl font-bold">{match.away_team}</span>
              <span className="text-4xl">{getFlagEmoji(match.away_team)}</span>
            </div>
          </div>

          {match.venue && (
            <div className="mt-4 text-sm text-gray-500 text-center">
              📍 {match.venue}
            </div>
          )}
        </div>

        {/* 标签页 */}
        <div className="bg-white rounded-lg shadow-md mb-6">
          <div className="flex border-b">
            <button
              onClick={() => setActiveTab('overview')}
              className={`flex-1 py-3 text-center font-medium ${
                activeTab === 'overview' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500'
              }`}
            >
              概览
            </button>
            <button
              onClick={() => setActiveTab('analysis')}
              className={`flex-1 py-3 text-center font-medium ${
                activeTab === 'analysis' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500'
              }`}
            >
              AI分析
            </button>
            <button
              onClick={() => setActiveTab('odds')}
              className={`flex-1 py-3 text-center font-medium ${
                activeTab === 'odds' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500'
              }`}
            >
              赔率走势
            </button>
          </div>

          <div className="p-6">
            {/* 概览标签 */}
            {activeTab === 'overview' && match.prediction && (
              <div className="space-y-6">
                {/* AI预测概率 */}
                <div>
                  <h3 className="text-lg font-semibold mb-4">AI预测概率</h3>
                  <div className="space-y-3">
                    <div className="flex items-center">
                      <span className="w-20 text-gray-600">主胜</span>
                      <div className="flex-1 bg-gray-200 rounded-full h-4 mx-4">
                        <div
                          className="bg-green-500 h-4 rounded-full flex items-center justify-end pr-2"
                          style={{ width: `${match.prediction.ai_home_win_prob * 100}%` }}
                        >
                          <span className="text-xs text-white font-medium">
                            {(match.prediction.ai_home_win_prob * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center">
                      <span className="w-20 text-gray-600">平局</span>
                      <div className="flex-1 bg-gray-200 rounded-full h-4 mx-4">
                        <div
                          className="bg-yellow-500 h-4 rounded-full flex items-center justify-end pr-2"
                          style={{ width: `${match.prediction.ai_draw_prob * 100}%` }}
                        >
                          <span className="text-xs text-white font-medium">
                            {(match.prediction.ai_draw_prob * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center">
                      <span className="w-20 text-gray-600">客胜</span>
                      <div className="flex-1 bg-gray-200 rounded-full h-4 mx-4">
                        <div
                          className="bg-red-500 h-4 rounded-full flex items-center justify-end pr-2"
                          style={{ width: `${match.prediction.ai_away_win_prob * 100}%` }}
                        >
                          <span className="text-xs text-white font-medium">
                            {(match.prediction.ai_away_win_prob * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                {/* 数学模型 vs AI调整对比 */}
                <div>
                  <h3 className="text-lg font-semibold mb-4">数学模型 vs AI调整</h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-gray-50 rounded-lg p-4">
                      <div className="text-sm text-gray-500 mb-2">数学模型</div>
                      <div className="space-y-1">
                        <div>主胜: {(match.prediction.math_home_win_prob * 100).toFixed(1)}%</div>
                        <div>平局: {(match.prediction.math_draw_prob * 100).toFixed(1)}%</div>
                        <div>客胜: {(match.prediction.math_away_win_prob * 100).toFixed(1)}%</div>
                      </div>
                    </div>
                    <div className="bg-blue-50 rounded-lg p-4">
                      <div className="text-sm text-blue-600 mb-2">AI调整后</div>
                      <div className="space-y-1">
                        <div>主胜: {(match.prediction.ai_home_win_prob * 100).toFixed(1)}%</div>
                        <div>平局: {(match.prediction.ai_draw_prob * 100).toFixed(1)}%</div>
                        <div>客胜: {(match.prediction.ai_away_win_prob * 100).toFixed(1)}%</div>
                      </div>
                    </div>
                  </div>
                </div>

                {/* 综合评分 */}
                <div className="flex items-center justify-between bg-blue-50 rounded-lg p-4">
                  <div>
                    <div className="text-sm text-gray-500">综合评分</div>
                    <div className="text-3xl font-bold text-blue-600">{match.prediction.overall_score}</div>
                  </div>
                  <div>
                    <div className="text-sm text-gray-500">置信度</div>
                    <div className={`text-lg font-medium ${
                      match.prediction.confidence_level === 'high' ? 'text-green-600' :
                      match.prediction.confidence_level === 'medium' ? 'text-yellow-600' : 'text-red-600'
                    }`}>
                      {match.prediction.confidence_level === 'high' ? '高' :
                       match.prediction.confidence_level === 'medium' ? '中' : '低'}
                    </div>
                  </div>
                  {match.prediction.recommended_bet && (
                    <div>
                      <div className="text-sm text-gray-500">推荐方向</div>
                      <div className="text-lg font-medium text-blue-600">
                        {match.prediction.recommended_bet === 'home' ? '主胜' :
                         match.prediction.recommended_bet === 'draw' ? '平局' : '客胜'}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* AI分析标签 */}
            {activeTab === 'analysis' && match.prediction && (
              <div className="space-y-6">
                {match.prediction.ai_analysis && (
                  <div>
                    <h3 className="text-lg font-semibold mb-2">分析摘要</h3>
                    <p className="text-gray-700">{match.prediction.ai_analysis}</p>
                  </div>
                )}

                {match.prediction.key_factors && (
                  <div>
                    <h3 className="text-lg font-semibold mb-2">关键因子</h3>
                    <div className="flex flex-wrap gap-2">
                      {JSON.parse(match.prediction.key_factors).map((factor: string, index: number) => (
                        <span key={index} className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm">
                          {factor}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {match.prediction.motivation_analysis && (
                  <div>
                    <h3 className="text-lg font-semibold mb-2">战意分析</h3>
                    <p className="text-gray-700">{match.prediction.motivation_analysis}</p>
                  </div>
                )}

                {/* 凯利指数 */}
                {match.prediction.kelly_index_home && (
                  <div>
                    <h3 className="text-lg font-semibold mb-2">凯利指数</h3>
                    <div className="grid grid-cols-3 gap-4">
                      <div className="text-center">
                        <div className="text-sm text-gray-500">主胜</div>
                        <div className={`text-lg font-medium ${
                          match.prediction.kelly_index_home > 1 ? 'text-green-600' : 'text-red-600'
                        }`}>
                          {match.prediction.kelly_index_home?.toFixed(2)}
                        </div>
                      </div>
                      <div className="text-center">
                        <div className="text-sm text-gray-500">平局</div>
                        <div className={`text-lg font-medium ${
                          (match.prediction.kelly_index_draw || 0) > 1 ? 'text-green-600' : 'text-red-600'
                        }`}>
                          {match.prediction.kelly_index_draw?.toFixed(2)}
                        </div>
                      </div>
                      <div className="text-center">
                        <div className="text-sm text-gray-500">客胜</div>
                        <div className={`text-lg font-medium ${
                          (match.prediction.kelly_index_away || 0) > 1 ? 'text-green-600' : 'text-red-600'
                        }`}>
                          {match.prediction.kelly_index_away?.toFixed(2)}
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* 赔率走势标签 */}
            {activeTab === 'odds' && (
              <div>
                <h3 className="text-lg font-semibold mb-4">赔率变化历史</h3>
                {oddsHistory.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                            时间
                          </th>
                          <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">
                            主胜
                          </th>
                          <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">
                            平局
                          </th>
                          <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">
                            客胜
                          </th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {oddsHistory.map((odds, index) => (
                          <tr key={index}>
                            <td className="px-4 py-3 text-sm text-gray-500">
                              {formatDate(odds.snapshot_time)}
                            </td>
                            <td className="px-4 py-3 text-center text-sm font-medium">
                              {odds.home_win_odds}
                            </td>
                            <td className="px-4 py-3 text-center text-sm font-medium">
                              {odds.draw_odds}
                            </td>
                            <td className="px-4 py-3 text-center text-sm font-medium">
                              {odds.away_win_odds}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="text-center text-gray-500 py-8">
                    暂无赔率历史数据
                  </div>
                )}
              </div>
            )}

            {/* 无预测数据 */}
            {!match.prediction && (
              <div className="text-center text-gray-500 py-8">
                该比赛暂无AI分析预测数据
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
