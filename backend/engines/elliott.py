"""
Elliott Wave Analysis Engine
Identifies impulse waves (1-5) and corrective waves (A-B-C)
Detects wave counts, Fibonacci extensions, and reversal zones
"""
import numpy as np
import pandas as pd


class ElliottWaveAnalysis:
    """Elliott Wave pattern detection and forecasting"""

    # Fibonacci ratios for wave relationships
    FIB_RATIOS = {
        'wave2_retracement': [0.382, 0.5, 0.618, 0.786],
        'wave3_extension': [1.618, 2.0, 2.618],
        'wave4_retracement': [0.236, 0.382, 0.5],
        'wave5_extension': [0.618, 1.0, 1.618],
        'waveA_retracement': [0.382, 0.5, 0.618],
        'waveC_extension': [1.0, 1.272, 1.618]
    }

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.waves = []
        self.results = {}

    def calculate_all(self) -> dict:
        """Run complete Elliott Wave analysis"""
        pivots = self._find_pivots()
        self._identify_waves(pivots)
        self._calculate_fibonacci_levels()
        self._determine_current_wave()
        self._project_targets()
        return self.get_summary()

    def _find_pivots(self, left=5, right=5):
        """Find pivot highs and lows"""
        highs = self.df['high'].values
        lows = self.df['low'].values
        n = len(self.df)
        pivots = []

        for i in range(left, n - right):
            # Pivot High
            if highs[i] == max(highs[i - left:i + right + 1]):
                pivots.append({
                    'type': 'high',
                    'price': float(highs[i]),
                    'index': i,
                    'time': str(self.df.index[i])
                })
            # Pivot Low
            if lows[i] == min(lows[i - left:i + right + 1]):
                pivots.append({
                    'type': 'low',
                    'price': float(lows[i]),
                    'index': i,
                    'time': str(self.df.index[i])
                })

        # Sort by index
        pivots.sort(key=lambda x: x['index'])
        return pivots

    def _identify_waves(self, pivots):
        """Attempt to identify Elliott Wave patterns in pivot points"""
        if len(pivots) < 6:
            self.results['wave_count'] = 'insufficient_data'
            return

        # Alternate pivots (high-low-high-low...)
        alternating = []
        last_type = None
        for p in pivots:
            if p['type'] != last_type:
                alternating.append(p)
                last_type = p['type']

        if len(alternating) < 6:
            self.results['wave_count'] = 'insufficient_data'
            return

        # Try to identify impulse wave (5 waves)
        # Look at the last 6 alternating pivots
        recent = alternating[-8:] if len(alternating) >= 8 else alternating

        # Determine if we're looking at an uptrend or downtrend impulse
        if len(recent) >= 6:
            start = recent[0]
            end = recent[-1]
            
            if start['type'] == 'low':  # Potential bullish impulse
                self._check_bullish_impulse(recent)
            else:  # Potential bearish impulse
                self._check_bearish_impulse(recent)

    def _check_bullish_impulse(self, pivots):
        """Check for bullish 5-wave impulse structure"""
        waves = {}
        
        # Need at least: low(0), high(1), low(2), high(3), low(4), high(5)
        lows = [p for p in pivots if p['type'] == 'low']
        highs = [p for p in pivots if p['type'] == 'high']

        if len(lows) < 3 or len(highs) < 3:
            return

        # Wave 0 (start) -> Wave 1 (first high)
        wave_0 = lows[0]['price']
        wave_1 = highs[0]['price']
        wave_2 = lows[1]['price']
        wave_3 = highs[1]['price']
        wave_4 = lows[2]['price'] if len(lows) > 2 else None
        wave_5 = highs[2]['price'] if len(highs) > 2 else None

        # Elliott Wave Rules validation
        valid = True
        rules_met = []
        rules_broken = []

        # Rule 1: Wave 2 cannot retrace more than 100% of Wave 1
        if wave_2 < wave_0:
            valid = False
            rules_broken.append('Wave 2 retraces more than 100% of Wave 1')
        else:
            rules_met.append('Wave 2 retracement valid')

        # Rule 2: Wave 3 cannot be the shortest of 1, 3, 5
        wave1_size = wave_1 - wave_0
        wave3_size = wave_3 - wave_2
        
        if wave3_size < wave1_size * 0.5:
            rules_broken.append('Wave 3 too short')
        else:
            rules_met.append('Wave 3 length valid')

        # Rule 3: Wave 4 cannot overlap Wave 1 territory
        if wave_4 and wave_4 < wave_1:
            rules_broken.append('Wave 4 overlaps Wave 1')
        elif wave_4:
            rules_met.append('No Wave 1-4 overlap')

        # Calculate retracement ratios
        wave2_retrace = (wave_1 - wave_2) / (wave_1 - wave_0) if wave_1 != wave_0 else 0
        wave3_ext = wave3_size / wave1_size if wave1_size > 0 else 0
        wave4_retrace = (wave_3 - wave_4) / wave3_size if wave_4 and wave3_size > 0 else 0

        self.waves = {
            'type': 'bullish_impulse',
            'valid': valid and len(rules_broken) == 0,
            'wave_0': {'price': wave_0, 'time': lows[0].get('time')},
            'wave_1': {'price': wave_1, 'time': highs[0].get('time')},
            'wave_2': {'price': wave_2, 'time': lows[1].get('time')},
            'wave_3': {'price': wave_3, 'time': highs[1].get('time')},
            'wave_4': {'price': wave_4, 'time': lows[2].get('time') if len(lows) > 2 else None},
            'wave_5': {'price': wave_5, 'time': highs[2].get('time') if len(highs) > 2 else None},
            'ratios': {
                'wave2_retracement': round(wave2_retrace, 3),
                'wave3_extension': round(wave3_ext, 3),
                'wave4_retracement': round(wave4_retrace, 3)
            },
            'rules_met': rules_met,
            'rules_broken': rules_broken
        }

    def _check_bearish_impulse(self, pivots):
        """Check for bearish 5-wave impulse structure"""
        highs = [p for p in pivots if p['type'] == 'high']
        lows = [p for p in pivots if p['type'] == 'low']

        if len(lows) < 3 or len(highs) < 3:
            return

        wave_0 = highs[0]['price']
        wave_1 = lows[0]['price']
        wave_2 = highs[1]['price']
        wave_3 = lows[1]['price']
        wave_4 = highs[2]['price'] if len(highs) > 2 else None
        wave_5 = lows[2]['price'] if len(lows) > 2 else None

        valid = True
        rules_met = []
        rules_broken = []

        if wave_2 > wave_0:
            valid = False
            rules_broken.append('Wave 2 retraces more than 100%')
        else:
            rules_met.append('Wave 2 retracement valid')

        wave1_size = wave_0 - wave_1
        wave3_size = wave_2 - wave_3

        if wave3_size < wave1_size * 0.5:
            rules_broken.append('Wave 3 too short')
        else:
            rules_met.append('Wave 3 length valid')

        if wave_4 and wave_4 > wave_1:
            rules_broken.append('Wave 4 overlaps Wave 1')
        elif wave_4:
            rules_met.append('No Wave 1-4 overlap')

        wave2_retrace = (wave_2 - wave_1) / wave1_size if wave1_size > 0 else 0
        wave3_ext = wave3_size / wave1_size if wave1_size > 0 else 0

        self.waves = {
            'type': 'bearish_impulse',
            'valid': valid and len(rules_broken) == 0,
            'wave_0': {'price': wave_0, 'time': highs[0].get('time')},
            'wave_1': {'price': wave_1, 'time': lows[0].get('time')},
            'wave_2': {'price': wave_2, 'time': highs[1].get('time')},
            'wave_3': {'price': wave_3, 'time': lows[1].get('time')},
            'wave_4': {'price': wave_4, 'time': highs[2].get('time') if len(highs) > 2 else None},
            'wave_5': {'price': wave_5, 'time': lows[2].get('time') if len(lows) > 2 else None},
            'ratios': {
                'wave2_retracement': round(wave2_retrace, 3),
                'wave3_extension': round(wave3_ext, 3)
            },
            'rules_met': rules_met,
            'rules_broken': rules_broken
        }

    def _calculate_fibonacci_levels(self):
        """Calculate Fibonacci levels based on detected waves"""
        if not self.waves:
            self.results['fibonacci'] = {'levels': [], 'note': 'No valid waves detected'}
            return

        current_price = float(self.df['close'].iloc[-1])
        fib_levels = []

        if self.waves.get('wave_0') and self.waves.get('wave_3'):
            start = self.waves['wave_0']['price']
            end = self.waves['wave_3']['price']
            diff = end - start

            for ratio in [0.236, 0.382, 0.5, 0.618, 0.786, 1.0, 1.272, 1.618, 2.618]:
                level = start + diff * ratio if self.waves['type'] == 'bullish_impulse' else start - abs(diff) * ratio
                fib_levels.append({
                    'ratio': ratio,
                    'price': round(level, 4),
                    'is_support': level < current_price,
                    'distance_pct': round((level - current_price) / current_price * 100, 2)
                })

        self.results['fibonacci'] = {
            'levels': fib_levels,
            'based_on': f"{self.waves.get('type', 'unknown')} wave structure"
        }

    def _determine_current_wave(self):
        """Determine which wave the market is currently in"""
        if not self.waves:
            self.results['current_wave'] = {'wave': 'unknown', 'phase': 'undetected'}
            return

        current_price = float(self.df['close'].iloc[-1])
        wave_type = self.waves.get('type', '')

        if wave_type == 'bullish_impulse':
            if self.waves.get('wave_5') and current_price <= self.waves['wave_5']['price']:
                phase = 'correction_expected'
                current_wave = 'Post Wave 5 - ABC correction likely'
            elif self.waves.get('wave_4') and current_price >= self.waves['wave_4']['price']:
                phase = 'wave_5_in_progress'
                current_wave = 'Wave 5 in progress'
            elif self.waves.get('wave_3'):
                phase = 'wave_4_correction'
                current_wave = 'Wave 4 correction'
            else:
                phase = 'wave_3_or_earlier'
                current_wave = 'Early impulse wave'
        else:
            phase = 'bearish_structure'
            current_wave = 'Bearish impulse'

        self.results['current_wave'] = {
            'wave': current_wave,
            'phase': phase,
            'implication': 'Potential reversal soon' if 'correction' in phase else 'Trend continuation'
        }

    def _project_targets(self):
        """Project future targets based on wave analysis"""
        if not self.waves or not self.waves.get('valid'):
            self.results['projections'] = {'targets': [], 'note': 'No valid wave structure'}
            return

        targets = []
        
        if self.waves['type'] == 'bullish_impulse':
            wave1_size = self.waves['wave_1']['price'] - self.waves['wave_0']['price']
            wave3_start = self.waves['wave_2']['price']

            # Wave 5 targets (if in wave 5)
            if self.waves.get('wave_4'):
                wave4_price = self.waves['wave_4']['price']
                for ext in [0.618, 1.0, 1.618]:
                    target = wave4_price + wave1_size * ext
                    targets.append({
                        'label': f'Wave 5 target ({ext}x Wave 1)',
                        'price': round(target, 4),
                        'probability': 'high' if ext == 1.0 else 'medium'
                    })
        elif self.waves['type'] == 'bearish_impulse':
            wave1_size = self.waves['wave_0']['price'] - self.waves['wave_1']['price']
            
            if self.waves.get('wave_4'):
                wave4_price = self.waves['wave_4']['price']
                for ext in [0.618, 1.0, 1.618]:
                    target = wave4_price - wave1_size * ext
                    targets.append({
                        'label': f'Wave 5 target ({ext}x Wave 1)',
                        'price': round(target, 4),
                        'probability': 'high' if ext == 1.0 else 'medium'
                    })

        self.results['projections'] = {'targets': targets}

    def get_summary(self) -> dict:
        """Return complete Elliott Wave analysis"""
        return {
            'engine': 'elliott_wave',
            'waves': self.waves if self.waves else {'note': 'No clear wave structure detected'},
            'analysis': self.results,
            'current_price': round(float(self.df['close'].iloc[-1]), 4)
        }
