"""
Crypto Analyzer - Main Flask Application
Integrates all analysis engines and serves the API
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import os
import pandas as pd
import numpy as np
from datetime import datetime

from api.binance_client import BinanceClient
from api.coingecko_client import CoinGeckoClient
from api.cmc_client import CoinMarketCapClient
from engines.technical import TechnicalAnalysis
from engines.smc import SMCAnalysis
from engines.elliott import ElliottWaveAnalysis
from engines.harmonic import HarmonicAnalysis
from engines.time_cycles import TimeCycleAnalysis
from engines.onchain import OnChainAnalysis
from engines.orderflow import OrderFlowAnalysis
from engines.intermarket import IntermarketAnalysis
from engines.black_swan import BlackSwanDetector
from engines.mtf_confluence import MTFConfluence
from engines.risk_manager import RiskManager
from engines.multi_agent import MultiAgentDebate
from config import *

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize clients
client = BinanceClient(api_key=BINANCE_API_KEY, secret_key=BINANCE_SECRET_KEY)
coingecko = CoinGeckoClient(api_key=os.environ.get('COINGECKO_API_KEY', ''))
cmc = CoinMarketCapClient(api_key=os.environ.get('CMC_API_KEY', ''))

# Symbol to CoinGecko ID mapping
SYMBOL_TO_CG_ID = {
    'BTC': 'bitcoin', 'ETH': 'ethereum', 'BNB': 'binancecoin',
    'SOL': 'solana', 'XRP': 'ripple', 'ADA': 'cardano',
    'DOGE': 'dogecoin', 'AVAX': 'avalanche-2', 'DOT': 'polkadot',
    'LINK': 'chainlink', 'NEAR': 'near', 'APT': 'aptos',
    'SUI': 'sui', 'ARB': 'arbitrum', 'OP': 'optimism',
    'INJ': 'injective-protocol', 'TIA': 'celestia', 'FET': 'fetch-ai',
    'KAS': 'kaspa', 'RNDR': 'render-token', 'UNI': 'uniswap',
    'MATIC': 'matic-network', 'LTC': 'litecoin', 'ATOM': 'cosmos',
    'FIL': 'filecoin', 'AAVE': 'aave', 'MKR': 'maker',
    'GRT': 'the-graph', 'SAND': 'the-sandbox', 'MANA': 'decentraland',
}

def get_cg_id(symbol: str) -> str:
    """Get CoinGecko ID from symbol"""
    clean = symbol.upper().replace('USDT', '').replace('USD', '')
    return SYMBOL_TO_CG_ID.get(clean, clean.lower())


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})


@app.route('/api/symbols', methods=['GET'])
def get_symbols():
    """Get available trading symbols"""
    symbols = client.get_available_symbols()
    return jsonify({'symbols': symbols})


@app.route('/api/ticker/<symbol>', methods=['GET'])
def get_ticker(symbol):
    """Get current ticker for a symbol"""
    ticker = client.get_ticker(symbol)
    return jsonify(ticker)


@app.route('/api/klines/<symbol>', methods=['GET'])
def get_klines(symbol):
    """Get candlestick data"""
    interval = request.args.get('interval', '4h')
    limit = int(request.args.get('limit', 200))
    
    df = client.get_klines(symbol, interval, limit)
    
    candles = []
    for idx, row in df.iterrows():
        candles.append({
            'time': int(idx.timestamp()),
            'open': round(float(row['open']), 4),
            'high': round(float(row['high']), 4),
            'low': round(float(row['low']), 4),
            'close': round(float(row['close']), 4),
            'volume': round(float(row['volume']), 2)
        })
    
    return jsonify({'symbol': symbol, 'interval': interval, 'candles': candles})


@app.route('/api/analyze/<symbol>', methods=['GET'])
def full_analysis(symbol):
    """Run complete multi-engine analysis on a symbol"""
    interval = request.args.get('interval', '4h')
    
    # Fetch data for multiple timeframes
    df_main = client.get_klines(symbol, interval, 500)
    
    results = {}
    
    # 1. Technical Analysis
    try:
        ta = TechnicalAnalysis(df_main)
        results['technical'] = ta.calculate_all()
    except Exception as e:
        results['technical'] = {'error': str(e)}

    # 2. SMC Analysis
    try:
        smc = SMCAnalysis(df_main)
        results['smc'] = smc.calculate_all()
    except Exception as e:
        results['smc'] = {'error': str(e)}

    # 3. Elliott Wave
    try:
        elliott = ElliottWaveAnalysis(df_main)
        results['elliott'] = elliott.calculate_all()
    except Exception as e:
        results['elliott'] = {'error': str(e)}

    # 4. Harmonic Patterns
    try:
        harmonic = HarmonicAnalysis(df_main)
        results['harmonic'] = harmonic.calculate_all()
    except Exception as e:
        results['harmonic'] = {'error': str(e)}

    # 5. Time Cycles
    try:
        cycles = TimeCycleAnalysis(df_main)
        results['time_cycles'] = cycles.calculate_all()
    except Exception as e:
        results['time_cycles'] = {'error': str(e)}

    # 6. On-Chain
    try:
        onchain = OnChainAnalysis(symbol.replace('USDT', ''))
        results['onchain'] = onchain.calculate_all()
    except Exception as e:
        results['onchain'] = {'error': str(e)}

    # 7. Order Flow
    try:
        order_book = client.get_order_book(symbol)
        orderflow = OrderFlowAnalysis(df_main, order_book)
        results['orderflow'] = orderflow.calculate_all()
    except Exception as e:
        results['orderflow'] = {'error': str(e)}

    # 8. Intermarket
    try:
        intermarket = IntermarketAnalysis(df_main, symbol)
        results['intermarket'] = intermarket.calculate_all()
    except Exception as e:
        results['intermarket'] = {'error': str(e)}

    # 9. Black Swan Detector
    try:
        black_swan = BlackSwanDetector(df_main)
        results['black_swan'] = black_swan.calculate_all()
    except Exception as e:
        results['black_swan'] = {'error': str(e)}

    # 10. Multi-Timeframe Confluence
    try:
        mtf = MTFConfluence()
        for tf in ['1h', '4h', '1d']:
            tf_data = client.get_klines(symbol, tf, 200)
            mtf.add_timeframe(tf, tf_data)
        results['mtf'] = mtf.calculate_all()
    except Exception as e:
        results['mtf'] = {'error': str(e)}

    # 11. Multi-Agent Debate
    try:
        debate = MultiAgentDebate()
        results['debate'] = debate.run_debate(results)
    except Exception as e:
        results['debate'] = {'error': str(e)}

    # 12. Risk Management
    try:
        # Determine direction from debate consensus
        direction = 'long'
        if results.get('debate', {}).get('results', {}).get('consensus', {}).get('action') == 'SHORT':
            direction = 'short'
        
        rm = RiskManager(df_main)
        results['risk_management'] = rm.calculate_all(direction=direction)
    except Exception as e:
        results['risk_management'] = {'error': str(e)}

    # Generate final signal
    final_signal = _generate_final_signal(results)
    
    return jsonify({
        'symbol': symbol,
        'interval': interval,
        'timestamp': datetime.now().isoformat(),
        'analysis': results,
        'final_signal': final_signal
    })


@app.route('/api/quick-signal/<symbol>', methods=['GET'])
def quick_signal(symbol):
    """Get a quick trading signal without full analysis"""
    interval = request.args.get('interval', '4h')
    df = client.get_klines(symbol, interval, 200)
    
    # Quick technical check
    ta = TechnicalAnalysis(df)
    tech_result = ta.calculate_all()
    
    # Quick SMC check
    smc = SMCAnalysis(df)
    smc_result = smc.calculate_all()
    
    # Quick risk calc
    rm = RiskManager(df)
    direction = 'long' if tech_result['indicators']['composite']['direction'] == 'bullish' else 'short'
    risk_result = rm.calculate_all(direction=direction)
    
    return jsonify({
        'symbol': symbol,
        'interval': interval,
        'direction': tech_result['indicators']['composite']['direction'],
        'confidence': tech_result['indicators']['composite']['confidence'],
        'current_price': tech_result['current_price'],
        'stop_loss': risk_result['analysis']['stop_loss']['recommended'],
        'take_profit': risk_result['analysis']['take_profit']['recommended_primary'],
        'risk_reward': risk_result['analysis']['risk_reward']['ratio'],
        'key_signals': {
            'rsi': tech_result['indicators']['rsi'],
            'macd': tech_result['indicators']['macd']['signal'],
            'trend': tech_result['indicators']['moving_averages']['trend'],
            'smc_structure': smc_result['results'].get('market_structure', {}).get('trend', 'unknown')
        }
    })


@app.route('/api/orderbook/<symbol>', methods=['GET'])
def get_orderbook(symbol):
    """Get order book data"""
    order_book = client.get_order_book(symbol, limit=50)
    return jsonify(order_book)


@app.route('/api/market/global', methods=['GET'])
def get_global_market():
    """Get global crypto market data from CoinGecko + CMC"""
    cg_global = coingecko.get_global_data()
    fear_greed = cmc.get_fear_greed_index()
    
    return jsonify({
        'global': cg_global,
        'fear_greed_index': fear_greed,
        'source': 'coingecko + alternative.me'
    })


@app.route('/api/market/trending', methods=['GET'])
def get_trending():
    """Get trending coins from CoinGecko"""
    trending = coingecko.get_trending()
    return jsonify({'trending': trending})


@app.route('/api/market/top', methods=['GET'])
def get_top_coins():
    """Get top coins by market cap"""
    limit = int(request.args.get('limit', 50))
    coins = cmc.get_listings(limit=limit)
    return jsonify({'coins': coins})


@app.route('/api/coin/<coin_id>', methods=['GET'])
def get_coin_details(coin_id):
    """Get detailed coin data from CoinGecko"""
    data = coingecko.get_coin_data(coin_id)
    return jsonify(data)


@app.route('/api/coin/search', methods=['GET'])
def search_coin():
    """Search for a coin by name or symbol"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'results': []})
    results = coingecko.search_coin(query)
    return jsonify({'results': results})


