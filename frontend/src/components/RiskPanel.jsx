import React from 'react'

function RiskPanel({ data }) {
  if (!data) {
    return (
      <div className="bg-gray-800 rounded-xl border border-gray-700 p-8 text-center">
        <p className="text-gray-400">لا توجد بيانات إدارة مخاطر متاحة</p>
      </div>
    )
  }

  const analysis = data.analysis || {}

  return (
    <div className="space-y-6 fade-in">
      {/* Trade Quality Grade */}
      {analysis.trade_quality && (
        <div className={`bg-gray-800 rounded-xl border p-6 text-center ${
          analysis.trade_quality.grade === 'A' ? 'border-green-500/30' :
          analysis.trade_quality.grade === 'B' ? 'border-blue-500/30' :
          analysis.trade_quality.grade === 'C' ? 'border-yellow-500/30' :
          'border-red-500/30'
        }`}>
          <div className={`text-5xl font-bold mb-2 ${
            analysis.trade_quality.grade === 'A' ? 'text-green-400' :
            analysis.trade_quality.grade === 'B' ? 'text-blue-400' :
            analysis.trade_quality.grade === 'C' ? 'text-yellow-400' :
            'text-red-400'
          }`}>
            {analysis.trade_quality.grade}
          </div>
          <p className="text-gray-400">جودة الصفقة: {analysis.trade_quality.score?.toFixed(0)}%</p>
          <p className={`text-sm mt-1 ${analysis.trade_quality.tradeable ? 'text-green-400' : 'text-red-400'}`}>
            {analysis.trade_quality.tradeable ? '✅ قابلة للتنفيذ' : '❌ غير موصى بها'}
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Stop Loss */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-red-400 mb-4 flex items-center gap-2">
            🛑 وقف الخسارة
          </h4>
          {analysis.stop_loss && (
            <div className="space-y-3">
              <div className="bg-red-500/10 rounded-lg p-3 text-center">
                <p className="text-xs text-gray-400">الموصى به</p>
                <p className="text-2xl font-bold font-mono text-red-400">
                  {analysis.stop_loss.recommended?.toFixed(4)}
                </p>
                <p className="text-xs text-gray-400">المخاطرة: {analysis.stop_loss.risk_pct}%</p>
              </div>
              
              <div className="space-y-2 text-sm">
                {analysis.stop_loss.levels && Object.entries(analysis.stop_loss.levels).map(([key, val]) => (
                  <div key={key} className="flex justify-between">
                    <span className="text-gray-400 capitalize">{key}</span>
                    <span className="font-mono text-red-300">{val?.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Take Profit */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-green-400 mb-4 flex items-center gap-2">
            🎯 الأهداف
          </h4>
          {analysis.take_profit && (
            <div className="space-y-3">
              <div className="bg-green-500/10 rounded-lg p-3 text-center">
                <p className="text-xs text-gray-400">الهدف الرئيسي (2R)</p>
                <p className="text-2xl font-bold font-mono text-green-400">
                  {analysis.take_profit.recommended_primary?.toFixed(4)}
                </p>
              </div>
              
              {analysis.take_profit.partial_exits && (
                <div className="space-y-2">
                  <p className="text-xs text-gray-400">خطة الخروج التدريجي:</p>
                  {analysis.take_profit.partial_exits.map((exit, i) => (
                    <div key={i} className="flex justify-between text-sm items-center">
                      <span className="text-gray-400">{exit.label} ({exit.size})</span>
                      <span className="font-mono text-green-300">{exit.level?.toFixed(4)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Position Sizing */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-indigo-400 mb-4 flex items-center gap-2">
            📐 حجم المركز
          </h4>
          {analysis.position_sizing && (
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">رأس المال</span>
                <span className="font-mono">${analysis.position_sizing.account_balance?.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">المخاطرة لكل صفقة</span>
                <span className="font-mono">{analysis.position_sizing.risk_per_trade_pct}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">مبلغ المخاطرة</span>
                <span className="font-mono text-yellow-400">${analysis.position_sizing.risk_amount?.toFixed(2)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">حجم المركز</span>
                <span className="font-mono font-bold">{analysis.position_sizing.position_size?.toFixed(6)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">قيمة المركز</span>
                <span className="font-mono">${analysis.position_sizing.position_value?.toFixed(2)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">الرافعة المطلوبة</span>
                <span className="font-mono">{analysis.position_sizing.leverage_needed?.toFixed(1)}x</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">أقصى رافعة آمنة</span>
                <span className="font-mono text-green-400">{analysis.position_sizing.max_safe_leverage}x</span>
              </div>
            </div>
          )}
        </div>

        {/* Risk Reward */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-purple-400 mb-4 flex items-center gap-2">
            ⚖️ نسبة المخاطرة/العائد
          </h4>
          {analysis.risk_reward && (
            <div>
              <div className={`text-center p-4 rounded-lg ${
                analysis.risk_reward.quality === 'excellent' ? 'bg-green-500/10' :
                analysis.risk_reward.quality === 'good' ? 'bg-blue-500/10' :
                analysis.risk_reward.quality === 'acceptable' ? 'bg-yellow-500/10' :
                'bg-red-500/10'
              }`}>
                <p className="text-3xl font-bold font-mono">
                  1 : {analysis.risk_reward.ratio?.toFixed(1)}
                </p>
                <p className={`text-sm mt-1 ${
                  analysis.risk_reward.quality === 'excellent' ? 'text-green-400' :
                  analysis.risk_reward.quality === 'good' ? 'text-blue-400' :
                  analysis.risk_reward.quality === 'acceptable' ? 'text-yellow-400' :
                  'text-red-400'
                }`}>
                  {analysis.risk_reward.quality === 'excellent' ? 'ممتاز' :
                   analysis.risk_reward.quality === 'good' ? 'جيد' :
                   analysis.risk_reward.quality === 'acceptable' ? 'مقبول' : 'ضعيف'}
                </p>
              </div>
              <div className="mt-3 space-y-1 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-400">نسبة المخاطرة</span>
                  <span className="text-red-400">{analysis.risk_reward.risk_pct}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">نسبة العائد</span>
                  <span className="text-green-400">{analysis.risk_reward.reward_pct}%</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ATR Info */}
      {analysis.atr && (
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-indigo-400 mb-2">ATR (متوسط المدى الحقيقي)</h4>
          <div className="flex items-center gap-4 text-sm">
            <span className="font-mono">{analysis.atr.value?.toFixed(4)}</span>
            <span className="text-gray-400">({analysis.atr.percentage}% من السعر)</span>
            <span className="text-gray-400">الفترة: {analysis.atr.period}</span>
          </div>
        </div>
      )}
    </div>
  )
}

export default RiskPanel
