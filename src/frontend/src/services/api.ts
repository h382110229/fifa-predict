const API_BASE_URL = 'https://api.fifa-predict.hawkren.online'

export async function fetchMatches(status?: string, group?: string): Promise<any> {
  let url = `${API_BASE_URL}/api/matches`
  const params = new URLSearchParams()
  if (status) params.append('status', status)
  if (group) params.append('group', group)
  const queryString = params.toString()
  if (queryString) url += `?${queryString}`

  const response = await fetch(url)
  return response.json()
}

export async function fetchMatchDetail(matchId: string): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/matches/${matchId}`)
  return response.json()
}

export async function fetchOddsHistory(matchId: string, limit = 50): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/matches/${matchId}/odds?limit=${limit}`)
  return response.json()
}

export async function fetchLatestOdds(matchId: string): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/matches/${matchId}/odds/latest`)
  return response.json()
}

export async function fetchPredictions(matchId: string, limit = 10): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/matches/${matchId}/predictions?limit=${limit}`)
  return response.json()
}

export async function fetchLatestPrediction(matchId: string): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/matches/${matchId}/predictions/latest`)
  return response.json()
}

export async function fetchStatistics(): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/statistics`)
  return response.json()
}

export async function fetchTeams(group?: string): Promise<any> {
  let url = `${API_BASE_URL}/api/teams`
  if (group) url += `?group=${group}`
  const response = await fetch(url)
  return response.json()
}

export async function fetchHeadToHead(homeTeam: string, awayTeam: string): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/head-to-head?home=${encodeURIComponent(homeTeam)}&away=${encodeURIComponent(awayTeam)}`)
  return response.json()
}

export async function createMatch(data: any): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/matches`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  return response.json()
}

export async function updateMatchResult(matchId: string, homeScore: number, awayScore: number): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/matches/${matchId}/result`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ home_score: homeScore, away_score: awayScore })
  })
  return response.json()
}

export async function saveOdds(data: any): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/odds`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  return response.json()
}

export async function savePrediction(data: any): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/predictions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  return response.json()
}