@app.route('/api/analyze/coingecko/<coin_id>', methods=['GET'])
def analyze_coingecko_coin(coin_id):
    """Full analysis for any coin using CoinGecko data (not limited to Binance)"""
    days = int(request.args.get('days', 90))
    
    # Get OHLCV data from CoinGecko
    df = coingecko.get_market_chart(coin_id, days=days)
    
    if df is None or len(df) < 20:
        return jsonify({'error': f'Insufficient data for {coin_id}'}), 400
    
    results = {}
    
    # Run all analysis engines on CoinGecko data
    try:
        ta = TechnicalAnalysis(df)
        results['technical'] = ta.calculate_all()
    except Exception as e:
        results['technical'] = {'error': str(e)}

    try:
        smc = SMCAnalysis(df)
        results['smc'] = smc.calculate_all()
    except Exception as e:
        results['smc'] = {'error': str(e)}

    try:
        elliott = ElliottWaveAnalysis(df)
        results['elliott'] = elliott.calculate_all()
    except Exception as e:
        results['elliott'] = {'error': str(e)}

    try:
        harmonic = HarmonicAnalysis(df)
        results['harmonic'] = harmonic.calculate_all()
    except Exception as e:
        results['harmonic'] = {'error': str(e)}

    try:
        cycles = TimeCycleAnalysis(df)
        results['time_cycles'] = cycles.calculate_all()
    except Exception as e:
        results['time_cycles'] = {'error': str(e)}

    try:
        symbol = coin_id.split('-')[0].upper()
        onchain = OnChainAnalysis(symbol)
        results['onchain'] = onchain.calculate_all()
    except Exception as e:
        results['onchain'] = {'error': str(e)}

    try:
        orderflow = OrderFlowAnalysis(df)
        results['orderflow'] = orderflow.calculate_all()
    except Exception as e:
        results['orderflow'] = {'error': str(e)}

    try:
        intermarket = IntermarketAnalysis(df, coin_id)
        results['intermarket'] = intermarket.calculate_all()
    except Exception as e:
        results['intermarket'] = {'error': str(e)}

    try:
        black_swan = BlackSwanDetector(df)
        results['black_swan'] = black_swan.calculate_all()
    except Exception as e:
        results['black_swan'] = {'error': str(e)}

    try:
        debate = MultiAgentDebate()
        results['debate'] = debate.run_debate(results)
    except Exception as e:
        results['debate'] = {'error': str(e)}

    try:
        direction = 'long'
        if results.get('debate', {}).get('results', {}).get('consensus', {}).get('action') == 'SHORT':
            direction = 'short'
        rm = RiskManager(df)
        results['risk_management'] = rm.calculate_all(direction=direction)
    except Exception as e:
        results['risk_management'] = {'error': str(e)}

    # Get coin info
    coin_info = coingecko.get_coin_data(coin_id)
    
    final_signal = _generate_final_signal(results)
    
    return jsonify({
        'coin_id': coin_id,
        'coin_info': coin_info if not coin_info.get('error') else None,
        'data_source': 'coingecko',
        'days_analyzed': days,
        'timestamp': datetime.now().isoformat(),
        'analysis': results,
        'final_signal': final_signal
    })


