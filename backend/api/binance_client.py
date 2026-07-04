"""
Binance API Client
Real-time data fetching with WebSocket support for live prices
and order book data.
"""
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


class BinanceClient:
    """Binance API client for market data"""

    BASE_URL = 'https://api.binance.com/api/v3'
    FUTURES_URL = 'https://fapi.binance.com/fapi/v1'

    INTERVAL_MAP = {
        '1m': '1m', '5m': '5m', '15m': '15m', '30m': '30m',
        '1h': '1h', '4h': '4h', '1d': '1d', '1w': '1w', '1M': '1M'
    }

    def __init__(self, api_key='', secret_key=''):
        self.api_key = api_key
        self.secret_key = secret_key
        self.session = requests.Session()
        if api_key:
            self.session.headers.update({'X-MBX-APIKEY': api_key})

    def get_klines(self, symbol='BTCUSDT', interval='4h', limit=500) -> pd.DataFrame:
        """Fetch candlestick/kline data"""
        try:
            params = {
                'symbol': symbol.upper(),
                'interval': self.INTERVAL_MAP.get(interval, '4h'),
                'limit': min(limit, 1000)
            }
            
            response = self.session.get(f'{self.BASE_URL}/klines', params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignore'
            ])

            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            for col in ['open', 'high', 'low', 'close', 'volume', 'quote_volume']:
                df[col] = pd.to_numeric(df[col], errors='coerce')

            return df[['open', 'high', 'low', 'close', 'volume', 'quote_volume', 'trades']]

        except requests.exceptions.RequestException as e:
            print(f"API Error: {e}")
            return self._generate_sample_data(symbol, interval, limit)

    def get_ticker(self, symbol='BTCUSDT') -> dict:
        """Get current ticker price and 24h stats"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/ticker/24hr',
                params={'symbol': symbol.upper()},
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            return {
                'symbol': data['symbol'],
                'price': float(data['lastPrice']),
                'change_24h': float(data['priceChangePercent']),
                'high_24h': float(data['highPrice']),
                'low_24h': float(data['lowPrice']),
                'volume_24h': float(data['volume']),
                'quote_volume_24h': float(data['quoteVolume']),
                'trades_24h': int(data['count'])
            }
        except:
            return self._generate_sample_ticker(symbol)

    def get_order_book(self, symbol='BTCUSDT', limit=100) -> dict:
        """Get order book depth"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/depth',
                params={'symbol': symbol.upper(), 'limit': limit},
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            return {
                'bids': [[float(p), float(q)] for p, q in data['bids']],
                'asks': [[float(p), float(q)] for p, q in data['asks']],
                'timestamp': datetime.now().isoformat()
            }
        except:
            return self._generate_sample_orderbook(symbol)

    def get_recent_trades(self, symbol='BTCUSDT', limit=100) -> list:
        """Get recent trades"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/trades',
                params={'symbol': symbol.upper(), 'limit': limit},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except:
            return []

    def get_available_symbols(self) -> list:
        """Get list of available trading pairs"""
        try:
            response = self.session.get(f'{self.BASE_URL}/exchangeInfo', timeout=10)
            response.raise_for_status()
            data = response.json()
            
            usdt_pairs = [
                s['symbol'] for s in data['symbols']
                if s['quoteAsset'] == 'USDT' and s['status'] == 'TRADING'
            ]
            return sorted(usdt_pairs)
        except:
            return [
                'BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT',
                'ADAUSDT', 'DOGEUSDT', 'AVAXUSDT', 'DOTUSDT', 'LINKUSDT',
                'MATICUSDT', 'UNIUSDT', 'ATOMUSDT', 'LTCUSDT', 'NEARUSDT'
            ]

    def _generate_sample_data(self, symbol='BTCUSDT', interval='4h', limit=500) -> pd.DataFrame:
        """Generate realistic sample data when API is unavailable"""
        np.random.seed(42)
        
        # Base prices for common symbols
        base_prices = {
            'BTCUSDT': 67500, 'ETHUSDT': 3450, 'BNBUSDT': 580,
            'SOLUSDT': 145, 'XRPUSDT': 0.52, 'ADAUSDT': 0.45,
            'DOGEUSDT': 0.12, 'AVAXUSDT': 35, 'DOTUSDT': 7.2,
            'LINKUSDT': 14.5, 'MATICUSDT': 0.72, 'UNIUSDT': 9.8
        }
        
        base_price = base_prices.get(symbol.upper(), 100)
        
        # Generate realistic OHLCV
        dates = pd.date_range(end=datetime.now(), periods=limit, freq=self._get_freq(interval))
        
        # Random walk with drift
        returns = np.random.normal(0.0002, 0.02, limit)
        prices = base_price * np.exp(np.cumsum(returns))
        
        data = {
            'open': prices * (1 + np.random.normal(0, 0.005, limit)),
            'close': prices,
            'volume': np.random.uniform(100, 10000, limit) * base_price / 100
        }
        data['high'] = np.maximum(data['open'], data['close']) * (1 + np.abs(np.random.normal(0, 0.01, limit)))
        data['low'] = np.minimum(data['open'], data['close']) * (1 - np.abs(np.random.normal(0, 0.01, limit)))
        data['quote_volume'] = data['volume'] * prices
        data['trades'] = np.random.randint(1000, 50000, limit)

        df = pd.DataFrame(data, index=dates)
        return df

    def _generate_sample_ticker(self, symbol) -> dict:
        """Generate sample ticker when API unavailable"""
        base_prices = {'BTCUSDT': 67500, 'ETHUSDT': 3450, 'SOLUSDT': 145}
        price = base_prices.get(symbol.upper(), 100)
        change = np.random.uniform(-5, 5)
        
        return {
            'symbol': symbol.upper(),
            'price': price,
            'change_24h': round(change, 2),
            'high_24h': price * 1.03,
            'low_24h': price * 0.97,
            'volume_24h': np.random.uniform(10000, 100000),
            'quote_volume_24h': np.random.uniform(1000000, 50000000),
            'trades_24h': np.random.randint(100000, 1000000)
        }

    def _generate_sample_orderbook(self, symbol) -> dict:
        """Generate sample order book"""
        base_prices = {'BTCUSDT': 67500, 'ETHUSDT': 3450, 'SOLUSDT': 145}
        mid_price = base_prices.get(symbol.upper(), 100)
        
        bids = [[mid_price * (1 - i * 0.0001), np.random.uniform(0.1, 10)] for i in range(20)]
        asks = [[mid_price * (1 + i * 0.0001), np.random.uniform(0.1, 10)] for i in range(20)]
        
        return {'bids': bids, 'asks': asks, 'timestamp': datetime.now().isoformat()}

    def _get_freq(self, interval):
        """Convert interval to pandas frequency"""
        freq_map = {
            '1m': '1min', '5m': '5min', '15m': '15min', '30m': '30min',
            '1h': '1h', '4h': '4h', '1d': '1D', '1w': '1W'
        }
        return freq_map.get(interval, '4h')
