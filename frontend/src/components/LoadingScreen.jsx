import React from 'react'

function LoadingScreen() {
  const steps = [
    'جلب البيانات من Binance...',
    'تشغيل التحليل الفني...',
    'تحليل SMC & Price Action...',
    'كشف الأنماط التوافقية...',
    'تحليل موجات إليوت...',
    'فحص On-Chain...',
    'تحليل تدفق الأوامر...',
    'فحص الارتباطات العالمية...',
    'كشف البجعة السوداء...',
    'تشغيل مجلس الخبراء...',
    'حساب إدارة المخاطر...',
  ]

  return (
    <div className="fixed inset-0 bg-gray-900/90 backdrop-blur-sm z-50 flex items-center justify-center">
      <div className="bg-gray-800 rounded-2xl border border-gray-700 p-8 max-w-md w-full mx-4">
        <div className="text-center mb-6">
          <div className="inline-block animate-spin text-4xl mb-3">⚙️</div>
          <h3 className="text-xl font-bold">جاري التحليل الشامل</h3>
          <p className="text-gray-400 text-sm mt-1">12 محرك تحليل يعمل بالتوازي</p>
        </div>

        <div className="space-y-2">
          {steps.map((step, i) => (
            <div key={i} className="flex items-center gap-2 text-sm animate-pulse" 
                 style={{ animationDelay: `${i * 0.1}s` }}>
              <div className="w-2 h-2 rounded-full bg-indigo-400 animate-ping" 
                   style={{ animationDelay: `${i * 0.2}s` }} />
              <span className="text-gray-300">{step}</span>
            </div>
          ))}
        </div>

        <div className="mt-6">
          <div className="w-full bg-gray-700 rounded-full h-2 overflow-hidden">
            <div className="h-2 bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full animate-pulse w-3/4" />
          </div>
        </div>
      </div>
    </div>
  )
}

export default LoadingScreen
