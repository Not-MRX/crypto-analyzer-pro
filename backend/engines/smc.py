"""
Smart Money Concepts (SMC) & Price Action Engine
Identifies: Order Blocks, Fair Value Gaps (FVG), Market Structure, 
Liquidity Zones, Break of Structure (BOS), Change of Character (CHoCH)
"""
import numpy as np
import pandas as pd


class SMCAnalysis:
    """Smart Money Concepts analysis for institutional flow tracking"""

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.results = {}

    def calculate_all(self) -> dict:
        """Run complete SMC analysis"""
        self._identify_market_structure()
        self._find_order_blocks()
        self._find_fair_value_gaps()
        self._find_liquidity_zones()
        self._identify_bos_choch()
        self._generate_signal()
        return self.get_summary()

    def _identify_market_structure(self):
        """Identify swing highs and lows for market structure"""
        highs = self.df['high'].values
        lows = self.df['low'].values
        n = len(self.df)

        swing_highs = []
        swing_lows = []
        lookback = 5

        for i in range(lookback, n - lookback):
            # Swing High
            if highs[i] == max(highs[i - lookback:i + lookback + 1]):
                swing_highs.append({'index': i, 'price': highs[i], 'time': str(self.df.index[i])})
            # Swing Low
            if lows[i] == min(lows[i - lookback:i + lookback + 1]):
                swing_lows.append({'index': i, 'price': lows[i], 'time': str(self.df.index[i])})

        # Determine trend from structure
        if len(swing_highs) >= 2 and len(swing_lows) >= 2:
            higher_highs = swing_highs[-1]['price'] > swing_highs[-2]['price'] if len(swing_highs) >= 2 else False
            higher_lows = swing_lows[-1]['price'] > swing_lows[-2]['price'] if len(swing_lows) >= 2 else False
            lower_lows = swing_lows[-1]['price'] < swing_lows[-2]['price'] if len(swing_lows) >= 2 else False
            lower_highs = swing_highs[-1]['price'] < swing_highs[-2]['price'] if len(swing_highs) >= 2 else False

            if higher_highs and higher_lows:
                structure = 'bullish'
            elif lower_lows and lower_highs:
                structure = 'bearish'
            else:
                structure = 'ranging'
        else:
            structure = 'insufficient_data'

        self.results['market_structure'] = {
            'trend': structure,
            'swing_highs': swing_highs[-5:] if swing_highs else [],
            'swing_lows': swing_lows[-5:] if swing_lows else [],
            'last_high': swing_highs[-1] if swing_highs else None,
            'last_low': swing_lows[-1] if swing_lows else None
        }

    def _find_order_blocks(self):
        """Identify bullish and bearish order blocks"""
        order_blocks = []
        n = len(self.df)

        for i in range(2, n - 1):
            # Bullish Order Block: last bearish candle before strong bullish move
            if (self.df['close'].iloc[i - 1] < self.df['open'].iloc[i - 1] and  # Bearish candle
                self.df['close'].iloc[i] > self.df['open'].iloc[i] and  # Followed by bullish
                (self.df['close'].iloc[i] - self.df['open'].iloc[i]) > 
                abs(self.df['close'].iloc[i - 1] - self.df['open'].iloc[i - 1]) * 1.5):  # Strong move
                
                order_blocks.append({
                    'type': 'bullish',
                    'top': float(self.df['open'].iloc[i - 1]),
                    'bottom': float(self.df['close'].iloc[i - 1]),
                    'index': i - 1,
                    'time': str(self.df.index[i - 1]),
                    'mitigated': float(self.df['low'].min()) < float(self.df['close'].iloc[i - 1])
                })

            # Bearish Order Block: last bullish candle before strong bearish move
            if (self.df['close'].iloc[i - 1] > self.df['open'].iloc[i - 1] and  # Bullish candle
                self.df['close'].iloc[i] < self.df['open'].iloc[i] and  # Followed by bearish
                abs(self.df['close'].iloc[i] - self.df['open'].iloc[i]) > 
                (self.df['close'].iloc[i - 1] - self.df['open'].iloc[i - 1]) * 1.5):  # Strong move
                
                order_blocks.append({
                    'type': 'bearish',
                    'top': float(self.df['close'].iloc[i - 1]),
                    'bottom': float(self.df['open'].iloc[i - 1]),
                    'index': i - 1,
                    'time': str(self.df.index[i - 1]),
                    'mitigated': float(self.df['high'].max()) > float(self.df['close'].iloc[i - 1])
                })

        # Keep only recent unmitigated order blocks
        active_obs = [ob for ob in order_blocks if not ob['mitigated']][-10:]
        
        self.results['order_blocks'] = {
            'active': active_obs,
            'total_found': len(order_blocks),
            'nearest_bullish': next((ob for ob in reversed(active_obs) if ob['type'] == 'bullish'), None),
            'nearest_bearish': next((ob for ob in reversed(active_obs) if ob['type'] == 'bearish'), None)
        }

    def _find_fair_value_gaps(self):
        """Find Fair Value Gaps (FVG) - imbalances in price"""
        fvgs = []
        n = len(self.df)

        for i in range(2, n):
            # Bullish FVG: gap between candle 1 high and candle 3 low
            if self.df['low'].iloc[i] > self.df['high'].iloc[i - 2]:
                gap_size = (self.df['low'].iloc[i] - self.df['high'].iloc[i - 2]) / self.df['close'].iloc[i] * 100
                if gap_size > 0.1:  # Minimum gap size
                    fvgs.append({
                        'type': 'bullish',
                        'top': float(self.df['low'].iloc[i]),
                        'bottom': float(self.df['high'].iloc[i - 2]),
                        'size_pct': round(gap_size, 3),
                        'index': i - 1,
                        'time': str(self.df.index[i - 1]),
                        'filled': False
                    })

            # Bearish FVG
            if self.df['high'].iloc[i] < self.df['low'].iloc[i - 2]:
                gap_size = (self.df['low'].iloc[i - 2] - self.df['high'].iloc[i]) / self.df['close'].iloc[i] * 100
                if gap_size > 0.1:
                    fvgs.append({
                        'type': 'bearish',
                        'top': float(self.df['low'].iloc[i - 2]),
                        'bottom': float(self.df['high'].iloc[i]),
                        'size_pct': round(gap_size, 3),
                        'index': i - 1,
                        'time': str(self.df.index[i - 1]),
                        'filled': False
                    })

        # Check if FVGs have been filled
        current_price = self.df['close'].iloc[-1]
        for fvg in fvgs:
            if fvg['type'] == 'bullish' and current_price < fvg['top']:
                fvg['filled'] = True
            elif fvg['type'] == 'bearish' and current_price > fvg['bottom']:
                fvg['filled'] = True

        unfilled = [f for f in fvgs if not f['filled']][-10:]
        
        self.results['fair_value_gaps'] = {
            'unfilled': unfilled,
            'total_found': len(fvgs),
            'nearest_bullish_fvg': next((f for f in reversed(unfilled) if f['type'] == 'bullish'), None),
            'nearest_bearish_fvg': next((f for f in reversed(unfilled) if f['type'] == 'bearish'), None)
        }

    def _find_liquidity_zones(self):
        """Identify liquidity pools (equal highs/lows, stop hunt zones)"""
        highs = self.df['high'].values
        lows = self.df['low'].values
        n = len(self.df)
        tolerance = 0.001  # 0.1% tolerance for "equal" levels

        # Equal highs (sell-side liquidity)
        sell_liquidity = []
        for i in range(n - 1):
            for j in range(i + 1, min(i + 20, n)):
                if abs(highs[i] - highs[j]) / highs[i] < tolerance:
                    sell_liquidity.append({
                        'level': round(float(max(highs[i], highs[j])), 4),
                        'touches': 2,
                        'type': 'sell_side'
                    })

        # Equal lows (buy-side liquidity)
        buy_liquidity = []
        for i in range(n - 1):
            for j in range(i + 1, min(i + 20, n)):
                if abs(lows[i] - lows[j]) / lows[i] < tolerance:
                    buy_liquidity.append({
                        'level': round(float(min(lows[i], lows[j])), 4),
                        'touches': 2,
                        'type': 'buy_side'
                    })

        # Deduplicate
        sell_levels = list(set([s['level'] for s in sell_liquidity]))[-5:]
        buy_levels = list(set([b['level'] for b in buy_liquidity]))[-5:]

        self.results['liquidity_zones'] = {
            'sell_side': [{'level': l, 'type': 'sell_side'} for l in sorted(sell_levels, reverse=True)],
            'buy_side': [{'level': l, 'type': 'buy_side'} for l in sorted(buy_levels)]
        }

    def _identify_bos_choch(self):
        """Identify Break of Structure (BOS) and Change of Character (CHoCH)"""
        structure = self.results.get('market_structure', {})
        swing_highs = structure.get('swing_highs', [])
        swing_lows = structure.get('swing_lows', [])

        bos_events = []
        choch_events = []

        if len(swing_highs) >= 2 and len(swing_lows) >= 2:
            current_price = float(self.df['close'].iloc[-1])
            last_high = swing_highs[-1]['price'] if swing_highs else 0
            prev_high = swing_highs[-2]['price'] if len(swing_highs) >= 2 else 0
            last_low = swing_lows[-1]['price'] if swing_lows else 0
            prev_low = swing_lows[-2]['price'] if len(swing_lows) >= 2 else 0

            # BOS: price breaks the last swing in trend direction
            if current_price > last_high and structure.get('trend') == 'bullish':
                bos_events.append({'type': 'bullish_bos', 'level': last_high})
            elif current_price < last_low and structure.get('trend') == 'bearish':
                bos_events.append({'type': 'bearish_bos', 'level': last_low})

            # CHoCH: price breaks structure against the trend
            if current_price < last_low and structure.get('trend') == 'bullish':
                choch_events.append({'type': 'bearish_choch', 'level': last_low})
            elif current_price > last_high and structure.get('trend') == 'bearish':
                choch_events.append({'type': 'bullish_choch', 'level': last_high})

        self.results['structure_breaks'] = {
            'bos': bos_events,
            'choch': choch_events,
            'has_choch': len(choch_events) > 0
        }

    def _generate_signal(self):
        """Generate SMC composite signal"""
        score = 0
        reasons = []

        # Market structure
        if self.results['market_structure']['trend'] == 'bullish':
            score += 2
            reasons.append('Bullish market structure')
        elif self.results['market_structure']['trend'] == 'bearish':
            score -= 2
            reasons.append('Bearish market structure')

        # Order blocks proximity
        current_price = float(self.df['close'].iloc[-1])
        nearest_bull_ob = self.results['order_blocks'].get('nearest_bullish')
        nearest_bear_ob = self.results['order_blocks'].get('nearest_bearish')

        if nearest_bull_ob:
            dist = (current_price - nearest_bull_ob['top']) / current_price * 100
            if 0 < dist < 2:
                score += 1
                reasons.append('Near bullish order block')

        if nearest_bear_ob:
            dist = (nearest_bear_ob['bottom'] - current_price) / current_price * 100
            if 0 < dist < 2:
                score -= 1
                reasons.append('Near bearish order block')

        # CHoCH detection
        if self.results['structure_breaks']['has_choch']:
            choch = self.results['structure_breaks']['choch'][0]
            if 'bullish' in choch['type']:
                score += 2
                reasons.append('Bullish CHoCH detected')
            else:
                score -= 2
                reasons.append('Bearish CHoCH detected')

        # Normalize score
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
        """Return complete SMC analysis"""
        return {
            'engine': 'smc_analysis',
            'results': self.results,
            'current_price': round(float(self.df['close'].iloc[-1]), 4)
        }
