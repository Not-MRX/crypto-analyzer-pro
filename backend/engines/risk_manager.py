"""
Dynamic Risk Management Engine
ATR-based position sizing, stop loss/take profit calculation,
and portfolio risk assessment.
"""
import numpy as np
import pandas as pd


class RiskManager:
    """Dynamic risk management with ATR-based calculations"""

    def __init__(self, df: pd.DataFrame, account_balance=10000, risk_per_trade=0.02):
        self.df = df.copy()
        self.account_balance = account_balance
        self.risk_per_trade = risk_per_trade
        self.results = {}

    def calculate_all(self, direction='long', entry_price=None) -> dict:
        """Calculate complete risk management parameters"""
        if entry_price is None:
            entry_price = float(self.df['close'].iloc[-1])

        self._calculate_atr()
        self._calculate_stop_loss(direction, entry_price)
        self._calculate_take_profit(direction, entry_price)
        self._calculate_position_size(entry_price)
        self._calculate_risk_reward()
        self._assess_trade_quality()
        return self.get_summary()

    def _calculate_atr(self, period=14):
        """Calculate ATR for volatility-based levels"""
        high = self.df['high'].values
        low = self.df['low'].values
        close = self.df['close'].values

        tr = np.maximum(
            high[1:] - low[1:],
            np.maximum(
                abs(high[1:] - close[:-1]),
                abs(low[1:] - close[:-1])
            )
        )

        atr = pd.Series(tr).rolling(period).mean().iloc[-1]
        self.atr = float(atr)
        self.atr_pct = self.atr / float(self.df['close'].iloc[-1]) * 100

        self.results['atr'] = {
            'value': round(self.atr, 4),
            'percentage': round(self.atr_pct, 2),
            'period': period
        }

    def _calculate_stop_loss(self, direction, entry_price):
        """Calculate dynamic stop loss based on ATR"""
        # Multiple ATR-based stop levels
        stops = {}
        
        if direction == 'long':
            stops['tight'] = entry_price - 1.0 * self.atr
            stops['normal'] = entry_price - 1.5 * self.atr
            stops['wide'] = entry_price - 2.0 * self.atr
            
            # Structure-based stop (below recent swing low)
            recent_low = float(self.df['low'].tail(20).min())
            stops['structure'] = recent_low - 0.5 * self.atr
        else:
            stops['tight'] = entry_price + 1.0 * self.atr
            stops['normal'] = entry_price + 1.5 * self.atr
            stops['wide'] = entry_price + 2.0 * self.atr
            
            recent_high = float(self.df['high'].tail(20).max())
            stops['structure'] = recent_high + 0.5 * self.atr

        # Calculate risk percentages
        for key in stops:
            stops[key] = round(stops[key], 4)

        recommended = stops['normal']
        risk_pct = abs(entry_price - recommended) / entry_price * 100

        self.results['stop_loss'] = {
            'levels': stops,
            'recommended': recommended,
            'risk_pct': round(risk_pct, 2),
            'direction': direction,
            'entry_price': round(entry_price, 4)
        }
        self.stop_loss = recommended

    def _calculate_take_profit(self, direction, entry_price):
        """Calculate take profit targets"""
        targets = {}
        risk_distance = abs(entry_price - self.stop_loss)

        if direction == 'long':
            targets['tp1'] = entry_price + risk_distance * 1.5  # 1.5R
            targets['tp2'] = entry_price + risk_distance * 2.0  # 2R
            targets['tp3'] = entry_price + risk_distance * 3.0  # 3R
            targets['tp4'] = entry_price + risk_distance * 5.0  # 5R (runner)
            
            # ATR-based targets
            targets['atr_1x'] = entry_price + self.atr
            targets['atr_2x'] = entry_price + 2 * self.atr
            targets['atr_3x'] = entry_price + 3 * self.atr
        else:
            targets['tp1'] = entry_price - risk_distance * 1.5
            targets['tp2'] = entry_price - risk_distance * 2.0
            targets['tp3'] = entry_price - risk_distance * 3.0
            targets['tp4'] = entry_price - risk_distance * 5.0
            
            targets['atr_1x'] = entry_price - self.atr
            targets['atr_2x'] = entry_price - 2 * self.atr
            targets['atr_3x'] = entry_price - 3 * self.atr

        for key in targets:
            targets[key] = round(targets[key], 4)

        self.results['take_profit'] = {
            'targets': targets,
            'recommended_primary': targets['tp2'],
            'partial_exits': [
                {'level': targets['tp1'], 'size': '33%', 'label': '1.5R'},
                {'level': targets['tp2'], 'size': '33%', 'label': '2R'},
                {'level': targets['tp3'], 'size': '34%', 'label': '3R (runner)'}
            ]
        }

    def _calculate_position_size(self, entry_price):
        """Calculate position size based on risk"""
        risk_amount = self.account_balance * self.risk_per_trade
        risk_per_unit = abs(entry_price - self.stop_loss)

        if risk_per_unit > 0:
            position_size = risk_amount / risk_per_unit
            position_value = position_size * entry_price
            leverage_needed = position_value / self.account_balance
        else:
            position_size = 0
            position_value = 0
            leverage_needed = 0

        self.results['position_sizing'] = {
            'account_balance': self.account_balance,
            'risk_per_trade_pct': self.risk_per_trade * 100,
            'risk_amount': round(risk_amount, 2),
            'position_size': round(position_size, 6),
            'position_value': round(position_value, 2),
            'leverage_needed': round(leverage_needed, 2),
            'max_safe_leverage': min(5, round(1 / (self.atr_pct / 100 * 3), 1))
        }

    def _calculate_risk_reward(self):
        """Calculate risk-reward ratio"""
        entry = self.results['stop_loss']['entry_price']
        sl = self.results['stop_loss']['recommended']
        tp = self.results['take_profit']['recommended_primary']

        risk = abs(entry - sl)
        reward = abs(tp - entry)
        
        rr_ratio = reward / risk if risk > 0 else 0

        self.results['risk_reward'] = {
            'ratio': round(rr_ratio, 2),
            'risk_pct': round(risk / entry * 100, 2),
            'reward_pct': round(reward / entry * 100, 2),
            'acceptable': rr_ratio >= 1.5,
            'quality': 'excellent' if rr_ratio >= 3 else 'good' if rr_ratio >= 2 else 'acceptable' if rr_ratio >= 1.5 else 'poor'
        }

    def _assess_trade_quality(self):
        """Overall trade quality assessment"""
        rr = self.results['risk_reward']['ratio']
        risk_pct = self.results['stop_loss']['risk_pct']
        leverage = self.results['position_sizing']['leverage_needed']

        score = 0
        factors = []

        # R:R quality
        if rr >= 3:
            score += 3
            factors.append('Excellent R:R ratio')
        elif rr >= 2:
            score += 2
            factors.append('Good R:R ratio')
        elif rr >= 1.5:
            score += 1
            factors.append('Acceptable R:R ratio')
        else:
            score -= 1
            factors.append('Poor R:R ratio')

        # Risk size
        if risk_pct < 1:
            score += 1
            factors.append('Low risk distance')
        elif risk_pct > 3:
            score -= 1
            factors.append('Wide stop loss - high volatility')

        # Leverage
        if leverage <= 3:
            score += 1
            factors.append('Conservative leverage')
        elif leverage > 10:
            score -= 2
            factors.append('Excessive leverage required')

        max_score = 5
        quality_pct = max(0, min(100, (score / max_score) * 100))

        self.results['trade_quality'] = {
            'score': round(quality_pct, 1),
            'grade': 'A' if quality_pct >= 80 else 'B' if quality_pct >= 60 else 'C' if quality_pct >= 40 else 'D',
            'factors': factors,
            'tradeable': quality_pct >= 40
        }

    def get_summary(self) -> dict:
        """Return complete risk management analysis"""
        return {
            'engine': 'risk_manager',
            'analysis': self.results
        }
