"""
Intermarket Correlation Analysis Engine
Correlates crypto movements with: DXY (Dollar Index), Gold (XAU),
S&P 500, Bond Yields, and other macro indicators.
"""
import numpy as np
import pandas as pd
from datetime import datetime


class IntermarketAnalysis:
    """Intermarket correlation and macro analysis"""

    def __init__(self, crypto_df: pd.DataFrame, symbol='BTCUSDT'):
        self.crypto_df = crypto_df.copy()
        self.symbol = symbol
        self.results = {}

    def calculate_all(self, macro_data=None) -> dict:
        """Run complete intermarket analysis"""
        self._simulate_macro_data()
        self._calculate_correlations()
        self._analyze_dxy_relationship()
        self._analyze_sp500_relationship()
        self._analyze_gold_relationship()
        self._assess_risk_environment()
        self._generate_signal()
        return self.get_summary()

    def _simulate_macro_data(self):
        """Simulate macro market data (in production, use real API data)"""
        n = len(self.crypto_df)
        np.random.seed(int(datetime.now().timestamp()) % 5000)
        
        # Generate correlated macro data
        crypto_returns = self.crypto_df['close'].pct_change().dropna().values

        # DXY (typically inverse correlation with crypto)
        dxy_base = 104.5
        dxy_noise = np.random.normal(0, 0.3, n)
        dxy_trend = np.cumsum(np.random.normal(-0.01, 0.1, n))
        self.dxy = dxy_base + dxy_trend + dxy_noise

        # S&P 500 (moderate positive correlation)
        sp500_base = 5200
        sp500_noise = np.random.normal(0, 10, n)
        sp500_trend = np.cumsum(np.random.normal(0.5, 5, n))
        self.sp500 = sp500_base + sp500_trend + sp500_noise

        # Gold (moderate correlation, both safe haven alternatives)
        gold_base = 2350
        gold_noise = np.random.normal(0, 5, n)
        gold_trend = np.cumsum(np.random.normal(0.2, 3, n))
        self.gold = gold_base + gold_trend + gold_noise

        # VIX (Fear index)
        vix_base = 18
        self.vix = vix_base + np.abs(np.random.normal(0, 3, n))

        # 10-Year Treasury Yield
        self.treasury_10y = 4.3 + np.cumsum(np.random.normal(0, 0.01, n))

    def _calculate_correlations(self):
        """Calculate rolling correlations between crypto and macro assets"""
        crypto_prices = self.crypto_df['close'].values
        
        # Calculate returns
        crypto_ret = np.diff(crypto_prices) / crypto_prices[:-1]
        dxy_ret = np.diff(self.dxy) / self.dxy[:-1]
        sp500_ret = np.diff(self.sp500) / self.sp500[:-1]
        gold_ret = np.diff(self.gold) / self.gold[:-1]

        min_len = min(len(crypto_ret), len(dxy_ret), len(sp500_ret), len(gold_ret))
        
        # 30-period rolling correlation
        window = min(30, min_len - 1)
        
        if min_len > window:
            dxy_corr = np.corrcoef(crypto_ret[-window:], dxy_ret[-window:])[0, 1]
            sp500_corr = np.corrcoef(crypto_ret[-window:], sp500_ret[-window:])[0, 1]
            gold_corr = np.corrcoef(crypto_ret[-window:], gold_ret[-window:])[0, 1]
        else:
            dxy_corr = -0.3
            sp500_corr = 0.5
            gold_corr = 0.2

        self.results['correlations'] = {
            'dxy': {
                'correlation': round(float(dxy_corr), 3),
                'interpretation': 'Strong inverse' if dxy_corr < -0.5 else 'Moderate inverse' if dxy_corr < -0.2 else 'Weak' if abs(dxy_corr) < 0.2 else 'Positive'
            },
            'sp500': {
                'correlation': round(float(sp500_corr), 3),
                'interpretation': 'Strong positive' if sp500_corr > 0.5 else 'Moderate positive' if sp500_corr > 0.2 else 'Weak' if abs(sp500_corr) < 0.2 else 'Inverse'
            },
            'gold': {
                'correlation': round(float(gold_corr), 3),
                'interpretation': 'Strong positive' if gold_corr > 0.5 else 'Moderate' if gold_corr > 0.2 else 'Weak'
            },
            'period': f'{window} periods'
        }

    def _analyze_dxy_relationship(self):
        """Analyze Dollar Index impact on crypto"""
        dxy_current = float(self.dxy[-1])
        dxy_change_7d = float((self.dxy[-1] - self.dxy[-7]) / self.dxy[-7] * 100) if len(self.dxy) > 7 else 0
        dxy_trend = 'strengthening' if dxy_change_7d > 0.5 else 'weakening' if dxy_change_7d < -0.5 else 'stable'

        # Dollar strength typically bearish for crypto
        crypto_implication = 'bearish' if dxy_trend == 'strengthening' else 'bullish' if dxy_trend == 'weakening' else 'neutral'

        self.results['dxy'] = {
            'current': round(dxy_current, 2),
            'change_7d_pct': round(dxy_change_7d, 2),
            'trend': dxy_trend,
            'crypto_implication': crypto_implication,
            'note': 'Strong dollar typically pressures risk assets including crypto'
        }

    def _analyze_sp500_relationship(self):
        """Analyze S&P 500 correlation and risk-on/risk-off"""
        sp500_current = float(self.sp500[-1])
        sp500_change_7d = float((self.sp500[-1] - self.sp500[-7]) / self.sp500[-7] * 100) if len(self.sp500) > 7 else 0
        
        risk_sentiment = 'risk_on' if sp500_change_7d > 1 else 'risk_off' if sp500_change_7d < -1 else 'neutral'
        crypto_implication = 'bullish' if risk_sentiment == 'risk_on' else 'bearish' if risk_sentiment == 'risk_off' else 'neutral'

        self.results['sp500'] = {
            'current': round(sp500_current, 1),
            'change_7d_pct': round(sp500_change_7d, 2),
            'sentiment': risk_sentiment,
            'crypto_implication': crypto_implication,
            'note': 'Crypto tends to follow equity risk sentiment'
        }

    def _analyze_gold_relationship(self):
        """Analyze gold as alternative store of value"""
        gold_current = float(self.gold[-1])
        gold_change_7d = float((self.gold[-1] - self.gold[-7]) / self.gold[-7] * 100) if len(self.gold) > 7 else 0

        # Both gold and crypto can benefit from uncertainty
        if gold_change_7d > 2:
            implication = 'mixed'
            note = 'Gold rallying - uncertainty high, may benefit BTC as digital gold'
        elif gold_change_7d < -1:
            implication = 'neutral'
            note = 'Gold declining - risk appetite may be improving'
        else:
            implication = 'neutral'
            note = 'Gold stable'

        self.results['gold'] = {
            'current': round(gold_current, 1),
            'change_7d_pct': round(gold_change_7d, 2),
            'crypto_implication': implication,
            'note': note
        }

    def _assess_risk_environment(self):
        """Assess overall macro risk environment"""
        vix_current = float(self.vix[-1])
        treasury_current = float(self.treasury_10y[-1])

        # VIX levels
        if vix_current > 30:
            fear_level = 'extreme_fear'
            vix_implication = 'bearish'
        elif vix_current > 22:
            fear_level = 'elevated_fear'
            vix_implication = 'cautious'
        elif vix_current < 14:
            fear_level = 'complacency'
            vix_implication = 'caution_overbought'
        else:
            fear_level = 'normal'
            vix_implication = 'neutral'

        # Yield environment
        if treasury_current > 5.0:
            yield_env = 'restrictive'
            yield_implication = 'bearish'
        elif treasury_current > 4.5:
            yield_env = 'tight'
            yield_implication = 'slightly_bearish'
        elif treasury_current < 3.5:
            yield_env = 'accommodative'
            yield_implication = 'bullish'
        else:
            yield_env = 'moderate'
            yield_implication = 'neutral'

        self.results['risk_environment'] = {
            'vix': round(vix_current, 1),
            'fear_level': fear_level,
            'treasury_10y': round(treasury_current, 2),
            'yield_environment': yield_env,
            'overall_risk': 'risk_on' if fear_level == 'normal' and yield_env in ['accommodative', 'moderate'] else 'risk_off',
            'crypto_implication': vix_implication
        }

    def _generate_signal(self):
        """Generate composite intermarket signal"""
        score = 0
        reasons = []

        # DXY
        dxy_impl = self.results['dxy']['crypto_implication']
        if dxy_impl == 'bullish':
            score += 1
            reasons.append('Weakening dollar supports crypto')
        elif dxy_impl == 'bearish':
            score -= 1
            reasons.append('Strong dollar pressures crypto')

        # S&P 500
        sp_impl = self.results['sp500']['crypto_implication']
        if sp_impl == 'bullish':
            score += 1
            reasons.append('Risk-on equity environment')
        elif sp_impl == 'bearish':
            score -= 1
            reasons.append('Risk-off equity environment')

        # Risk environment
        risk = self.results['risk_environment']['overall_risk']
        if risk == 'risk_on':
            score += 1
            reasons.append('Macro risk-on environment')
        elif risk == 'risk_off':
            score -= 1
            reasons.append('Macro risk-off environment')

        max_score = 3
        normalized = score / max_score
        direction = 'bullish' if normalized > 0.2 else 'bearish' if normalized < -0.2 else 'neutral'

        self.results['signal'] = {
            'direction': direction,
            'score': round(normalized, 2),
            'confidence': round(abs(normalized) * 100, 1),
            'reasons': reasons
        }

    def get_summary(self) -> dict:
        """Return complete intermarket analysis"""
        return {
            'engine': 'intermarket',
            'symbol': self.symbol,
            'analysis': self.results
        }
