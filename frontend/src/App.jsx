import React, { useState, useEffect, useCallback } from 'react'
import Dashboard from './components/Dashboard'
import Header from './components/Header'
import AnalysisPanel from './components/AnalysisPanel'
import SignalCard from './components/SignalCard'
import ChartComponent from './components/ChartComponent'
import EngineCards from './components/EngineCards'
import RiskPanel from './components/RiskPanel'
import DebatePanel from './components/DebatePanel'
import LoadingScreen from './components/LoadingScreen'
import { fetchAnalysis, fetchQuickSignal, fetchKlines, fetchSymbols } from './utils/api'

function App() {
  const [symbol, setSymbol] = useState('BTCUSDT')
  const [interval, setInterval] = useState('4h')
  const [analysis, setAnalysis] = useState(null)
  const [quickSignal, setQuickSignal] = useState(null)
  const [candles, setCandles] = useState([])
  const [symbols, setSymbols] = useState([])
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('overview')
  const [error, setError] = useState(null)

  // Load symbols on mount
  useEffect(() => {
    loadSymbols()
  }, [])

  // Load data when symbol or interval changes
  useEffect(() => {
    loadData()
  }, [symbol, interval])

  const loadSymbols = async () => {
    try {
      const data = await fetchSymbols()
      setSymbols(data.symbols || [])
    } catch (err) {
      setSymbols(['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT', 'ADAUSDT', 'DOGEUSDT', 'AVAXUSDT'])
    }
  }

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [analysisData, candleData] = await Promise.all([
        fetchAnalysis(symbol, interval),
        fetchKlines(symbol, interval)
      ])
      setAnalysis(analysisData)
      setCandles(candleData.candles || [])
    } catch (err) {
      setError('Failed to load analysis. Backend may not be running.')
      console.error(err)
    }
    setLoading(false)
  }, [symbol, interval])

  const runFullAnalysis = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchAnalysis(symbol, interval)
      setAnalysis(data)
    } catch (err) {
      setError('Analysis failed. Check backend connection.')
    }
    setLoading(false)
  }

  const tabs = [
    { id: 'overview', label: 'نظرة عامة' },
    { id: 'technical', label: 'التحليل الفني' },
    { id: 'smc', label: 'SMC' },
    { id: 'waves', label: 'الموجات' },
    { id: 'harmonic', label: 'التوافقي' },
    { id: 'onchain', label: 'On-Chain' },
    { id: 'risk', label: 'إدارة المخاطر' },
    { id: 'debate', label: 'مجلس الخبراء' },
  ]

  return (
    <div className="min-h-screen bg-gray-900">
      <Header 
        symbol={symbol}
        setSymbol={setSymbol}
        interval={interval}
        setInterval={setInterval}
        symbols={symbols}
        onAnalyze={runFullAnalysis}
        loading={loading}
      />

      {/* Tab Navigation */}
      <div className="border-b border-gray-700 bg-gray-800/50">
        <div className="max-w-7xl mx-auto px-4">
          <nav className="flex space-x-1 overflow-x-auto" dir="ltr">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-3 text-sm font-medium whitespace-nowrap transition-colors
                  ${activeTab === tab.id 
                    ? 'text-indigo-400 border-b-2 border-indigo-400' 
                    : 'text-gray-400 hover:text-gray-200'}`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {loading && <LoadingScreen />}
        
        {error && (
          <div className="bg-red-900/20 border border-red-500/50 rounded-lg p-4 mb-6">
            <p className="text-red-400">{error}</p>
          </div>
        )}

        {!loading && analysis && (
          <>
            {activeTab === 'overview' && (
              <Dashboard analysis={analysis} candles={candles} />
            )}
            {activeTab === 'technical' && (
              <AnalysisPanel 
                data={analysis.analysis?.technical} 
                type="technical"
              />
            )}
            {activeTab === 'smc' && (
              <AnalysisPanel 
                data={analysis.analysis?.smc} 
                type="smc"
              />
            )}
            {activeTab === 'waves' && (
              <AnalysisPanel 
                data={analysis.analysis?.elliott} 
                type="elliott"
              />
            )}
            {activeTab === 'harmonic' && (
              <AnalysisPanel 
                data={analysis.analysis?.harmonic} 
                type="harmonic"
              />
            )}
            {activeTab === 'onchain' && (
              <AnalysisPanel 
                data={analysis.analysis?.onchain} 
                type="onchain"
              />
            )}
            {activeTab === 'risk' && (
              <RiskPanel data={analysis.analysis?.risk_management} />
            )}
            {activeTab === 'debate' && (
              <DebatePanel data={analysis.analysis?.debate} />
            )}
          </>
        )}

        {!loading && !analysis && !error && (
          <div className="text-center py-20">
            <div className="text-6xl mb-4">📊</div>
            <h2 className="text-2xl font-bold text-gray-200 mb-2">
              نظام التحليل المتكامل للعملات الرقمية
            </h2>
            <p className="text-gray-400 mb-6">
              اختر عملة واضغط "تحليل" لبدء التحليل الشامل
            </p>
            <button
              onClick={runFullAnalysis}
              className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-3 rounded-lg font-medium transition-colors"
            >
              بدء التحليل
            </button>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