def _generate_final_signal(results: dict) -> dict:
    """Generate the final composite trading signal from all analyses"""
    scores = []
    
    # Collect signals from all engines
    engine_signals = {
        'technical': results.get('technical', {}).get('indicators', {}).get('composite', {}),
        'smc': results.get('smc', {}).get('results', {}).get('signal', {}),
        'orderflow': results.get('orderflow', {}).get('analysis', {}).get('signal', {}),
        'intermarket': results.get('intermarket', {}).get('analysis', {}).get('signal', {}),
        'onchain': results.get('onchain', {}).get('analysis', {}).get('signal', {}),
    }

    for engine, signal in engine_signals.items():
        if signal and 'direction' in signal:
            direction = signal['direction']
            confidence = signal.get('confidence', 50)
            
            if direction == 'bullish':
                scores.append(confidence / 100)
            elif direction == 'bearish':
                scores.append(-confidence / 100)
            else:
                scores.append(0)

    # Debate consensus (higher weight)
    debate = results.get('debate', {}).get('results', {}).get('consensus', {})
    if debate:
        debate_score = debate.get('score', 0)
        scores.append(debate_score * 1.5)  # Extra weight for debate

    # MTF confluence (higher weight)
    mtf = results.get('mtf', {}).get('analysis', {}).get('signal', {})
    if mtf and mtf.get('actionable'):
        mtf_score = mtf.get('score', 0)
        scores.append(mtf_score * 1.5)

    # Calculate final score
    if scores:
        final_score = np.mean(scores)
    else:
        final_score = 0

    # Black swan override
    black_swan = results.get('black_swan', {}).get('analysis', {}).get('composite_risk', {})
    if black_swan.get('risk_level') in ['critical', 'black_swan']:
        return {
            'action': 'EXIT_ALL',
            'direction': 'neutral',
            'confidence': 95,
            'score': 0,
            'warning': black_swan.get('alert_message', 'High risk detected'),
            'recommendation': 'Close all positions - extreme market risk detected'
        }

    # Generate final recommendation
    if final_score > 0.3:
        action = 'BUY'
        direction = 'bullish'
    elif final_score < -0.3:
        action = 'SELL'
        direction = 'bearish'
    elif abs(final_score) > 0.1:
        action = 'WATCH'
        direction = 'bullish' if final_score > 0 else 'bearish'
    else:
        action = 'NEUTRAL'
        direction = 'neutral'

    confidence = min(95, abs(final_score) * 100)

    # Risk management details
    risk = results.get('risk_management', {}).get('analysis', {})
    
    return {
        'action': action,
        'direction': direction,
        'confidence': round(confidence, 1),
        'score': round(final_score, 3),
        'stop_loss': risk.get('stop_loss', {}).get('recommended'),
        'take_profit': risk.get('take_profit', {}).get('recommended_primary'),
        'risk_reward': risk.get('risk_reward', {}).get('ratio'),
        'position_size': risk.get('position_sizing', {}).get('position_size'),
        'trade_quality': risk.get('trade_quality', {}).get('grade'),
        'engines_agreeing': sum(1 for s in scores if (s > 0.1 if final_score > 0 else s < -0.1)),
        'total_engines': len(scores)
    }


# WebSocket for real-time updates
@socketio.on('subscribe')
def handle_subscribe(data):
    """Subscribe to real-time updates for a symbol"""
    symbol = data.get('symbol', 'BTCUSDT')
    emit('subscribed', {'symbol': symbol, 'status': 'connected'})


@socketio.on('request_analysis')
def handle_analysis_request(data):
    """Handle real-time analysis request via WebSocket"""
    symbol = data.get('symbol', 'BTCUSDT')
    interval = data.get('interval', '4h')
    
    # Perform quick analysis
    df = client.get_klines(symbol, interval, 200)
    ta = TechnicalAnalysis(df)
    result = ta.calculate_all()
    
    emit('analysis_update', {
        'symbol': symbol,
        'data': result,
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    print("🚀 Crypto Analyzer API starting...")
    print("📊 Available endpoints:")
    print("   GET /api/health - Health check")
    print("   GET /api/symbols - Available symbols")
    print("   GET /api/ticker/<symbol> - Current price")
    print("   GET /api/klines/<symbol> - Candlestick data")
    print("   GET /api/analyze/<symbol> - Full analysis")
    print("   GET /api/quick-signal/<symbol> - Quick signal")
    print("   GET /api/orderbook/<symbol> - Order book")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
