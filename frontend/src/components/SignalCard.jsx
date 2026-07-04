import React from 'react'

function SignalCard({ title, direction, confidence, details, icon }) {
  const getDirectionStyles = () => {
    switch (direction) {
      case 'bullish': return 'border-green-500/30 bg-green-500/5'
      case 'bearish': return 'border-red-500/30 bg-red-500/5'
      default: return 'border-yellow-500/30 bg-yellow-500/5'
    }
  }

  const getDirectionLabel = () => {
    switch (direction) {
      case 'bullish': return 'صعودي'
      case 'bearish': return 'هبوطي'
      default: return 'محايد'
    }
  }

  const getDirectionColor = () => {
    switch (direction) {
      case 'bullish': return 'text-green-400'
      case 'bearish': return 'text-red-400'
      default: return 'text-yellow-400'
    }
  }

  return (
    <div className={`rounded-xl border p-4 ${getDirectionStyles()} transition-all hover:scale-[1.01]`}>
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-xl">{icon}</span>
          <h3 className="font-semibold text-sm text-gray-200">{title}</h3>
        </div>
        <span className={`text-xs font-bold px-2 py-1 rounded-full ${
          direction === 'bullish' ? 'bg-green-500/20 text-green-400' :
          direction === 'bearish' ? 'bg-red-500/20 text-red-400' :
          'bg-yellow-500/20 text-yellow-400'
        }`}>
          {getDirectionLabel()}
        </span>
      </div>

      {confidence !== undefined && (
        <div className="mb-3">
          <div className="flex justify-between text-xs text-gray-400 mb-1">
            <span>الثقة</span>
            <span>{confidence.toFixed(0)}%</span>
          </div>
          <div className="w-full bg-gray-700 rounded-full h-1.5">
            <div 
              className={`h-1.5 rounded-full ${
                direction === 'bullish' ? 'bg-green-500' :
                direction === 'bearish' ? 'bg-red-500' : 'bg-yellow-500'
              }`}
              style={{ width: `${Math.min(confidence, 100)}%` }}
            />
          </div>
        </div>
      )}

      {details && (
        <div className="space-y-1">
          {Object.entries(details).slice(0, 4).map(([key, value]) => (
            <div key={key} className="flex justify-between text-xs">
              <span className="text-gray-400">{key}</span>
              <span className="text-gray-200 font-mono">{
                typeof value === 'number' ? value.toFixed(2) : String(value)
              }</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default SignalCard
