/**
 * API utilities for communicating with the backend
 */

const API_BASE = '/api'

async function apiCall(endpoint, options = {}) {
  try {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    })
    
    if (!response.ok) {
      throw new Error(`API Error: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error(`API call failed: ${endpoint}`, error)
    throw error
  }
}

export async function fetchAnalysis(symbol, interval = '4h') {
  return apiCall(`/analyze/${symbol}?interval=${interval}`)
}

export async function fetchCoinGeckoAnalysis(coinId, days = 90) {
  return apiCall(`/analyze/coingecko/${coinId}?days=${days}`)
}

export async function fetchQuickSignal(symbol, interval = '4h') {
  return apiCall(`/quick-signal/${symbol}?interval=${interval}`)
}

export async function fetchKlines(symbol, interval = '4h', limit = 200) {
  return apiCall(`/klines/${symbol}?interval=${interval}&limit=${limit}`)
}

export async function fetchTicker(symbol) {
  return apiCall(`/ticker/${symbol}`)
}

export async function fetchSymbols() {
  return apiCall('/symbols')
}

export async function fetchOrderBook(symbol) {
  return apiCall(`/orderbook/${symbol}`)
}

export async function fetchGlobalMarket() {
  return apiCall('/market/global')
}

export async function fetchTrending() {
  return apiCall('/market/trending')
}

export async function fetchTopCoins(limit = 50) {
  return apiCall(`/market/top?limit=${limit}`)
}

export async function searchCoin(query) {
  return apiCall(`/coin/search?q=${encodeURIComponent(query)}`)
}

export async function fetchCoinDetails(coinId) {
  return apiCall(`/coin/${coinId}`)
}
