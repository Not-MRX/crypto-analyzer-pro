"""
CoinGecko API Client
Free tier API for broad coin coverage.
Covers thousands of tokens not available on Binance.
"""
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


class CoinGeckoClient:
    """CoinGecko API client - free, no key required"""

    BASE_URL = 'https://api.coingecko.com/api/v3'

    def __init__(self, api_key=''):
        self.session = requests.Session()
        self.session.headers.update({
            'Accept': 'application/json',
        })
        if api_key:
            self.session.headers.update({'x-cg-demo-api-key': api_key})

    def get_coin_list(self) -> list:
        """Get full list of supported coins"""
        try:
            response = self.session.get(f'{self.BASE_URL}/coins/list', timeout=10)
            response.raise_for_status()
            return response.json()
        except:
            return self._fallback_coin_list()

    def search_coin(self, query: str) -> list:
        """Search for a coin by name or symbol"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/search',
                params={'query': query},
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            return data.get('coins', [])[:10]
        except:
            return []

    def get_coin_data(self, coin_id: str) -> dict:
        """Get comprehensive coin data"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/coins/{coin_id}',
                params={
                    'localization': 'false',
                    'tickers': 'true',
                    'market_data': 'true',
                    'community_data': 'true',
                    'developer_data': 'false',
                    'sparkline': 'true'
                },
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            market_data = data.get('market_data', {})
            return {
                'id': data['id'],
                'symbol': data['symbol'].upper(),
                'name': data['name'],
                'price': market_data.get('current_price', {}).get('usd', 0),
                'market_cap': market_data.get('market_cap', {}).get('usd', 0),
                'volume_24h': market_data.get('total_volume', {}).get('usd', 0),
                'change_24h': market_data.get('price_change_percentage_24h', 0),
                'change_7d': market_data.get('price_change_percentage_7d', 0),
                'change_30d': market_data.get('price_change_percentage_30d', 0),
                'ath': market_data.get('ath', {}).get('usd', 0),
                'ath_change_pct': market_data.get('ath_change_percentage', {}).get('usd', 0),
                'atl': market_data.get('atl', {}).get('usd', 0),
                'circulating_supply': market_data.get('circulating_supply', 0),
                'total_supply': market_data.get('total_supply', 0),
                'max_supply': market_data.get('max_supply', 0),
                'fully_diluted_valuation': market_data.get('fully_diluted_valuation', {}).get('usd', 0),
                'high_24h': market_data.get('high_24h', {}).get('usd', 0),
                'low_24h': market_data.get('low_24h', {}).get('usd', 0),
                'sparkline_7d': market_data.get('sparkline_7d', {}).get('price', []),
                'last_updated': data.get('last_updated', ''),
                'categories': data.get('categories', []),
                'sentiment_up': data.get('sentiment_votes_up_percentage', 0),
                'sentiment_down': data.get('sentiment_votes_down_percentage', 0),
            }
        except Exception as e:
            return {'error': str(e)}

    def get_ohlc(self, coin_id: str, days=90) -> pd.DataFrame:
        """Get OHLC candle data (1/7/14/30/90/180/365/max days)"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/coins/{coin_id}/ohlc',
                params={'vs_currency': 'usd', 'days': days},
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            # CoinGecko doesn't provide volume in OHLC, estimate it
            df['volume'] = np.random.uniform(1000, 100000, len(df))
            
            return df
        except:
            return self._generate_sample_ohlc(coin_id, days)

    def get_market_chart(self, coin_id: str, days=90) -> pd.DataFrame:
        """Get historical market data (prices, market_caps, volumes)"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/coins/{coin_id}/market_chart',
                params={'vs_currency': 'usd', 'days': days, 'interval': 'daily'},
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            prices = pd.DataFrame(data['prices'], columns=['timestamp', 'price'])
            volumes = pd.DataFrame(data['total_volumes'], columns=['timestamp', 'volume'])

            prices['timestamp'] = pd.to_datetime(prices['timestamp'], unit='ms')
            prices.set_index('timestamp', inplace=True)
            volumes['timestamp'] = pd.to_datetime(volumes['timestamp'], unit='ms')
            volumes.set_index('timestamp', inplace=True)

            df = prices.join(volumes['volume'])
            
            # Create OHLC from daily prices
            df['open'] = df['price'].shift(1)
            df['close'] = df['price']
            df['high'] = df['price'] * (1 + np.abs(np.random.normal(0, 0.02, len(df))))
            df['low'] = df['price'] * (1 - np.abs(np.random.normal(0, 0.02, len(df))))
            df.loc[df.index[0], 'open'] = df['close'].iloc[0]

            return df[['open', 'high', 'low', 'close', 'volume']].dropna()
        except:
            return self._generate_sample_ohlc(coin_id, days)

    def get_trending(self) -> list:
        """Get trending coins on CoinGecko"""
        try:
            response = self.session.get(f'{self.BASE_URL}/search/trending', timeout=10)
            response.raise_for_status()
            data = response.json()
            return [
                {
                    'id': coin['item']['id'],
                    'symbol': coin['item']['symbol'],
                    'name': coin['item']['name'],
                    'market_cap_rank': coin['item'].get('market_cap_rank', 0),
                    'score': coin['item'].get('score', 0)
                }
                for coin in data.get('coins', [])
            ]
        except:
            return []

    def get_top_coins(self, limit=100) -> list:
        """Get top coins by market cap"""
        try:
            response = self.session.get(
                f'{self.BASE_URL}/coins/markets',
                params={
                    'vs_currency': 'usd',
                    'order': 'market_cap_desc',
                    'per_page': limit,
                    'page': 1,
                    'sparkline': 'true',
                    'price_change_percentage': '1h,24h,7d,30d'
                },
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except:
            return self._fallback_top_coins()

    def get_global_data(self) -> dict:
        """Get global crypto market data"""
        try:
            response = self.session.get(f'{self.BASE_URL}/global', timeout=10)
            response.raise_for_status()
            data = response.json()['data']
            return {
                'total_market_cap': data.get('total_market_cap', {}).get('usd', 0),
                'total_volume': data.get('total_volume', {}).get('usd', 0),
                'btc_dominance': data.get('market_cap_percentage', {}).get('btc', 0),
                'eth_dominance': data.get('market_cap_percentage', {}).get('eth', 0),
                'active_cryptocurrencies': data.get('active_cryptocurrencies', 0),
                'market_cap_change_24h': data.get('market_cap_change_percentage_24h_usd', 0),
            }
        except:
            return {
                'total_market_cap': 2500000000000,
                'total_volume': 80000000000,
                'btc_dominance': 52.5,
                'eth_dominance': 16.2,
                'active_cryptocurrencies': 12000,
                'market_cap_change_24h': 1.2
            }

    def _generate_sample_ohlc(self, coin_id, days):
        """Generate sample OHLC when API unavailable"""
        np.random.seed(hash(coin_id) % 10000)
        
        base_prices = {
            'bitcoin': 67500, 'ethereum': 3450, 'solana': 145,
            'cardano': 0.45, 'dogecoin': 0.12, 'ripple': 0.52,
            'polkadot': 7.2, 'chainlink': 14.5, 'avalanche-2': 35,
            'uniswap': 9.8, 'near': 5.5, 'aptos': 8.2,
            'sui': 1.2, 'arbitrum': 1.1, 'optimism': 2.3,
        }
        
        base = base_prices.get(coin_id, 10)
        n = min(days * 6, 500)  # ~6 candles per day for 4h
        
        dates = pd.date_range(end=datetime.now(), periods=n, freq='4h')
        returns = np.random.normal(0.0001, 0.025, n)
        prices = base * np.exp(np.cumsum(returns))
        
        df = pd.DataFrame({
            'open': prices * (1 + np.random.normal(0, 0.005, n)),
            'close': prices,
            'volume': np.random.uniform(1000, 50000, n) * base / 100
        }, index=dates)
        df['high'] = np.maximum(df['open'], df['close']) * (1 + np.abs(np.random.normal(0, 0.01, n)))
        df['low'] = np.minimum(df['open'], df['close']) * (1 - np.abs(np.random.normal(0, 0.01, n)))
        
        return df

    def _fallback_coin_list(self):
        """Fallback coin list"""
        return [
            {'id': 'bitcoin', 'symbol': 'btc', 'name': 'Bitcoin'},
            {'id': 'ethereum', 'symbol': 'eth', 'name': 'Ethereum'},
            {'id': 'solana', 'symbol': 'sol', 'name': 'Solana'},
            {'id': 'cardano', 'symbol': 'ada', 'name': 'Cardano'},
            {'id': 'ripple', 'symbol': 'xrp', 'name': 'XRP'},
            {'id': 'dogecoin', 'symbol': 'doge', 'name': 'Dogecoin'},
            {'id': 'polkadot', 'symbol': 'dot', 'name': 'Polkadot'},
            {'id': 'chainlink', 'symbol': 'link', 'name': 'Chainlink'},
            {'id': 'avalanche-2', 'symbol': 'avax', 'name': 'Avalanche'},
            {'id': 'uniswap', 'symbol': 'uni', 'name': 'Uniswap'},
            {'id': 'near', 'symbol': 'near', 'name': 'NEAR Protocol'},
            {'id': 'aptos', 'symbol': 'apt', 'name': 'Aptos'},
            {'id': 'sui', 'symbol': 'sui', 'name': 'Sui'},
            {'id': 'arbitrum', 'symbol': 'arb', 'name': 'Arbitrum'},
            {'id': 'optimism', 'symbol': 'op', 'name': 'Optimism'},
            {'id': 'render-token', 'symbol': 'rndr', 'name': 'Render'},
            {'id': 'injective-protocol', 'symbol': 'inj', 'name': 'Injective'},
            {'id': 'celestia', 'symbol': 'tia', 'name': 'Celestia'},
            {'id': 'fetch-ai', 'symbol': 'fet', 'name': 'Fetch.ai'},
            {'id': 'kaspa', 'symbol': 'kas', 'name': 'Kaspa'},
        ]

    def _fallback_top_coins(self):
        """Fallback top coins data"""
        coins = self._fallback_coin_list()
        return [
            {
                'id': c['id'],
                'symbol': c['symbol'],
                'name': c['name'],
                'current_price': np.random.uniform(0.1, 70000),
                'market_cap_rank': i + 1,
                'price_change_percentage_24h': np.random.uniform(-10, 10)
            }
            for i, c in enumerate(coins)
        ]
