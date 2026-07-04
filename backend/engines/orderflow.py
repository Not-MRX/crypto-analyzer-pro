"""
Order Flow Analysis Engine
Monitors: Order book imbalances, liquidity walls, buy/sell pressure,
large orders, and real-time market microstructure.
"""
import numpy as np
import pandas as pd
from datetime import datetime


class OrderFlowAnalysis:
    """Order flow and market microstructure analysis"""

    def __init__(self, df: pd.DataFrame, order_book=None):
        self.df = df.copy()
        self.order_book = order_book  # {'bids': [...], 'asks': [...]}
        self.results = {}

    def calculate_all(self) -> dict:
        """Run complete order flow analysis"""
        self._analyze_volume_profile()
        self._detect_imbalances()
        self._find_liquidity_walls()
        self._calculate_delta()
        self._analyze_absorption()
        self._generate_signal()
        return self.get_summary()

    def _analyze_volume_profile(self):
        """Create volume profile to find high-volume nodes"""
        prices = self.df['close'].values
        volumes = self.df['volume'].values
        
        # Create price bins
        price_min = float(self.df['low'].min())
        price_max = float(self.df['high'].max())
        n_bins = 50
        
        bins = np.linspace(price_min, price_max, n_bins + 1)
        volume_at_price = np.zeros(n_bins)
        
        for i in range(len(self.df)):
            # Distribute volume across the candle range
            candle_low = self.df['low'].iloc[i]
            candle_high = self.df['high'].iloc[i]
            candle_vol = self.df['volume'].iloc[i]
            
            for j in range(n_bins):
                if bins[j] >= candle_low and bins[j+1] <= candle_high:
                    volume_at_price[j] += candle_vol / max(1, int((candle_high - candle_low) / (price_max - price_min) * n_bins))

        # Find Point of Control (POC) - highest volume price level
        poc_idx = np.argmax(volume_at_price)
        poc_price = (bins[poc_idx] + bins[poc_idx + 1]) / 2
        
        # Value Area (70% of volume)
        total_vol = volume_at_price.sum()
        sorted_indices = np.argsort(volume_at_price)[::-1]
        cumulative = 0
        va_indices = []
        for idx in sorted_indices:
            cumulative += volume_at_price[idx]
            va_indices.append(idx)
            if cumulative >= total_vol * 0.7:
                break

        va_high = bins[max(va_indices) + 1]
        va_low = bins[min(va_indices)]

        # High Volume Nodes (HVN)
        hvn_threshold = np.percentile(volume_at_price, 80)
        hvn_levels = []
        for i in range(n_bins):
            if volume_at_price[i] >= hvn_threshold:
                hvn_levels.append(round((bins[i] + bins[i+1]) / 2, 4))

        # Low Volume Nodes (LVN) - potential breakout zones
        lvn_threshold = np.percentile(volume_at_price[volume_at_price > 0], 20)
        lvn_levels = []
        for i in range(n_bins):
            if 0 < volume_at_price[i] <= lvn_threshold:
                lvn_levels.append(round((bins[i] + bins[i+1]) / 2, 4))

        self.results['volume_profile'] = {
            'poc': round(float(poc_price), 4),
            'value_area_high': round(float(va_high), 4),
            'value_area_low': round(float(va_low), 4),
            'hvn_levels': hvn_levels[-5:],
            'lvn_levels': lvn_levels[-5:],
            'current_vs_poc': 'above' if self.df['close'].iloc[-1] > poc_price else 'below'
        }

    def _detect_imbalances(self):
        """Detect buy/sell imbalances from candle structure"""
        n = len(self.df)
        imbalances = []

        for i in range(1, n):
            # Buying imbalance: strong buying pressure
            body = abs(self.df['close'].iloc[i] - self.df['open'].iloc[i])
            range_size = self.df['high'].iloc[i] - self.df['low'].iloc[i]
            
            if range_size == 0:
                continue
                
            body_ratio = body / range_size
            is_bullish = self.df['close'].iloc[i] > self.df['open'].iloc[i]
            
            # Volume comparison
            avg_vol = self.df['volume'].iloc[max(0, i-20):i].mean()
            vol_ratio = self.df['volume'].iloc[i] / avg_vol if avg_vol > 0 else 1

            # Strong imbalance detection
            if body_ratio > 0.7 and vol_ratio > 1.5:
                imbalances.append({
                    'index': i,
                    'type': 'buying' if is_bullish else 'selling',
                    'price': float(self.df['close'].iloc[i]),
                    'volume_ratio': round(vol_ratio, 2),
                    'body_ratio': round(body_ratio, 2),
                    'strength': round(body_ratio * vol_ratio, 2)
                })

        # Recent imbalances
        recent = imbalances[-10:]
        buying_pressure = sum(1 for i in recent if i['type'] == 'buying')
        selling_pressure = sum(1 for i in recent if i['type'] == 'selling')

        self.results['imbalances'] = {
            'recent': recent[-5:],
            'buying_pressure': buying_pressure,
            'selling_pressure': selling_pressure,
            'dominant': 'buyers' if buying_pressure > selling_pressure else 'sellers' if selling_pressure > buying_pressure else 'balanced',
            'ratio': round(buying_pressure / max(selling_pressure, 1), 2)
        }

    def _find_liquidity_walls(self):
        """Find liquidity walls from order book data"""
        if not self.order_book:
            # Estimate from price action
            current_price = float(self.df['close'].iloc[-1])
            recent_highs = self.df['high'].tail(50).values
            recent_lows = self.df['low'].tail(50).values
            
            # Cluster detection for resistance/support
            resistance_clusters = self._find_clusters(recent_highs, tolerance=0.002)
            support_clusters = self._find_clusters(recent_lows, tolerance=0.002)
            
            self.results['liquidity_walls'] = {
                'estimated_resistance': [round(float(r), 4) for r in resistance_clusters[:3]],
                'estimated_support': [round(float(s), 4) for s in support_clusters[:3]],
                'note': 'Estimated from price action (no live order book)',
                'source': 'price_action'
            }
        else:
            bids = self.order_book.get('bids', [])
            asks = self.order_book.get('asks', [])
            
            # Find large bid walls
            bid_walls = sorted(bids, key=lambda x: x[1], reverse=True)[:5]
            ask_walls = sorted(asks, key=lambda x: x[1], reverse=True)[:5]
            
            self.results['liquidity_walls'] = {
                'bid_walls': [{'price': b[0], 'quantity': b[1]} for b in bid_walls],
                'ask_walls': [{'price': a[0], 'quantity': a[1]} for a in ask_walls],
                'source': 'order_book'
            }

    def _find_clusters(self, values, tolerance=0.002):
        """Find price clusters"""
        if len(values) == 0:
            return []
        
        sorted_vals = np.sort(values)
        clusters = []
        current_cluster = [sorted_vals[0]]
        
        for i in range(1, len(sorted_vals)):
            if abs(sorted_vals[i] - sorted_vals[i-1]) / sorted_vals[i-1] < tolerance:
                current_cluster.append(sorted_vals[i])
            else:
                if len(current_cluster) >= 3:
                    clusters.append(np.mean(current_cluster))
                current_cluster = [sorted_vals[i]]
        
        if len(current_cluster) >= 3:
            clusters.append(np.mean(current_cluster))
        
        return sorted(clusters, reverse=True)

    def _calculate_delta(self):
        """Calculate cumulative volume delta (buy vs sell volume)"""
        n = len(self.df)
        deltas = []

        for i in range(n):
            # Approximate delta from candle structure
            body = self.df['close'].iloc[i] - self.df['open'].iloc[i]
            range_size = self.df['high'].iloc[i] - self.df['low'].iloc[i]
            volume = self.df['volume'].iloc[i]

            if range_size > 0:
                # Proportion of volume that was buying
                buy_pct = (self.df['close'].iloc[i] - self.df['low'].iloc[i]) / range_size
                buy_vol = volume * buy_pct
                sell_vol = volume * (1 - buy_pct)
                delta = buy_vol - sell_vol
            else:
                delta = 0

            deltas.append(delta)

        delta_series = pd.Series(deltas)
        cumulative_delta = delta_series.cumsum()

        # Delta divergence
        price_up = self.df['close'].iloc[-1] > self.df['close'].iloc[-10]
        delta_up = cumulative_delta.iloc[-1] > cumulative_delta.iloc[-10]

        divergence = 'none'
        if price_up and not delta_up:
            divergence = 'bearish_divergence'
        elif not price_up and delta_up:
            divergence = 'bullish_divergence'

        self.results['delta'] = {
            'current_delta': round(float(deltas[-1]), 2),
            'cumulative_delta_10': round(float(delta_series.tail(10).sum()), 2),
            'delta_trend': 'positive' if delta_series.tail(5).mean() > 0 else 'negative',
            'divergence': divergence,
            'signal': 'bullish' if divergence == 'bullish_divergence' else 'bearish' if divergence == 'bearish_divergence' else 'neutral'
        }

    def _analyze_absorption(self):
        """Detect absorption patterns (large volume with small price movement)"""
        n = len(self.df)
        absorption_events = []

        for i in range(5, n):
            volume = self.df['volume'].iloc[i]
            avg_vol = self.df['volume'].iloc[i-5:i].mean()
            price_change = abs(self.df['close'].iloc[i] - self.df['open'].iloc[i])
            avg_range = (self.df['high'].iloc[i-5:i] - self.df['low'].iloc[i-5:i]).mean()

            # High volume + small range = absorption
            if avg_vol > 0 and avg_range > 0:
                vol_ratio = volume / avg_vol
                range_ratio = price_change / avg_range

                if vol_ratio > 2.0 and range_ratio < 0.3:
                    absorption_events.append({
                        'index': i,
                        'price': float(self.df['close'].iloc[i]),
                        'volume_ratio': round(vol_ratio, 2),
                        'range_compression': round(range_ratio, 2),
                        'type': 'bullish_absorption' if self.df['close'].iloc[i] > self.df['close'].iloc[i-1] else 'bearish_absorption'
                    })

        self.results['absorption'] = {
            'events': absorption_events[-5:],
            'recent_absorption': len([e for e in absorption_events if e['index'] > n - 10]) > 0,
            'implication': 'Potential reversal' if absorption_events else 'No absorption detected'
        }

    def _generate_signal(self):
        """Generate composite order flow signal"""
        score = 0
        reasons = []

        # Volume profile position
        if self.results['volume_profile']['current_vs_poc'] == 'above':
            score += 1
            reasons.append('Price above POC')
        else:
            score -= 1
            reasons.append('Price below POC')

        # Imbalance direction
        if self.results['imbalances']['dominant'] == 'buyers':
            score += 2
            reasons.append('Buying imbalance dominant')
        elif self.results['imbalances']['dominant'] == 'sellers':
            score -= 2
            reasons.append('Selling imbalance dominant')

        # Delta
        if self.results['delta']['signal'] == 'bullish':
            score += 1
            reasons.append('Bullish delta divergence')
        elif self.results['delta']['signal'] == 'bearish':
            score -= 1
            reasons.append('Bearish delta divergence')

        # Absorption
        if self.results['absorption']['recent_absorption']:
            latest = self.results['absorption']['events'][-1] if self.results['absorption']['events'] else None
            if latest and latest['type'] == 'bullish_absorption':
                score += 1
                reasons.append('Bullish absorption detected')
            elif latest and latest['type'] == 'bearish_absorption':
                score -= 1
                reasons.append('Bearish absorption detected')

        max_score = 5
        normalized = score / max_score
        direction = 'bullish' if normalized > 0.2 else 'bearish' if normalized < -0.2 else 'neutral'

        self.results['signal'] = {
            'direction': direction,
            'score': round(normalized, 2),
            'confidence': round(abs(normalized) * 100, 1),
            'reasons': reasons
        }

    def get_summary(self) -> dict:
        """Return complete order flow analysis"""
        return {
            'engine': 'order_flow',
            'analysis': self.results,
            'current_price': round(float(self.df['close'].iloc[-1]), 4)
        }
