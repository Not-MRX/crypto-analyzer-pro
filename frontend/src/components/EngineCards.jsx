import React from 'react'
import SignalCard from './SignalCard'

function EngineCards({ analysisData }) {
  if (!analysisData) return null

  const engines = [
    {
      key: 'technical',
      title: 'التحليل الفني',
      icon: '📈',
      getData: () => {
        const tech = analysisData.technical?.indicators?.composite || {}
        return {
          direction: tech.direction || 'neutral',
          confidence: tech.confidence || 0,
          details: {
            'RSI': analysisData.technical?.indicators?.rsi?.value,
            'MACD': analysisData.technical?.indicators?.macd?.signal,
            'الاتجاه': analysisData.technical?.indicators?.moving_averages?.trend,
            'البولنجر': analysisData.technical?.indicators?.bollinger_bands?.signal
          }
        }
      }
    },
    {
      key: 'smc',
      title: 'SMC & Price Action',
      icon: '🏦',
      getData: () => {
        const smc = analysisData.smc?.results?.signal || {}
        return {
          direction: smc.direction || 'neutral',
          confidence: smc.confidence || 0,
          details: {
            'هيكل السوق': analysisData.smc?.results?.market_structure?.trend,
            'Order Blocks': analysisData.smc?.results?.order_blocks?.active?.length || 0,
            'FVG': analysisData.smc?.results?.fair_value_gaps?.unfilled?.length || 0,
            'CHoCH': analysisData.smc?.results?.structure_breaks?.has_choch ? 'نعم' : 'لا'
          }
        }
      }
    },
    {
      key: 'orderflow',
      title: 'تدفق الأوامر',
      icon: '📊',
      getData: () => {
        const of = analysisData.orderflow?.analysis?.signal || {}
        return {
          direction: of.direction || 'neutral',
          confidence: of.confidence || 0,
          details: {
            'Delta': analysisData.orderflow?.analysis?.delta?.delta_trend,
            'الاختلال': analysisData.orderflow?.analysis?.imbalances?.dominant,
            'POC': analysisData.orderflow?.analysis?.volume_profile?.poc,
            'الامتصاص': analysisData.orderflow?.analysis?.absorption?.recent_absorption ? 'نعم' : 'لا'
          }
        }
      }
    },
    {
      key: 'intermarket',
      title: 'الارتباط العالمي',
      icon: '🌍',
      getData: () => {
        const im = analysisData.intermarket?.analysis?.signal || {}
        return {
          direction: im.direction || 'neutral',
          confidence: im.confidence || 0,
          details: {
            'DXY': analysisData.intermarket?.analysis?.dxy?.trend,
            'S&P 500': analysisData.intermarket?.analysis?.sp500?.sentiment,
            'المخاطر': analysisData.intermarket?.analysis?.risk_environment?.overall_risk,
            'VIX': analysisData.intermarket?.analysis?.risk_environment?.vix
          }
        }
      }
    },
    {
      key: 'onchain',
      title: 'On-Chain',
      icon: '⛓️',
      getData: () => {
        const oc = analysisData.onchain?.analysis?.signal || {}
        return {
          direction: oc.direction || 'neutral',
          confidence: oc.confidence || 0,
          details: {
            'تدفقات المنصات': analysisData.onchain?.analysis?.exchange_flows?.signal,
            'الحيتان': analysisData.onchain?.analysis?.whale_activity?.signal,
            'المحتفظين': analysisData.onchain?.analysis?.holder_distribution?.signal,
            'NVT': analysisData.onchain?.analysis?.network_activity?.nvt_signal
          }
        }
      }
    },
    {
      key: 'black_swan',
      title: 'كاشف البجعة السوداء',
      icon: '🦢',
      getData: () => {
        const bs = analysisData.black_swan?.analysis?.composite_risk || {}
        const riskLevel = bs.risk_level || 'normal'
        return {
          direction: riskLevel === 'normal' ? 'bullish' : riskLevel === 'elevated' ? 'neutral' : 'bearish',
          confidence: (bs.anomaly_count || 0) * 25,
          details: {
            'مستوى الخطر': riskLevel,
            'الشذوذات': bs.anomaly_count || 0,
            'الحجم': analysisData.black_swan?.analysis?.volume_anomaly?.severity,
            'التذبذب': analysisData.black_swan?.analysis?.volatility_spike?.severity
          }
        }
      }
    }
  ]

  return (
    <div>
      <h3 className="text-lg font-semibold mb-4">ملخص المحركات</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {engines.map(engine => {
          const data = engine.getData()
          return (
            <SignalCard
              key={engine.key}
              title={engine.title}
              icon={engine.icon}
              direction={data.direction}
              confidence={data.confidence}
              details={data.details}
            />
          )
        })}
      </div>
    </div>
  )
}

export default EngineCards
