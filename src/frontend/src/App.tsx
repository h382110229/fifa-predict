import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom'
import HomePage from './pages/HomePage'
import MatchDetail from './pages/MatchDetail'
import StatisticsPage from './pages/Statistics'

function Navigation() {
  const location = useLocation()
  
  return (
    <nav className="bg-white shadow-sm border-b">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-12">
          <div className="flex items-center space-x-8">
            <Link to="/" className="text-xl font-bold text-gray-900">
              FIFA Predict 2026
            </Link>
            <Link 
              to="/" 
              className={`text-sm ${location.pathname === '/' ? 'text-blue-600 font-medium' : 'text-gray-500 hover:text-gray-700'}`}
            >
              比赛预测
            </Link>
            <Link 
              to="/statistics" 
              className={`text-sm ${location.pathname === '/statistics' ? 'text-blue-600 font-medium' : 'text-gray-500 hover:text-gray-700'}`}
            >
              统计分析
            </Link>
          </div>
        </div>
      </div>
    </nav>
  )
}

function App() {
  return (
    <Router>
      <Navigation />
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/match/:id" element={<MatchDetail />} />
        <Route path="/statistics" element={<StatisticsPage />} />
      </Routes>
    </Router>
  )
}

export default App
