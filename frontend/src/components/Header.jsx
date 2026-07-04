import React from 'react'

const INTERVALS = [
  { value: '1h', label: '1H' },
  { value: '4h', label: '4H' },
  { value: '1d', label: '1D' },
  { value: '1w', label: '1W' },
]

function Header({ symbol, setSymbol, interval, setInterval, symbols, onAnalyze, loading }) {
  return (
    <header className="bg-gray-800 border-b border-gray-700 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 py-3">
        <div className="flex items-center justify-between flex-wrap gap-3">
          {/* Logo */}
          <div className="flex items-center gap-2">
            <span className="text-2xl">📊</span>
            <h1 className="text-lg font-bold bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent">
              Crypto Analyzer Pro
            </h1>
          </div>

          {/* Controls */}
          <div className="flex items-center gap-3 flex-wrap">
            {/* Symbol Select */}
            <select
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="bg-gray-700 border border-gray-600 rounded-lg px-3 py-2 text-sm text-white focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            >
              {(symbols.length > 0 ? symbols : ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT']).map(s => (
                <option key={s} value={s}>{s.replace('USDT', '/USDT')}</option>
              ))}
            </select>

            {/* Interval Select */}
            <div className="flex bg-gray-700 rounded-lg overflow-hidden">
              {INTERVALS.map(i => (
                <button
                  key={i.value}
                  onClick={() => setInterval(i.value)}
                  className={`px-3 py-2 text-xs font-medium transition-colors
                    ${interval === i.value 
                      ? 'bg-indigo-600 text-white' 
                      : 'text-gray-300 hover:bg-gray-600'}`}
                >
                  {i.label}
                </button>
              ))}
            </div>

            {/* Analyze Button */}
            <button
              onClick={onAnalyze}
              disabled={loading}
              className={`px-5 py-2 rounded-lg text-sm font-medium transition-all
                ${loading 
                  ? 'bg-gray-600 text-gray-400 cursor-not-allowed' 
                  : 'bg-indigo-600 hover:bg-indigo-700 text-white shadow-lg shadow-indigo-600/20'}`}
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  جاري التحليل...
                </span>
              ) : 'تحليل شامل'}
            </button>
          </div>
        </div>
      </div>
    </header>
  )
}

export default Header
