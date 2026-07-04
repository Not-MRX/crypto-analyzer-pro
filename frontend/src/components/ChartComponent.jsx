import React, { useEffect, useRef } from 'react'
import { createChart } from 'lightweight-charts'

function ChartComponent({ candles, signal, symbol }) {
  const chartContainerRef = useRef(null)
  const chartRef = useRef(null)

  useEffect(() => {
    if (!chartContainerRef.current || !candles || candles.length === 0) return

    // Cleanup previous chart
    if (chartRef.current) {
      chartRef.current.remove()
      chartRef.current = null
    }

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: 'solid', color: '#1e293b' },
        textColor: '#94a3b8',
      },
      grid: {
        vertLines: { color: '#334155' },
        horzLines: { color: '#334155' },
      },
      width: chartContainerRef.current.clientWidth,
      height: 450,
      crosshair: {
        mode: 0,
      },
      rightPriceScale: {
        borderColor: '#475569',
      },
      timeScale: {
        borderColor: '#475569',
        timeVisible: true,
      },
    })

    chartRef.current = chart

    // Add candlestick series
    const candleSeries = chart.addCandlestickSeries({
      upColor: '#10b981',
      downColor: '#ef4444',
      borderUpColor: '#10b981',
      borderDownColor: '#ef4444',
      wickUpColor: '#10b981',
      wickDownColor: '#ef4444',
    })

    candleSeries.setData(candles)

    // Add volume
    const volumeSeries = chart.addHistogramSeries({
      color: '#6366f1',
      priceFormat: { type: 'volume' },
      priceScaleId: '',
    })

    const volumeData = candles.map(c => ({
      time: c.time,
      value: c.volume,
      color: c.close > c.open ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)'
    }))
    volumeSeries.setData(volumeData)

    // Add signal lines if available
    if (signal && signal.stop_loss && signal.take_profit) {
      const lastCandle = candles[candles.length - 1]
      
      // Entry line
      candleSeries.createPriceLine({
        price: lastCandle.close,
        color: '#6366f1',
        lineWidth: 2,
        lineStyle: 0,
        axisLabelVisible: true,
        title: 'Entry',
      })

      // Stop Loss line
      candleSeries.createPriceLine({
        price: signal.stop_loss,
        color: '#ef4444',
        lineWidth: 1,
        lineStyle: 2,
        axisLabelVisible: true,
        title: 'SL',
      })

      // Take Profit line
      candleSeries.createPriceLine({
        price: signal.take_profit,
        color: '#10b981',
        lineWidth: 1,
        lineStyle: 2,
        axisLabelVisible: true,
        title: 'TP',
      })
    }

    // Fit content
    chart.timeScale().fitContent()

    // Handle resize
    const handleResize = () => {
      if (chartContainerRef.current) {
        chart.applyOptions({ width: chartContainerRef.current.clientWidth })
      }
    }
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      if (chartRef.current) {
        chartRef.current.remove()
        chartRef.current = null
      }
    }
  }, [candles, signal])

  return (
    <div className="relative">
      <div ref={chartContainerRef} className="w-full rounded-lg overflow-hidden" />
      {(!candles || candles.length === 0) && (
        <div className="absolute inset-0 flex items-center justify-center bg-gray-800 rounded-lg">
          <p className="text-gray-400">لا توجد بيانات للعرض</p>
        </div>
      )}
    </div>
  )
}

export default ChartComponent
