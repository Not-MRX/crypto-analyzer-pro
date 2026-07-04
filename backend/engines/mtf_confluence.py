"""
Multi-Timeframe Confluence Engine
Ensures signal consistency across 1h, 4h, 1d, 1w timeframes.
Reduces false signals by requiring agreement across multiple timeframes.
"""
import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator


class MTFConfluence:
    """Multi-timeframe analysis and signal confluence"""

    TIMEFRAMES = ['1h', '4h', '1d', '1w']
    WEIGHTS = {'1w': 0.35, '1d': 0.30, '4h': 0.20, '1h': 0.15}

    def __init__(self):
        self.timeframe_data = {}
        self.results = {}

    def add_timeframe(self, tf: str, df: pd.DataFrame):
        """Add data for a specific timeframe"""
        self.timeframe_data[tf] = df.copy()

    def calculate_all(self) -> dict:
        """Run confluence analysis across all timeframes"""
        if not self.timeframe_data:
            return {'engine': 'mtf_confluence', 'error': 'No timeframe data provided'}

        self._analyze_each_timeframe()
        self._calculate_confluence()
        self._find_key_levels()
        self._generate_signal()
        return self.get_summary()

    def _analyze_each_timeframe(self):
        """Analyze trend and momentum for each timeframe"""
        tf_signals = {}

        for tf, df in self.timeframe_data.items():
            if len(df) < 50:
                tf_signals[tf] = {'signal': 'insufficient_data', 'weight': self.WEIGHTS.get(tf, 0.1)}
                continue

            # EMA trend
            ema_20 = EMAIndicator(close=df['close'], window=20).ema_indicator()
            ema_50 = EMAIndicator(close=df['close'], window=50).ema_indicator()

            current_price = df['close'].iloc[-1]
            ema20_val = ema_20.iloc[-1]
            ema50_val = ema_50.iloc[-1]

            # Trend direction
            if current_price > ema20_val > ema50_val:
                trend = 'bullish'
            elif current_price < ema20_val < ema50_val:
                trend = 'bearish'
            elif current_price > ema20_val:
                trend = 'slightly_bullish'
            elif current_price < ema20_val:
                trend = 'slightly_bearish'
            else:
                trend = 'neutral'

            # RSI
            rsi = RSIIndicator(close=df['close'], window=14).rsi()
            rsi_val = rsi.iloc[-1]

            # MACD
            macd = MACD(close=df['close'])
            macd_hist = macd.macd_diff().iloc[-1]

            # Composite score for this timeframe
            score = 0
            if 'bullish' in trend:
                score += 1 if 'slightly' in trend else 2
            elif 'bearish' in trend:
                score -= 1 if 'slightly' in trend else 2

            if rsi_val > 60:
                score += 0.5
            elif rsi_val < 40:
                score -= 0.5

            if macd_hist > 0:
                score += 0.5
            else:
                score -= 0.5

            # Normalize to -1 to 1
            normalized_score = max(-1, min(1, score / 3))

            direction = 'bullish' if normalized_score > 0.2 else 'bearish' if normalized_score < -0.2 else 'neutral'

            tf_signals[tf] = {
                'trend': trend,
                'rsi': round(float(rsi_val), 1),
                'macd_histogram': round(float(macd_hist), 6),
                'score': round(float(normalized_score), 2),
                'direction': direction,
                'weight': self.WEIGHTS.get(tf, 0.1),
                'ema_20': round(float(ema20_val), 4),
                'ema_50': round(float(ema50_val), 4)
            }

        self.results['timeframe_signals'] = tf_signals

    def _calculate_confluence(self):
        """Calculate weighted confluence score"""
        tf_signals = self.results.get('timeframe_signals', {})
        
        if not tf_signals:
            self.results['confluence'] = {'score': 0, 'agreement': 0}
            return

        weighted_score = 0
        total_weight = 0
        directions = []

        for tf, signal in tf_signals.items():
            if signal.get('direction') == 'insufficient_data':
                continue
            
            weight = signal.get('weight', 0.1)
            score = signal.get('score', 0)
            
            weighted_score += score * weight
            total_weight += weight
            directions.append(signal.get('direction', 'neutral'))

        final_score = weighted_score / total_weight if total_weight > 0 else 0

        # Calculate agreement percentage
        if directions:
            bullish_count = sum(1 for d in directions if d == 'bullish')
            bearish_count = sum(1 for d in directions if d == 'bearish')
            max_agreement = max(bullish_count, bearish_count)
            agreement = max_agreement / len(directions) * 100
        else:
            agreement = 0

        # Confluence quality
        if agreement >= 75:
            quality = 'strong'
        elif agreement >= 50:
            quality = 'moderate'
        else:
            quality = 'weak'

        self.results['confluence'] = {
            'weighted_score': round(float(final_score), 3),
            'agreement_pct': round(float(agreement), 1),
            'quality': quality,
            'bullish_timeframes': bullish_count if directions else 0,
            'bearish_timeframes': bearish_count if directions else 0,
            'total_timeframes': len(directions)
        }

    def _find_key_levels(self):
        """Find key levels that appear across multiple timeframes"""
        all_emas = []

        for tf, signal in self.results.get('timeframe_signals', {}).items():
            if 'ema_20' in signal:
                all_emas.append({'level': signal['ema_20'], 'source': f'{tf}_ema20'})
            if 'ema_50' in signal:
                all_emas.append({'level': signal['ema_50'], 'source': f'{tf}_ema50'})

        # Find clusters (levels that are close together across timeframes)
        if not all_emas:
            self.results['key_levels'] = {'confluence_levels': []}
            return

        levels = sorted([e['level'] for e in all_emas])
        clusters = []
        current_cluster = [levels[0]]
        
        for i in range(1, len(levels)):
            if abs(levels[i] - levels[i-1]) / levels[i-1] < 0.01:  # Within 1%
                current_cluster.append(levels[i])
            else:
                if len(current_cluster) >= 2:
                    clusters.append({
                        'level': round(float(np.mean(current_cluster)), 4),
                        'strength': len(current_cluster),
                        'type': 'support' if np.mean(current_cluster) < levels[-1] else 'resistance'
                    })
                current_cluster = [levels[i]]

        if len(current_cluster) >= 2:
            clusters.append({
                'level': round(float(np.mean(current_cluster)), 4),
                'strength': len(current_cluster),
                'type': 'support_or_resistance'
            })

        self.results['key_levels'] = {
            'confluence_levels': sorted(clusters, key=lambda x: x['strength'], reverse=True)[:5]
        }

    def _generate_signal(self):
        """Generate final MTF confluence signal"""
        confluence = self.results.get('confluence', {})
        score = confluence.get('weighted_score', 0)
        quality = confluence.get('quality', 'weak')
        agreement = confluence.get('agreement_pct', 0)

        direction = 'bullish' if score > 0.15 else 'bearish' if score < -0.15 else 'neutral'

        # Confidence based on confluence quality
        base_confidence = abs(score) * 100
        quality_multiplier = {'strong': 1.2, 'moderate': 1.0, 'weak': 0.6}.get(quality, 0.5)
        confidence = min(95, base_confidence * quality_multiplier)

        # Determine if signal is actionable
        actionable = quality in ['strong', 'moderate'] and abs(score) > 0.2

        self.results['signal'] = {
            'direction': direction,
            'score': round(float(score), 3),
            'confidence': round(float(confidence), 1),
            'quality': quality,
            'agreement': round(float(agreement), 1),
            'actionable': actionable,
            'recommendation': f"{'Strong' if quality == 'strong' else 'Moderate'} {direction} signal across timeframes" if actionable else "Wait for better confluence"
        }

    def get_summary(self) -> dict:
        """Return complete MTF analysis"""
        return {
            'engine': 'mtf_confluence',
            'analysis': self.results
        }
