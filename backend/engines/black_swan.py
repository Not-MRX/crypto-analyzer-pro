"""
Black Swan Detector Engine
Detects anomalies in liquidity, volatility, and market behavior
that could signal an impending crash or extreme event.
"""
import numpy as np
import pandas as pd
from scipy import stats


class BlackSwanDetector:
    """Anomaly detection system for extreme market events"""

    # Alert levels
    LEVELS = {
        'normal': 0,
        'elevated': 1,
        'warning': 2,
        'critical': 3,
        'black_swan': 4
    }

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.results = {}
        self.alert_level = 0

    def calculate_all(self) -> dict:
        """Run complete anomaly detection"""
        self._detect_volume_anomaly()
        self._detect_volatility_spike()
        self._detect_price_anomaly()
        self._detect_liquidity_vacuum()
        self._detect_correlation_breakdown()
        self._calculate_composite_risk()
        return self.get_summary()

    def _detect_volume_anomaly(self):
        """Detect abnormal volume spikes"""
        volumes = self.df['volume'].values
        n = len(volumes)

        if n < 50:
            self.results['volume_anomaly'] = {'detected': False, 'note': 'Insufficient data'}
            return

        # Calculate z-score of recent volume
        rolling_mean = np.mean(volumes[-50:-1])
        rolling_std = np.std(volumes[-50:-1])
        
        if rolling_std == 0:
            z_score = 0
        else:
            z_score = (volumes[-1] - rolling_mean) / rolling_std

        # Check for sustained unusual volume
        recent_5_avg = np.mean(volumes[-5:])
        sustained_anomaly = recent_5_avg > rolling_mean + 2 * rolling_std

        is_anomaly = abs(z_score) > 3.0
        
        if abs(z_score) > 5:
            severity = 'extreme'
            self.alert_level = max(self.alert_level, 3)
        elif abs(z_score) > 3:
            severity = 'high'
            self.alert_level = max(self.alert_level, 2)
        elif abs(z_score) > 2:
            severity = 'moderate'
            self.alert_level = max(self.alert_level, 1)
        else:
            severity = 'normal'

        self.results['volume_anomaly'] = {
            'detected': is_anomaly,
            'z_score': round(float(z_score), 2),
            'severity': severity,
            'sustained': sustained_anomaly,
            'current_vs_average': round(float(volumes[-1] / rolling_mean), 2) if rolling_mean > 0 else 0,
            'interpretation': f'Volume {round(float(z_score), 1)}x standard deviations from mean'
        }

    def _detect_volatility_spike(self):
        """Detect sudden volatility expansion"""
        n = len(self.df)
        
        if n < 50:
            self.results['volatility_spike'] = {'detected': False, 'note': 'Insufficient data'}
            return

        # Calculate true range
        tr = np.maximum(
            self.df['high'].values - self.df['low'].values,
            np.maximum(
                abs(self.df['high'].values[1:] - self.df['close'].values[:-1]),
                abs(self.df['low'].values[1:] - self.df['close'].values[:-1])
            )
        )

        # Normalize by price
        tr_pct = tr[-len(self.df['close']):] / self.df['close'].values * 100

        # Z-score of current volatility
        recent_vol = float(tr_pct[-1]) if len(tr_pct) > 0 else 0
        hist_mean = float(np.mean(tr_pct[-50:-1])) if len(tr_pct) > 50 else float(np.mean(tr_pct[:-1]))
        hist_std = float(np.std(tr_pct[-50:-1])) if len(tr_pct) > 50 else float(np.std(tr_pct[:-1]))

        vol_z_score = (recent_vol - hist_mean) / hist_std if hist_std > 0 else 0

        # Expanding volatility pattern (each candle bigger than last)
        expanding = all(tr_pct[-i] > tr_pct[-i-1] for i in range(1, min(4, len(tr_pct))))

        is_spike = vol_z_score > 3.0

        if vol_z_score > 4:
            severity = 'extreme'
            self.alert_level = max(self.alert_level, 3)
        elif vol_z_score > 3:
            severity = 'high'
            self.alert_level = max(self.alert_level, 2)
        elif vol_z_score > 2:
            severity = 'elevated'
            self.alert_level = max(self.alert_level, 1)
        else:
            severity = 'normal'

        self.results['volatility_spike'] = {
            'detected': is_spike,
            'z_score': round(vol_z_score, 2),
            'current_volatility_pct': round(recent_vol, 3),
            'average_volatility_pct': round(hist_mean, 3),
            'expanding_pattern': expanding,
            'severity': severity,
            'interpretation': 'Extreme volatility expansion - high risk' if is_spike else 'Volatility within normal range'
        }

    def _detect_price_anomaly(self):
        """Detect abnormal price movements (gap, flash crash indicators)"""
        closes = self.df['close'].values
        n = len(closes)

        if n < 20:
            self.results['price_anomaly'] = {'detected': False, 'note': 'Insufficient data'}
            return

        # Calculate returns
        returns = np.diff(closes) / closes[:-1]

        # Check for fat tails (kurtosis)
        kurt = float(stats.kurtosis(returns[-50:] if len(returns) > 50 else returns))
        skew = float(stats.skew(returns[-50:] if len(returns) > 50 else returns))

        # Recent price change z-score
        recent_return = returns[-1]
        mean_return = np.mean(returns[-50:-1]) if len(returns) > 50 else np.mean(returns[:-1])
        std_return = np.std(returns[-50:-1]) if len(returns) > 50 else np.std(returns[:-1])
        
        price_z_score = (recent_return - mean_return) / std_return if std_return > 0 else 0

        # Gap detection
        gap = abs(self.df['open'].iloc[-1] - self.df['close'].iloc[-2]) / self.df['close'].iloc[-2] * 100
        has_gap = gap > 1.0  # 1% gap

        is_anomaly = abs(price_z_score) > 3.5 or has_gap

        if abs(price_z_score) > 5:
            severity = 'extreme'
            self.alert_level = max(self.alert_level, 4)
        elif abs(price_z_score) > 4:
            severity = 'critical'
            self.alert_level = max(self.alert_level, 3)
        elif abs(price_z_score) > 3:
            severity = 'high'
            self.alert_level = max(self.alert_level, 2)
        else:
            severity = 'normal'

        self.results['price_anomaly'] = {
            'detected': is_anomaly,
            'return_z_score': round(float(price_z_score), 2),
            'kurtosis': round(kurt, 2),
            'skewness': round(skew, 2),
            'gap_detected': has_gap,
            'gap_size_pct': round(float(gap), 3),
            'severity': severity,
            'fat_tails': kurt > 3,
            'interpretation': 'Abnormal price action detected' if is_anomaly else 'Normal price behavior'
        }

    def _detect_liquidity_vacuum(self):
        """Detect conditions that could lead to flash crashes (low liquidity + high vol)"""
        n = len(self.df)
        
        if n < 30:
            self.results['liquidity_vacuum'] = {'detected': False, 'note': 'Insufficient data'}
            return

        # Volume trend (declining volume in trending market = danger)
        vol_sma_short = self.df['volume'].tail(5).mean()
        vol_sma_long = self.df['volume'].tail(20).mean()
        
        volume_declining = vol_sma_short < vol_sma_long * 0.5

        # Spread expansion (high-low range expanding while volume drops)
        range_expansion = (self.df['high'].tail(5) - self.df['low'].tail(5)).mean() > \
                          (self.df['high'].tail(20) - self.df['low'].tail(20)).mean() * 1.5

        # Wick ratio (long wicks = liquidity problems)
        recent_candles = self.df.tail(5)
        wick_ratios = []
        for _, candle in recent_candles.iterrows():
            body = abs(candle['close'] - candle['open'])
            total_range = candle['high'] - candle['low']
            if total_range > 0:
                wick_ratio = 1 - (body / total_range)
                wick_ratios.append(wick_ratio)
        
        avg_wick_ratio = np.mean(wick_ratios) if wick_ratios else 0
        high_wicks = avg_wick_ratio > 0.7

        is_vacuum = volume_declining and (range_expansion or high_wicks)

        if is_vacuum and high_wicks and range_expansion:
            severity = 'critical'
            self.alert_level = max(self.alert_level, 3)
        elif is_vacuum:
            severity = 'warning'
            self.alert_level = max(self.alert_level, 2)
        else:
            severity = 'normal'

        self.results['liquidity_vacuum'] = {
            'detected': is_vacuum,
            'volume_declining': volume_declining,
            'range_expanding': range_expansion,
            'high_wick_ratio': high_wicks,
            'avg_wick_ratio': round(float(avg_wick_ratio), 2),
            'severity': severity,
            'interpretation': 'Liquidity vacuum detected - flash crash risk elevated' if is_vacuum else 'Adequate market liquidity'
        }

    def _detect_correlation_breakdown(self):
        """Detect when normal correlations break down (sign of stress)"""
        n = len(self.df)
        
        if n < 50:
            self.results['correlation_breakdown'] = {'detected': False, 'note': 'Insufficient data'}
            return

        # Use price and volume correlation as proxy
        # In normal markets, big moves come with big volume
        prices = self.df['close'].values
        volumes = self.df['volume'].values
        
        returns = np.abs(np.diff(prices) / prices[:-1])
        vol_changes = volumes[1:] / np.maximum(volumes[:-1], 1)

        # Normal correlation (last 50 periods)
        normal_corr = np.corrcoef(returns[-50:], vol_changes[-50:])[0, 1]
        
        # Recent correlation (last 10 periods)
        recent_corr = np.corrcoef(returns[-10:], vol_changes[-10:])[0, 1] if len(returns) >= 10 else normal_corr

        # Correlation breakdown = significant divergence
        corr_diff = abs(normal_corr - recent_corr)
        is_breakdown = corr_diff > 0.4

        if is_breakdown:
            self.alert_level = max(self.alert_level, 2)

        self.results['correlation_breakdown'] = {
            'detected': is_breakdown,
            'normal_correlation': round(float(normal_corr), 3),
            'recent_correlation': round(float(recent_corr), 3),
            'divergence': round(float(corr_diff), 3),
            'interpretation': 'Price-volume correlation breaking down - market stress' if is_breakdown else 'Normal market correlations intact'
        }

    def _calculate_composite_risk(self):
        """Calculate overall black swan risk score"""
        risk_factors = []
        
        for key in ['volume_anomaly', 'volatility_spike', 'price_anomaly', 'liquidity_vacuum', 'correlation_breakdown']:
            if key in self.results and self.results[key].get('detected'):
                risk_factors.append(key)

        n_risks = len(risk_factors)
        
        if n_risks >= 4:
            risk_level = 'black_swan'
            alert = 'CRITICAL: Multiple anomaly indicators triggered simultaneously'
        elif n_risks == 3:
            risk_level = 'critical'
            alert = 'HIGH ALERT: Significant market stress detected'
        elif n_risks == 2:
            risk_level = 'warning'
            alert = 'WARNING: Elevated market risk'
        elif n_risks == 1:
            risk_level = 'elevated'
            alert = 'CAUTION: Single anomaly detected'
        else:
            risk_level = 'normal'
            alert = 'Market conditions normal'

        self.results['composite_risk'] = {
            'risk_level': risk_level,
            'alert_level': self.alert_level,
            'active_anomalies': risk_factors,
            'anomaly_count': n_risks,
            'alert_message': alert,
            'recommendation': self._get_recommendation(risk_level)
        }

    def _get_recommendation(self, risk_level):
        """Get trading recommendation based on risk level"""
        recommendations = {
            'normal': 'Normal trading conditions - proceed with standard strategy',
            'elevated': 'Slightly elevated risk - consider tighter stop losses',
            'warning': 'Reduce position sizes by 50% - market stress detected',
            'critical': 'Close leveraged positions - high probability of extreme move',
            'black_swan': 'EXIT ALL POSITIONS - Black Swan conditions detected'
        }
        return recommendations.get(risk_level, 'Monitor closely')

    def get_summary(self) -> dict:
        """Return complete black swan analysis"""
        return {
            'engine': 'black_swan_detector',
            'analysis': self.results,
            'alert_level': self.alert_level,
            'current_price': round(float(self.df['close'].iloc[-1]), 4)
        }
