import React from 'react'

function DebatePanel({ data }) {
  if (!data) {
    return (
      <div className="bg-gray-800 rounded-xl border border-gray-700 p-8 text-center">
        <p className="text-gray-400">لا تتوفر بيانات مجلس الخبراء</p>
      </div>
    )
  }

  const results = data.results || {}
  const consensus = results.consensus || {}
  const agents = results.agents || {}

  const agentConfig = {
    bullish: { icon: '🐂', name: 'المحلل الصعودي', color: 'green' },
    bearish: { icon: '🐻', name: 'المحلل الهبوطي', color: 'red' },
    macro: { icon: '🌐', name: 'استراتيجي الماكرو', color: 'purple' }
  }

  return (
    <div className="space-y-6 fade-in">
      {/* Consensus Result */}
      <div className={`rounded-xl p-6 border ${
        consensus.direction === 'BULLISH' ? 'border-green-500/30 bg-green-500/5' :
        consensus.direction === 'BEARISH' ? 'border-red-500/30 bg-red-500/5' :
        'border-yellow-500/30 bg-yellow-500/5'
      }`}>
        <div className="text-center">
          <span className="text-4xl">
            {consensus.direction === 'BULLISH' ? '🟢' :
             consensus.direction === 'BEARISH' ? '🔴' : '🟡'}
          </span>
          <h2 className="text-2xl font-bold mt-2">
            {consensus.direction === 'BULLISH' ? 'إجماع صعودي' :
             consensus.direction === 'BEARISH' ? 'إجماع هبوطي' : 'لا يوجد إجماع'}
          </h2>
          <p className="text-gray-400 mt-1">
            القرار: <span className="font-bold text-white">{
              consensus.action === 'LONG' ? 'شراء (LONG)' :
              consensus.action === 'SHORT' ? 'بيع (SHORT)' : 'انتظار'
            }</span>
          </p>
          <div className="mt-3 flex justify-center gap-6 text-sm">
            <span className="text-gray-400">الثقة: <span className="text-white font-bold">{consensus.confidence?.toFixed(0)}%</span></span>
            <span className="text-gray-400">الاتفاق: <span className="text-white font-bold">{
              consensus.agreement === 'unanimous_bullish' ? 'إجماع تام (صعود)' :
              consensus.agreement === 'unanimous_bearish' ? 'إجماع تام (هبوط)' :
              consensus.agreement === 'majority_bullish' ? 'أغلبية صعودية' :
              consensus.agreement === 'majority_bearish' ? 'أغلبية هبوطية' : 'منقسم'
            }</span></span>
          </div>
        </div>

        {/* Winning Arguments */}
        {consensus.winning_arguments?.length > 0 && (
          <div className="mt-4 bg-gray-900/50 rounded-lg p-3">
            <p className="text-xs text-gray-400 mb-2">الحجج الفائزة:</p>
            {consensus.winning_arguments.map((arg, i) => (
              <p key={i} className="text-sm text-gray-200">• {arg}</p>
            ))}
          </div>
        )}
      </div>

      {/* Agent Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {Object.entries(agents).map(([key, agent]) => {
          const config = agentConfig[key] || { icon: '🤖', name: key, color: 'gray' }
          return (
            <div key={key} className={`bg-gray-800 rounded-xl border border-gray-700 p-4`}>
              <div className="flex items-center gap-2 mb-3">
                <span className="text-2xl">{config.icon}</span>
                <div>
                  <h4 className="font-semibold text-sm">{config.name}</h4>
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    agent.position === 'LONG' ? 'bg-green-500/20 text-green-400' :
                    agent.position === 'SHORT' ? 'bg-red-500/20 text-red-400' :
                    'bg-yellow-500/20 text-yellow-400'
                  }`}>
                    {agent.position}
                  </span>
                </div>
              </div>

              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-400">القوة</span>
                  <span className="font-mono">{agent.final_score?.toFixed(1)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">الثقة</span>
                  <span className="font-mono">{agent.final_confidence}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">القناعة</span>
                  <span className={`text-xs ${
                    agent.conviction === 'strong' ? 'text-green-400' :
                    agent.conviction === 'moderate' ? 'text-yellow-400' : 'text-gray-400'
                  }`}>
                    {agent.conviction === 'strong' ? 'قوية' :
                     agent.conviction === 'moderate' ? 'متوسطة' : 'ضعيفة'}
                  </span>
                </div>
              </div>

              {agent.key_argument && (
                <div className="mt-3 bg-gray-900/50 rounded p-2">
                  <p className="text-xs text-gray-400">{agent.key_argument}</p>
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Debate Process Info */}
      <div className="bg-gray-800 rounded-xl border border-gray-700 p-4">
        <h4 className="font-semibold text-indigo-400 mb-2">عملية المناظرة</h4>
        <div className="text-sm text-gray-400 space-y-1">
          <p>• الجولة 1: عرض المواقف الأولية لكل محلل</p>
          <p>• الجولة 2: تقديم الحجج المضادة والتعديلات</p>
          <p>• الجولة 3: المواقف النهائية بعد المراجعة</p>
          <p>• النتيجة: إجماع مرجح بناءً على قوة الحجج والثقة</p>
        </div>
        <p className="text-xs text-gray-500 mt-2">
          عدد جولات المناظرة: {results.debate_rounds || 3}
        </p>
      </div>
    </div>
  )
}

export default DebatePanel
