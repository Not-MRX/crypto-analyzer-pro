"""Configuration for the Crypto Analyzer System"""
import os
from dotenv import load_dotenv

load_dotenv()

# Binance API
BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '')
BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY', '')

# Supported timeframes
TIMEFRAMES = ['1m', '5m', '15m', '1h', '4h', '1d', '1w']

# Default analysis parameters
DEFAULT_RSI_PERIOD = 14
DEFAULT_MACD_FAST = 12
DEFAULT_MACD_SLOW = 26
DEFAULT_MACD_SIGNAL = 9
DEFAULT_ATR_PERIOD = 14
DEFAULT_MA_PERIODS = [20, 50, 100, 200]

# Harmonic pattern tolerances
HARMONIC_TOLERANCE = 0.001  # 0.1% precision

# Elliott Wave parameters
ELLIOTT_MIN_WAVE_SIZE = 0.02  # 2% minimum move for wave detection

# SMC parameters
SMC_ORDER_BLOCK_LOOKBACK = 50
SMC_FVG_MIN_SIZE = 0.001  # Minimum FVG size as percentage

# Black Swan detection
BLACK_SWAN_VOLUME_THRESHOLD = 3.0  # Standard deviations
BLACK_SWAN_VOLATILITY_THRESHOLD = 4.0

# Multi-Agent Debate
DEBATE_ROUNDS = 3

# Risk Management
MAX_RISK_PER_TRADE = 0.02  # 2% max risk
DEFAULT_RR_RATIO = 2.0  # Risk:Reward ratio
