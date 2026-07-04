import React from 'react'
import SignalCard from './SignalCard'
import ChartComponent from './ChartComponent'
import EngineCards from './EngineCards'

function Dashboard({ analysis, candles }) {
  const finalSignal = analysis?.final_signal || {}
  const analysisData = analysis?.analysis || {}

  return (
    <div className="space-y-6 fade-in">
      {/* Final Signal Banner */}
      <div className={`rounded-xl p-6 ${
        finalSignal.direction === 'bullish' ? 'signal-bullish' : 
        finalSignal.direction === 'bearish' ? 'signal-bearish' : 'signal-neutral'
      } bg-gray-800/80 border border-gray-700`}>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <span className="text-3xl">
                {finalSignal.action === 'BUY' ? '🟢' : 
                 finalSignal.action === 'SELL' ? '🔴' : 
                 finalSignal.action === 'EXIT_ALL' ? '🚨' : '🟡'}
              </span>
              <div>
                <h2 className="text-2xl font-bold">
                  {finalSignal.action === 'BUY' ? 'إشارة شراء' : 
                   finalSignal.action === 'SELL' ? 'إشارة بيع' : 
                   finalSignal.action === 'EXIT_ALL' ? 'خروج فوري!' :
                   finalSignal.action === 'WATCH' ? 'مراقبة' : 'محايد'}
                </h2>
                <p className="text-gray-400 text-sm">
                  {analysis?.symbol} | {analysis?.interval} | الثقة: {finalSignal.confidence}%
                </p>
              </div>
            </div>
            {finalSignal.warning && (
              <p className="text-red-400 text-sm mt-2">⚠️ {finalSignal.warning}</p>
            )}
          </div>
          
          <div className="grid grid-cols-3 gap-4 text-center">
            <div className="bg-gray-900/50 rounded-lg px-4 py-2">
              <p className="text-xs text-gray-400">وقف الخسارة</p>
              <p className="text-red-400 font-mono font-bold">
                {finalSignal.stop_loss?.toFixed(2) || '--'}
              </p>
            </div>
            <div className="bg-gray-900/50 rounded-lg px-4 py-2">
              <p className="text-xs text-gray-400">الهدف</p>
              <p className="text-green-400 font-mono font-bold">
                {finalSignal.take_profit?.toFixed(2) || '--'}
              </p>
            </div>
            <div className="bg-gray-900/50 rounded-lg px-4 py-2">
              <p className="text-xs text-gray-400">مخاطر:عوائد</p>
              <p className="text-indigo-400 font-mono font-bold">
                1:{finalSignal.risk_reward?.toFixed(1) || '--'}
              </p>
            </div>
          </div>
        </div>

        {/* Confidence Bar */}
        <div className="mt-4">
          <div className="flex justify-between text-xs text-gray-400 mb-1">
            <span>مستوى الثقة</span>
            <span>{finalSignal.confidence?.toFixed(0)}%</span>
          </div>
          <div className="w-full bg-gray-700 rounded-full h-2">
            <div 
              className={`h-2 rounded-full transition-all duration-1000 ${
                finalSignal.direction === 'bullish' ? 'bg-green-500' :
                finalSignal.direction === 'bearish' ? 'bg-red-500' : 'bg-yellow-500'
              }`}
              style={{ width: `${Math.min(finalSignal.confidence || 0, 100)}%` }}
            />
          </div>
        </div>
      </div>

      {/* Chart */}
      <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
        <h3 className="text-lg font-semibold mb-3">الرسم البياني</h3>
        <ChartComponent 
          candles={candles} 
          signal={finalSignal}
          symbol={analysis?.symbol}
        />
      </div>

      {/* Engine Summary Cards */}
      <EngineCards analysisData={analysisData} />

      {/* Black Swan Alert */}
      {analysisData.black_swan?.analysis?.composite_risk?.risk_level !== 'normal' && (
        <div className="bg-red-900/20 border border-red-500/50 rounded-xl p-4">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-xl">🦢</span>
            <h3 className="font-bold text-red-400">تحذير البجعة السوداء</h3>
          </div>
          <p className="text-red-300 text-sm">
            {analysisData.black_swan?.analysis?.composite_risk?.alert_message}
          </p>
          <p className="text-red-200 text-xs mt-1">
            {analysisData.black_swan?.analysis?.composite_risk?.recommendation}
          </p>
        </div>
      )}
    </div>
  )
}

export default Dashboard
