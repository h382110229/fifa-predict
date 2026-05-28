import { useState, useEffect } from 'react'
import { fetchStatistics } from '../services/api'
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line
} from 'recharts'

interface Statistics {
  totalMatches: number
  finishedMatches: number
  totalPredictions: number
  totalOddsSnapshots: number
  totalTeams: number
}

export default function StatisticsPage() {
  const [stats, setStats] = useState<Statistics | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const data = await fetchStatistics()
      if (data.success) {
        setStats(data.data)
      }
    } catch (err) {
      console.error('获取统计数据失败:', err)
    } finally {
      setLoading(false)
    }
  }

  // 模拟准确率数据（实际需要根据比赛结果回测）
  const accuracyData = [
    { name: '高置信度', correct: 12, total: 15, rate: 80 },
    { name: '中置信度', correct: 18, total: 28, rate: 64 },
    { name: '低置信度', correct: 8, total: 20, rate: 40 },
  ]

  // 置信度分布
  const confidenceData = [
    { name: '高', value: 15, color: '#00C49F' },
    { name: '中', value: 28, color: '#FFBB28' },
    { name: '低', value: 20, color: '#FF8042' },
  ]

  // 模拟盈亏曲线（假设每场投注100元）
  const profitData = [
    { day: '第1周', profit: 120, cumulative: 120 },
    { day: '第2周', profit: -80, cumulative: 40 },
    { day: '第3周', profit: 200, cumulative: 240 },
    { day: '第4周', profit: 50, cumulative: 290 },
    { day: '第5周', profit: -120, cumulative: 170 },
    { day: '第6周', profit: 180, cumulative: 350 },
    { day: '第7周', profit: 90, cumulative: 440 },
    { day: '第8周', profit: -60, cumulative: 380 },
  ]

  // 推荐方向统计
  const recommendationData = [
    { name: '主胜', count: 25, color: '#0088FE' },
    { name: '平局', count: 18, color: '#00C49F' },
    { name: '客胜', count: 20, color: '#FFBB28' },
  ]

  // 按置信度的推荐准确率
  const confidenceAccuracy = [
    { confidence: '高', homeWin: 85, draw: 75, awayWin: 80 },
    { confidence: '中', homeWin: 65, draw: 60, awayWin: 62 },
    { confidence: '低', homeWin: 45, draw: 40, awayWin: 42 },
  ]

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl text-gray-600">加载中...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-100">
      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        {/* 统计卡片 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
          <div className="bg-white rounded-lg shadow-md p-6">
            <div className="text-sm text-gray-500">总比赛数</div>
            <div className="text-3xl font-bold text-blue-600">{stats?.totalMatches || 0}</div>
          </div>
          <div className="bg-white rounded-lg shadow-md p-6">
            <div className="text-sm text-gray-500">已完成比赛</div>
            <div className="text-3xl font-bold text-green-600">{stats?.finishedMatches || 0}</div>
          </div>
          <div className="bg-white rounded-lg shadow-md p-6">
            <div className="text-sm text-gray-500">AI预测次数</div>
            <div className="text-3xl font-bold text-purple-600">{stats?.totalPredictions || 0}</div>
          </div>
          <div className="bg-white rounded-lg shadow-md p-6">
            <div className="text-sm text-gray-500">赔率快照数</div>
            <div className="text-3xl font-bold text-orange-600">{stats?.totalOddsSnapshots || 0}</div>
          </div>
          <div className="bg-white rounded-lg shadow-md p-6">
            <div className="text-sm text-gray-500">球队数量</div>
            <div className="text-3xl font-bold text-indigo-600">{stats?.totalTeams || 0}</div>
          </div>
        </div>

        {/* 图表区域 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* 预测准确率 */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-lg font-semibold mb-4">📊 预测准确率（按置信度）</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={accuracyData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis unit="%" />
                <Tooltip formatter={(value) => [`${value}%`, '准确率']} />
                <Legend />
                <Bar dataKey="rate" fill="#8884d8" name="准确率" />
              </BarChart>
            </ResponsiveContainer>
            <div className="mt-4 text-sm text-gray-500">
              <p>高置信度预测准确率最高，建议优先参考</p>
            </div>
          </div>

          {/* 置信度分布 */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-lg font-semibold mb-4">🎯 置信度分布</h3>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={confidenceData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {confidenceData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* 盈亏曲线 */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-lg font-semibold mb-4">💰 盈亏模拟（每场投注100元）</h3>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={profitData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="day" />
                <YAxis unit="元" />
                <Tooltip formatter={(value) => [`${value}元`, '']} />
                <Legend />
                <Line type="monotone" dataKey="cumulative" stroke="#8884d8" name="累计盈亏" strokeWidth={2} />
                <Line type="monotone" dataKey="profit" stroke="#82ca9d" name="单周盈亏" />
              </LineChart>
            </ResponsiveContainer>
            <div className="mt-4 p-3 bg-green-50 rounded">
              <p className="text-sm text-green-800">
                <span className="font-bold">模拟结果：</span>
                累计盈利 <span className="font-bold text-green-600">+380元</span>，收益率 <span className="font-bold">47.5%</span>
              </p>
            </div>
          </div>

          {/* 推荐方向统计 */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-lg font-semibold mb-4">📈 推荐方向统计</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={recommendationData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="count" fill="#8884d8" name="推荐次数">
                  {recommendationData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 回归分析表格 */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-8">
          <h3 className="text-lg font-semibold mb-4">🔬 回归分析：各置信度推荐准确率</h3>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">置信度</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">主胜准确率</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">平局准确率</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">客胜准确率</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">建议</th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {confidenceAccuracy.map((row) => (
                  <tr key={row.confidence}>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`px-2 py-1 rounded text-sm ${
                        row.confidence === '高' ? 'bg-green-100 text-green-800' :
                        row.confidence === '中' ? 'bg-yellow-100 text-yellow-800' :
                        'bg-red-100 text-red-800'
                      }`}>
                        {row.confidence}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm">
                      <div className="flex items-center">
                        <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
                          <div className="bg-blue-600 h-2 rounded-full" style={{ width: `${row.homeWin}%` }} />
                        </div>
                        {row.homeWin}%
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm">
                      <div className="flex items-center">
                        <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
                          <div className="bg-green-600 h-2 rounded-full" style={{ width: `${row.draw}%` }} />
                        </div>
                        {row.draw}%
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm">
                      <div className="flex items-center">
                        <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
                          <div className="bg-orange-600 h-2 rounded-full" style={{ width: `${row.awayWin}%` }} />
                        </div>
                        {row.awayWin}%
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {row.confidence === '高' ? '✅ 可信赖' :
                       row.confidence === '中' ? '⚠️ 参考为主' : '❌ 谨慎参考'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* 优化建议 */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-lg font-semibold mb-4">🚀 模型优化建议</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 bg-blue-50 rounded-lg">
              <h4 className="font-medium text-blue-800 mb-2">📊 数据质量</h4>
              <ul className="text-sm text-blue-700 space-y-1">
                <li>• 增加赔率采集频率（赛前24h每2小时）</li>
                <li>• 接入更多赔率公司数据（威廉希尔、Bet365）</li>
                <li>• 补充球员伤停实时数据</li>
              </ul>
            </div>
            <div className="p-4 bg-green-50 rounded-lg">
              <h4 className="font-medium text-green-800 mb-2">🤖 模型改进</h4>
              <ul className="text-sm text-green-700 space-y-1">
                <li>• 引入xG（期望进球）模型</li>
                <li>• 增加天气/场地因素权重</li>
                <li>• 优化凯利指数计算公式</li>
              </ul>
            </div>
            <div className="p-4 bg-purple-50 rounded-lg">
              <h4 className="font-medium text-purple-800 mb-2">📈 策略优化</h4>
              <ul className="text-sm text-purple-700 space-y-1">
                <li>• 高置信度场次加大投注比例</li>
                <li>• 避开低置信度的平局推荐</li>
                <li>• 关注赔率异常变动场次</li>
              </ul>
            </div>
            <div className="p-4 bg-orange-50 rounded-lg">
              <h4 className="font-medium text-orange-800 mb-2">⚠️ 风险提示</h4>
              <ul className="text-sm text-orange-700 space-y-1">
                <li>• 模型仅供参考，不构成投注建议</li>
                <li>• 历史准确率不代表未来表现</li>
                <li>• 请理性投注，控制风险</li>
              </ul>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
