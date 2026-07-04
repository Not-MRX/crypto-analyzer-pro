import React from 'react'

function AnalysisPanel({ data, type }) {
  if (!data) {
    return (
      <div className="bg-gray-800 rounded-xl border border-gray-700 p-8 text-center">
        <p className="text-gray-400">لا توجد بيانات متاحة لهذا التحليل</p>
      </div>
    )
  }

  if (data.error) {
    return (
      <div className="bg-red-900/20 rounded-xl border border-red-500/30 p-4">
        <p className="text-red-400">خطأ: {data.error}</p>
      </div>
    )
  }

  const renderTechnical = () => {
    const indicators = data.indicators || {}
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {/* RSI */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">RSI</h4>
            <div className="text-3xl font-bold font-mono mb-2">
              {indicators.rsi?.value || '--'}
            </div>
            <span className={`text-xs px-2 py-1 rounded-full ${
              indicators.rsi?.signal === 'oversold' ? 'bg-green-500/20 text-green-400' :
              indicators.rsi?.signal === 'overbought' ? 'bg-red-500/20 text-red-400' :
              'bg-gray-600 text-gray-300'
            }`}>
              {indicators.rsi?.signal === 'oversold' ? 'تشبع بيعي' :
               indicators.rsi?.signal === 'overbought' ? 'تشبع شرائي' : 'محايد'}
            </span>
          </div>

          {/* MACD */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">MACD</h4>
            <div className="space-y-1 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">MACD</span>
                <span className="font-mono">{indicators.macd?.macd}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Signal</span>
                <span className="font-mono">{indicators.macd?.signal_line}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Histogram</span>
                <span className={`font-mono ${indicators.macd?.histogram > 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {indicators.macd?.histogram}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">التقاطع</span>
                <span className={`text-xs px-2 py-0.5 rounded ${
                  indicators.macd?.crossover === 'bullish_cross' ? 'bg-green-500/20 text-green-400' :
                  indicators.macd?.crossover === 'bearish_cross' ? 'bg-red-500/20 text-red-400' :
                  'text-gray-400'
                }`}>
                  {indicators.macd?.crossover === 'bullish_cross' ? 'تقاطع صعودي' :
                   indicators.macd?.crossover === 'bearish_cross' ? 'تقاطع هبوطي' : 'لا يوجد'}
                </span>
              </div>
            </div>
          </div>

          {/* Moving Averages */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">المتوسطات المتحركة</h4>
            <div className={`text-lg font-bold mb-2 ${
              indicators.moving_averages?.trend?.includes('bullish') ? 'text-green-400' :
              indicators.moving_averages?.trend?.includes('bearish') ? 'text-red-400' :
              'text-yellow-400'
            }`}>
              {indicators.moving_averages?.trend === 'strong_bullish' ? 'صعود قوي' :
               indicators.moving_averages?.trend === 'bullish' ? 'صعودي' :
               indicators.moving_averages?.trend === 'strong_bearish' ? 'هبوط قوي' :
               indicators.moving_averages?.trend === 'bearish' ? 'هبوطي' : 'محايد'}
            </div>
            <div className="space-y-1 text-xs">
              {indicators.moving_averages?.data && Object.entries(indicators.moving_averages.data).map(([key, val]) => (
                <div key={key} className="flex justify-between">
                  <span className="text-gray-400">{key.toUpperCase()}</span>
                  <span className={val.position === 'above' ? 'text-green-400' : 'text-red-400'}>
                    {val.value?.toFixed(2)} ({val.distance_pct}%)
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Bollinger Bands */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">بولينجر باند</h4>
            <div className="space-y-1 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">العلوي</span>
                <span className="font-mono text-red-400">{indicators.bollinger_bands?.upper}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">الأوسط</span>
                <span className="font-mono">{indicators.bollinger_bands?.middle}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">السفلي</span>
                <span className="font-mono text-green-400">{indicators.bollinger_bands?.lower}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Squeeze</span>
                <span className={indicators.bollinger_bands?.squeeze ? 'text-yellow-400' : 'text-gray-400'}>
                  {indicators.bollinger_bands?.squeeze ? 'نعم - انفجار قادم' : 'لا'}
                </span>
              </div>
            </div>
          </div>

          {/* ATR */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">ATR (التذبذب)</h4>
            <div className="text-2xl font-bold font-mono mb-1">
              {indicators.atr?.pct}%
            </div>
            <span className={`text-xs px-2 py-1 rounded-full ${
              indicators.atr?.volatility === 'high' ? 'bg-red-500/20 text-red-400' :
              indicators.atr?.volatility === 'low' ? 'bg-blue-500/20 text-blue-400' :
              'bg-gray-600 text-gray-300'
            }`}>
              {indicators.atr?.volatility === 'high' ? 'تذبذب عالي' :
               indicators.atr?.volatility === 'low' ? 'تذبذب منخفض' : 'طبيعي'}
            </span>
          </div>

          {/* Stochastic */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">Stochastic</h4>
            <div className="space-y-1 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">%K</span>
                <span className="font-mono">{indicators.stochastic?.k}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">%D</span>
                <span className="font-mono">{indicators.stochastic?.d}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">الإشارة</span>
                <span className={
                  indicators.stochastic?.signal === 'oversold' ? 'text-green-400' :
                  indicators.stochastic?.signal === 'overbought' ? 'text-red-400' : 'text-gray-400'
                }>
                  {indicators.stochastic?.signal === 'oversold' ? 'تشبع بيعي' :
                   indicators.stochastic?.signal === 'overbought' ? 'تشبع شرائي' : 'محايد'}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Composite Signal */}
        {indicators.composite && (
          <div className={`rounded-xl p-4 border ${
            indicators.composite.direction === 'bullish' ? 'border-green-500/30 bg-green-500/5' :
            indicators.composite.direction === 'bearish' ? 'border-red-500/30 bg-red-500/5' :
            'border-yellow-500/30 bg-yellow-500/5'
          }`}>
            <h4 className="font-semibold mb-2">الإشارة المركبة</h4>
            <div className="flex items-center gap-4">
              <span className="text-2xl">
                {indicators.composite.direction === 'bullish' ? '🟢' :
                 indicators.composite.direction === 'bearish' ? '🔴' : '🟡'}
              </span>
              <div>
                <p className="font-bold">
                  {indicators.composite.direction === 'bullish' ? 'صعودي' :
                   indicators.composite.direction === 'bearish' ? 'هبوطي' : 'محايد'}
                </p>
                <p className="text-sm text-gray-400">
                  إشارات صعودية: {indicators.composite.bullish_signals} | 
                  إشارات هبوطية: {indicators.composite.bearish_signals} | 
                  الثقة: {indicators.composite.confidence}%
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    )
  }

  const renderSMC = () => {
    const results = data.results || {}
    return (
      <div className="space-y-4">
        {/* Market Structure */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-indigo-400 mb-3">هيكل السوق (Market Structure)</h4>
          <div className={`text-xl font-bold ${
            results.market_structure?.trend === 'bullish' ? 'text-green-400' :
            results.market_structure?.trend === 'bearish' ? 'text-red-400' : 'text-yellow-400'
          }`}>
            {results.market_structure?.trend === 'bullish' ? 'صعودي (HH + HL)' :
             results.market_structure?.trend === 'bearish' ? 'هبوطي (LH + LL)' :
             results.market_structure?.trend === 'ranging' ? 'عرضي' : 'غير محدد'}
          </div>
        </div>

        {/* Order Blocks */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-indigo-400 mb-3">Order Blocks</h4>
          <div className="space-y-2">
            {results.order_blocks?.active?.slice(0, 5).map((ob, i) => (
              <div key={i} className={`flex justify-between items-center text-sm p-2 rounded ${
                ob.type === 'bullish' ? 'bg-green-500/10' : 'bg-red-500/10'
              }`}>
                <span className={ob.type === 'bullish' ? 'text-green-400' : 'text-red-400'}>
                  {ob.type === 'bullish' ? '🟢 OB صعودي' : '🔴 OB هبوطي'}
                </span>
                <span className="font-mono">{ob.top?.toFixed(2)} - {ob.bottom?.toFixed(2)}</span>
              </div>
            ))}
            {(!results.order_blocks?.active || results.order_blocks.active.length === 0) && (
              <p className="text-gray-400 text-sm">لا توجد Order Blocks نشطة</p>
            )}
          </div>
        </div>

        {/* Fair Value Gaps */}
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-indigo-400 mb-3">الفجوات السعرية (FVG)</h4>
          <div className="space-y-2">
            {results.fair_value_gaps?.unfilled?.slice(0, 5).map((fvg, i) => (
              <div key={i} className={`flex justify-between items-center text-sm p-2 rounded ${
                fvg.type === 'bullish' ? 'bg-green-500/10' : 'bg-red-500/10'
              }`}>
                <span className={fvg.type === 'bullish' ? 'text-green-400' : 'text-red-400'}>
                  {fvg.type === 'bullish' ? '🟢 FVG صعودي' : '🔴 FVG هبوطي'}
                </span>
                <span className="font-mono text-xs">{fvg.top?.toFixed(2)} - {fvg.bottom?.toFixed(2)} ({fvg.size_pct}%)</span>
              </div>
            ))}
          </div>
        </div>

        {/* SMC Signal */}
        {results.signal && (
          <div className={`rounded-xl p-4 border ${
            results.signal.direction === 'bullish' ? 'border-green-500/30 bg-green-500/5' :
            results.signal.direction === 'bearish' ? 'border-red-500/30 bg-red-500/5' :
            'border-yellow-500/30 bg-yellow-500/5'
          }`}>
            <h4 className="font-semibold mb-2">إشارة SMC</h4>
            <p className="text-sm text-gray-300">الثقة: {results.signal.confidence}%</p>
            <ul className="mt-2 space-y-1">
              {results.signal.reasons?.map((r, i) => (
                <li key={i} className="text-xs text-gray-400">• {r}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    )
  }

  const renderElliott = () => {
    const waves = data.waves || {}
    const analysis = data.analysis || {}
    return (
      <div className="space-y-4">
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-indigo-400 mb-3">التحليل الموجي (Elliott Waves)</h4>
          {waves.valid !== undefined ? (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <span className={waves.valid ? 'text-green-400' : 'text-yellow-400'}>
                  {waves.valid ? '✅ نمط صالح' : '⚠️ نمط غير مكتمل'}
                </span>
                <span className="text-sm text-gray-400">({waves.type})</span>
              </div>
              
              {/* Wave Points */}
              <div className="grid grid-cols-3 gap-2 text-sm">
                {['wave_0', 'wave_1', 'wave_2', 'wave_3', 'wave_4', 'wave_5'].map(w => (
                  waves[w]?.price && (
                    <div key={w} className="bg-gray-900/50 rounded p-2 text-center">
                      <span className="text-xs text-gray-400 block">{w.replace('wave_', 'W')}</span>
                      <span className="font-mono text-xs">{waves[w].price?.toFixed(2)}</span>
                    </div>
                  )
                ))}
              </div>

              {/* Ratios */}
              {waves.ratios && (
                <div className="mt-3 text-xs space-y-1">
                  <p className="text-gray-400">النسب:</p>
                  {Object.entries(waves.ratios).map(([k, v]) => (
                    <div key={k} className="flex justify-between">
                      <span className="text-gray-400">{k}</span>
                      <span className="font-mono">{v}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <p className="text-gray-400">{waves.note || 'لم يتم اكتشاف نمط موجي واضح'}</p>
          )}
        </div>

        {/* Current Wave Phase */}
        {analysis.current_wave && (
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-2">المرحلة الحالية</h4>
            <p className="text-white">{analysis.current_wave.wave}</p>
            <p className="text-sm text-gray-400">{analysis.current_wave.implication}</p>
          </div>
        )}

        {/* Projections */}
        {analysis.projections?.targets?.length > 0 && (
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">الأهداف المتوقعة</h4>
            <div className="space-y-2">
              {analysis.projections.targets.map((t, i) => (
                <div key={i} className="flex justify-between text-sm">
                  <span className="text-gray-400">{t.label}</span>
                  <span className="font-mono text-green-400">{t.price?.toFixed(2)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    )
  }

  const renderHarmonic = () => {
    const patterns = data.detected_patterns || []
    const analysis = data.analysis || {}
    return (
      <div className="space-y-4">
        <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
          <h4 className="font-semibold text-indigo-400 mb-3">الأنماط التوافقية (Harmonic)</h4>
          <p className="text-sm text-gray-400 mb-3">
            إجمالي الأنماط المكتشفة: {data.total_patterns_found || 0}
          </p>
          
          {patterns.length > 0 ? (
            <div className="space-y-3">
              {patterns.map((p, i) => (
                <div key={i} className={`p-3 rounded-lg border ${
                  p.direction === 'bullish' ? 'border-green-500/30 bg-green-500/5' :
                  'border-red-500/30 bg-red-500/5'
                }`}>
                  <div className="flex justify-between items-center mb-2">
                    <span className="font-bold capitalize">{p.pattern}</span>
                    <span className={`text-xs px-2 py-1 rounded-full ${
                      p.completed ? 'bg-green-500/20 text-green-400' : 'bg-yellow-500/20 text-yellow-400'
                    }`}>
                      {p.completed ? 'مكتمل' : 'قيد التشكل'}
                    </span>
                  </div>
                  <div className="text-xs space-y-1">
                    <p className="text-gray-400">الاتجاه: {p.direction === 'bullish' ? 'صعودي' : 'هبوطي'}</p>
                    {p.accuracy && <p className="text-gray-400">الدقة: {p.accuracy}%</p>}
                    {p.completion_zone && (
                      <p className="text-yellow-400">
                        منطقة الاكتمال: {p.completion_zone.low?.toFixed(2)} - {p.completion_zone.high?.toFixed(2)}
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-400">لم يتم اكتشاف أنماط توافقية حالياً</p>
          )}
        </div>

        {/* Signal */}
        {analysis.signal && (
          <div className={`rounded-xl p-4 border ${
            analysis.signal.direction === 'bullish' ? 'border-green-500/30 bg-green-500/5' :
            analysis.signal.direction === 'bearish' ? 'border-red-500/30 bg-red-500/5' :
            'border-yellow-500/30 bg-yellow-500/5'
          }`}>
            <p className="font-semibold">{analysis.signal.reason}</p>
            {analysis.signal.confidence && (
              <p className="text-sm text-gray-400 mt-1">الثقة: {analysis.signal.confidence}%</p>
            )}
          </div>
        )}
      </div>
    )
  }

  const renderOnchain = () => {
    const analysis = data.analysis || {}
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Exchange Flows */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">تدفقات المنصات</h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">صافي 7 أيام</span>
                <span className={`font-mono ${analysis.exchange_flows?.net_flow_7d < 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {analysis.exchange_flows?.net_flow_7d?.toFixed(0)}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">الاتجاه</span>
                <span>{analysis.exchange_flows?.trend === 'outflow' ? '⬅️ خروج (تجميع)' : '➡️ دخول (بيع)'}</span>
              </div>
              <p className="text-xs text-gray-400 mt-2">{analysis.exchange_flows?.interpretation}</p>
            </div>
          </div>

          {/* Whale Activity */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">نشاط الحيتان</h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">معاملات 24h</span>
                <span className="font-mono">{analysis.whale_activity?.total_whale_txs_24h}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">شراء/بيع</span>
                <span className="font-mono">{analysis.whale_activity?.whale_buys}/{analysis.whale_activity?.whale_sells}</span>
              </div>
              <p className="text-xs text-gray-400 mt-2">{analysis.whale_activity?.interpretation}</p>
            </div>
          </div>

          {/* Holder Distribution */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">توزيع المحتفظين</h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">LTH (30d)</span>
                <span className={`font-mono ${analysis.holder_distribution?.lth_supply_change_30d > 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {analysis.holder_distribution?.lth_supply_change_30d > 0 ? '+' : ''}{analysis.holder_distribution?.lth_supply_change_30d}%
                </span>
              </div>
              <p className="text-xs text-gray-400">{analysis.holder_distribution?.interpretation}</p>
            </div>
          </div>

          {/* Network */}
          <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
            <h4 className="font-semibold text-indigo-400 mb-3">صحة الشبكة</h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-400">العناوين النشطة</span>
                <span className="font-mono">{analysis.network_activity?.active_addresses_24h?.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">NVT</span>
                <span className={`${
                  analysis.network_activity?.nvt_signal === 'undervalued' ? 'text-green-400' :
                  analysis.network_activity?.nvt_signal === 'overvalued' ? 'text-red-400' : 'text-gray-300'
                }`}>
                  {analysis.network_activity?.nvt_ratio} ({analysis.network_activity?.nvt_signal})
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  const renderContent = () => {
    switch (type) {
      case 'technical': return renderTechnical()
      case 'smc': return renderSMC()
      case 'elliott': return renderElliott()
      case 'harmonic': return renderHarmonic()
      case 'onchain': return renderOnchain()
      default: return <pre className="text-xs text-gray-400 overflow-auto">{JSON.stringify(data, null, 2)}</pre>
    }
  }

  return (
    <div className="fade-in">
      {renderContent()}
    </div>
  )
}

export default AnalysisPanel
