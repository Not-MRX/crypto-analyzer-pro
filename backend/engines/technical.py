"""
Technical Analysis Engine
Classic indicators: RSI, MACD, Moving Averages, Bollinger Bands, Stochastic
"""
import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.trend import MACD, EMAIndicator, SMAIndicator
from ta.volatility import BollingerBands, AverageTrueRange
from ta.volume import OnBalanceVolumeIndicator, VolumeWeightedAveragePrice


class TechnicalAnalysis:
    """Complete technical analysis using classic indicators"""

    def __init__(self, df: pd.DataFrame):
        """
        Initialize with OHLCV DataFrame
        df must have columns: open, high, low, close, volume
        """
        self.df = df.copy()
        self.signals = {}

    def calculate_all(self) -> dict:
        """Run all technical indicators and return signals"""
        self._calculate_rsi()
        self._calculate_macd()
        self._calculate_moving_averages()
        self._calculate_bollinger_bands()
        self._calculate_stochastic()
        self._calculate_atr()
        self._calculate_obv()
        self._generate_signals()
        return self.get_summary()

    def _calculate_rsi(self, period=14):
        """RSI - Relative Strength Index"""
        rsi = RSIIndicator(close=self.df['close'], window=period)
        self.df['rsi'] = rsi.rsi()
        
        current_rsi = self.df['rsi'].iloc[-1]
        self.signals['rsi'] = {
            'value': round(current_rsi, 2),
            'signal': 'oversold' if current_rsi < 30 else 'overbought' if current_rsi > 70 else 'neutral',
            'strength': abs(50 - current_rsi) / 50
        }

    def _calculate_macd(self, fast=12, slow=26, signal=9):
        """MACD - Moving Average Convergence Divergence"""
        macd = MACD(close=self.df['close'], window_slow=slow, window_fast=fast, window_sign=signal)
        self.df['macd'] = macd.macd()
        self.df['macd_signal'] = macd.macd_signal()
        self.df['macd_hist'] = macd.macd_diff()

        current_macd = self.df['macd'].iloc[-1]
        current_signal = self.df['macd_signal'].iloc[-1]
        current_hist = self.df['macd_hist'].iloc[-1]
        prev_hist = self.df['macd_hist'].iloc[-2]

        # Detect crossover
        crossover = 'bullish_cross' if prev_hist < 0 and current_hist > 0 else \
                    'bearish_cross' if prev_hist > 0 and current_hist < 0 else 'none'

        self.signals['macd'] = {
            'macd': round(current_macd, 4),
            'signal_line': round(current_signal, 4),
            'histogram': round(current_hist, 4),
            'crossover': crossover,
            'signal': 'bullish' if current_macd > current_signal else 'bearish',
            'strength': abs(current_hist) / self.df['close'].iloc[-1] * 100
        }

    def _calculate_moving_averages(self):
        """Calculate EMA and SMA for multiple periods"""
        periods = [20, 50, 100, 200]
        ma_data = {}

        for period in periods:
            if len(self.df) >= period:
                ema = EMAIndicator(close=self.df['close'], window=period)
                sma = SMAIndicator(close=self.df['close'], window=period)
                self.df[f'ema_{period}'] = ema.ema_indicator()
                self.df[f'sma_{period}'] = sma.sma_indicator()

                current_price = self.df['close'].iloc[-1]
                ema_val = self.df[f'ema_{period}'].iloc[-1]
                
                ma_data[f'ema_{period}'] = {
                    'value': round(ema_val, 4),
                    'position': 'above' if current_price > ema_val else 'below',
                    'distance_pct': round((current_price - ema_val) / ema_val * 100, 2)
                }

        # Trend detection based on MA alignment
        if len(self.df) >= 200:
            ema_20 = self.df['ema_20'].iloc[-1]
            ema_50 = self.df['ema_50'].iloc[-1]
            ema_200 = self.df['ema_200'].iloc[-1]
            
            if ema_20 > ema_50 > ema_200:
                trend = 'strong_bullish'
            elif ema_20 < ema_50 < ema_200:
                trend = 'strong_bearish'
            elif ema_20 > ema_50:
                trend = 'bullish'
            elif ema_20 < ema_50:
                trend = 'bearish'
            else:
                trend = 'neutral'
        else:
            trend = 'insufficient_data'

        self.signals['moving_averages'] = {
            'data': ma_data,
            'trend': trend
        }

    def _calculate_bollinger_bands(self, period=20, std_dev=2):
        """Bollinger Bands"""
        bb = BollingerBands(close=self.df['close'], window=period, window_dev=std_dev)
        self.df['bb_upper'] = bb.bollinger_hband()
        self.df['bb_middle'] = bb.bollinger_mavg()
        self.df['bb_lower'] = bb.bollinger_lband()
        self.df['bb_width'] = bb.bollinger_wband()

        current_price = self.df['close'].iloc[-1]
        upper = self.df['bb_upper'].iloc[-1]
        lower = self.df['bb_lower'].iloc[-1]
        middle = self.df['bb_middle'].iloc[-1]
        width = self.df['bb_width'].iloc[-1]

        # Position within bands (0 = lower, 1 = upper)
        bb_position = (current_price - lower) / (upper - lower) if upper != lower else 0.5

        self.signals['bollinger_bands'] = {
            'upper': round(upper, 4),
            'middle': round(middle, 4),
            'lower': round(lower, 4),
            'width': round(width, 4),
            'position': round(bb_position, 2),
            'signal': 'overbought' if bb_position > 0.95 else 'oversold' if bb_position < 0.05 else 'neutral',
            'squeeze': width < self.df['bb_width'].rolling(50).mean().iloc[-1] * 0.5
        }

    def _calculate_stochastic(self, period=14):
        """Stochastic Oscillator"""
        stoch = StochasticOscillator(
            high=self.df['high'], low=self.df['low'], 
            close=self.df['close'], window=period
        )
        self.df['stoch_k'] = stoch.stoch()
        self.df['stoch_d'] = stoch.stoch_signal()

        k = self.df['stoch_k'].iloc[-1]
        d = self.df['stoch_d'].iloc[-1]

        self.signals['stochastic'] = {
            'k': round(k, 2),
            'd': round(d, 2),
            'signal': 'oversold' if k < 20 else 'overbought' if k > 80 else 'neutral',
            'crossover': 'bullish' if k > d and self.df['stoch_k'].iloc[-2] < self.df['stoch_d'].iloc[-2] else
                         'bearish' if k < d and self.df['stoch_k'].iloc[-2] > self.df['stoch_d'].iloc[-2] else 'none'
        }

    def _calculate_atr(self, period=14):
        """Average True Range for volatility"""
        atr = AverageTrueRange(
            high=self.df['high'], low=self.df['low'],
            close=self.df['close'], window=period
        )
        self.df['atr'] = atr.average_true_range()
        
        current_atr = self.df['atr'].iloc[-1]
        avg_atr = self.df['atr'].rolling(50).mean().iloc[-1]

        self.signals['atr'] = {
            'value': round(current_atr, 4),
            'pct': round(current_atr / self.df['close'].iloc[-1] * 100, 2),
            'volatility': 'high' if current_atr > avg_atr * 1.5 else 'low' if current_atr < avg_atr * 0.5 else 'normal'
        }

    def _calculate_obv(self):
        """On-Balance Volume"""
        obv = OnBalanceVolumeIndicator(close=self.df['close'], volume=self.df['volume'])
        self.df['obv'] = obv.on_balance_volume()
        
        obv_trend = 'bullish' if self.df['obv'].iloc[-1] > self.df['obv'].iloc[-5] else 'bearish'
        
        # Divergence detection
        price_up = self.df['close'].iloc[-1] > self.df['close'].iloc[-10]
        obv_up = self.df['obv'].iloc[-1] > self.df['obv'].iloc[-10]
        
        divergence = 'none'
        if price_up and not obv_up:
            divergence = 'bearish_divergence'
        elif not price_up and obv_up:
            divergence = 'bullish_divergence'

        self.signals['obv'] = {
            'trend': obv_trend,
            'divergence': divergence
        }

    def _generate_signals(self):
        """Generate composite technical signal"""
        bullish_count = 0
        bearish_count = 0
        total = 0

        # RSI
        if self.signals['rsi']['signal'] == 'oversold':
            bullish_count += 1
        elif self.signals['rsi']['signal'] == 'overbought':
            bearish_count += 1
        total += 1

        # MACD
        if self.signals['macd']['signal'] == 'bullish':
            bullish_count += 1
        else:
            bearish_count += 1
        total += 1

        # Moving Averages trend
        if 'bullish' in self.signals['moving_averages']['trend']:
            bullish_count += 1
        elif 'bearish' in self.signals['moving_averages']['trend']:
            bearish_count += 1
        total += 1

        # Bollinger Bands
        if self.signals['bollinger_bands']['signal'] == 'oversold':
            bullish_count += 1
        elif self.signals['bollinger_bands']['signal'] == 'overbought':
            bearish_count += 1
        total += 1

        # OBV
        if self.signals['obv']['divergence'] == 'bullish_divergence':
            bullish_count += 1
        elif self.signals['obv']['divergence'] == 'bearish_divergence':
            bearish_count += 1
        total += 1

        score = (bullish_count - bearish_count) / total
        self.signals['composite'] = {
            'score': round(score, 2),
            'bullish_signals': bullish_count,
            'bearish_signals': bearish_count,
            'direction': 'bullish' if score > 0.2 else 'bearish' if score < -0.2 else 'neutral',
            'confidence': round(abs(score) * 100, 1)
        }

    def get_summary(self) -> dict:
        """Return complete analysis summary"""
        return {
            'engine': 'technical_analysis',
            'indicators': self.signals,
            'current_price': round(self.df['close'].iloc[-1], 4),
            'data_points': len(self.df)
        }
