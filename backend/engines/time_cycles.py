"""
Time & Cycle Analysis Engine
Identifies dominant time cycles, numerical patterns, and predicts
WHEN the next major price move is likely to occur.
Uses Fourier Transform, cycle detection, and time-based patterns.
"""
import numpy as np
import pandas as pd
from scipy import signal as scipy_signal
from scipy.fft import fft, fftfreq


class TimeCycleAnalysis:
    """Time cycle and numerical pattern analysis"""

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.results = {}

    def calculate_all(self) -> dict:
        """Run complete time cycle analysis"""
        self._detect_dominant_cycles()
        self._find_time_patterns()
        self._calculate_cycle_convergence()
        self._project_next_turning_point()
        return self.get_summary()

    def _detect_dominant_cycles(self):
        """Use FFT to detect dominant price cycles"""
        prices = self.df['close'].values
        n = len(prices)

        if n < 50:
            self.results['cycles'] = {'note': 'Insufficient data for cycle detection'}
            return

        # Detrend the price data
        detrended = prices - np.polyval(np.polyfit(range(n), prices, 1), range(n))

        # Apply Fourier Transform
        yf = fft(detrended)
        xf = fftfreq(n)

        # Get power spectrum (only positive frequencies)
        positive_mask = xf > 0
        freqs = xf[positive_mask]
        powers = 2.0 / n * np.abs(yf[positive_mask])

        # Find dominant cycles (top peaks in frequency domain)
        if len(powers) > 5:
            peak_indices = scipy_signal.find_peaks(powers, height=np.mean(powers))[0]
            
            if len(peak_indices) > 0:
                # Sort by power (amplitude)
                sorted_peaks = sorted(peak_indices, key=lambda i: powers[i], reverse=True)[:5]
                
                dominant_cycles = []
                for idx in sorted_peaks:
                    if freqs[idx] > 0:
                        period = int(1 / freqs[idx])
                        if 3 < period < n / 2:  # Reasonable cycle lengths
                            dominant_cycles.append({
                                'period': period,
                                'amplitude': round(float(powers[idx]), 4),
                                'strength': round(float(powers[idx] / powers.max() * 100), 1)
                            })

                self.results['cycles'] = {
                    'dominant': dominant_cycles[:3],
                    'primary_cycle': dominant_cycles[0] if dominant_cycles else None,
                    'analysis': f'Primary cycle: {dominant_cycles[0]["period"]} candles' if dominant_cycles else 'No clear cycle'
                }
            else:
                self.results['cycles'] = {'dominant': [], 'note': 'No clear dominant cycles'}
        else:
            self.results['cycles'] = {'dominant': [], 'note': 'Insufficient frequency resolution'}

    def _find_time_patterns(self):
        """Find recurring time-based patterns between significant moves"""
        highs = self.df['high'].values
        lows = self.df['low'].values
        n = len(self.df)

        # Find significant peaks and troughs
        peaks = scipy_signal.find_peaks(highs, distance=5, prominence=np.std(highs) * 0.5)[0]
        troughs = scipy_signal.find_peaks(-lows, distance=5, prominence=np.std(lows) * 0.5)[0]

        # Calculate time distances between peaks
        peak_distances = np.diff(peaks) if len(peaks) > 1 else []
        trough_distances = np.diff(troughs) if len(troughs) > 1 else []

        # Find common intervals
        time_patterns = {}
        
        if len(peak_distances) > 2:
            avg_peak_cycle = float(np.median(peak_distances))
            std_peak_cycle = float(np.std(peak_distances))
            time_patterns['peak_cycle'] = {
                'average_period': round(avg_peak_cycle, 1),
                'std_deviation': round(std_peak_cycle, 1),
                'consistency': round((1 - std_peak_cycle / avg_peak_cycle) * 100, 1) if avg_peak_cycle > 0 else 0,
                'last_peak_index': int(peaks[-1]),
                'next_expected': int(peaks[-1] + avg_peak_cycle)
            }

        if len(trough_distances) > 2:
            avg_trough_cycle = float(np.median(trough_distances))
            std_trough_cycle = float(np.std(trough_distances))
            time_patterns['trough_cycle'] = {
                'average_period': round(avg_trough_cycle, 1),
                'std_deviation': round(std_trough_cycle, 1),
                'consistency': round((1 - std_trough_cycle / avg_trough_cycle) * 100, 1) if avg_trough_cycle > 0 else 0,
                'last_trough_index': int(troughs[-1]),
                'next_expected': int(troughs[-1] + avg_trough_cycle)
            }

        # Fibonacci time zones
        if len(peaks) >= 2:
            last_peak = peaks[-1]
            second_last = peaks[-2]
            base_period = last_peak - second_last
            
            fib_times = [1, 2, 3, 5, 8, 13, 21, 34]
            fib_projections = []
            for f in fib_times:
                projected_index = last_peak + base_period * f / fib_times[0]
                if projected_index > n:
                    candles_away = int(projected_index - n)
                    fib_projections.append({
                        'fib_number': f,
                        'candles_from_now': candles_away
                    })

            time_patterns['fibonacci_time_zones'] = fib_projections[:5]

        self.results['time_patterns'] = time_patterns

    def _calculate_cycle_convergence(self):
        """Find where multiple cycles converge (high-probability reversal zones)"""
        cycles = self.results.get('cycles', {}).get('dominant', [])
        
        if not cycles:
            self.results['convergence'] = {'zones': [], 'note': 'No cycles to converge'}
            return

        n = len(self.df)
        # Project each cycle forward
        convergence_map = np.zeros(50)  # Next 50 candles

        for cycle in cycles:
            period = cycle['period']
            strength = cycle['strength'] / 100
            
            # Find last cycle point
            for future_candle in range(50):
                # Check if this candle is at a cycle point
                if (n + future_candle) % period == 0:
                    convergence_map[future_candle] += strength

        # Find peak convergence
        convergence_zones = []
        if convergence_map.max() > 0:
            peaks = scipy_signal.find_peaks(convergence_map, height=convergence_map.mean())[0]
            for p in peaks[:5]:
                convergence_zones.append({
                    'candles_ahead': int(p),
                    'convergence_strength': round(float(convergence_map[p]), 2),
                    'cycles_aligning': sum(1 for c in cycles if (n + p) % c['period'] < 2)
                })

        self.results['convergence'] = {
            'zones': convergence_zones,
            'strongest': convergence_zones[0] if convergence_zones else None
        }

    def _project_next_turning_point(self):
        """Project the most probable next turning point"""
        time_patterns = self.results.get('time_patterns', {})
        convergence = self.results.get('convergence', {})
        n = len(self.df)

        projections = []

        # From peak cycle
        if 'peak_cycle' in time_patterns:
            candles_to_next = time_patterns['peak_cycle']['next_expected'] - n
            if candles_to_next > 0:
                projections.append({
                    'source': 'peak_cycle',
                    'candles_ahead': candles_to_next,
                    'type': 'potential_high',
                    'confidence': time_patterns['peak_cycle']['consistency']
                })

        # From trough cycle
        if 'trough_cycle' in time_patterns:
            candles_to_next = time_patterns['trough_cycle']['next_expected'] - n
            if candles_to_next > 0:
                projections.append({
                    'source': 'trough_cycle',
                    'candles_ahead': candles_to_next,
                    'type': 'potential_low',
                    'confidence': time_patterns['trough_cycle']['consistency']
                })

        # From convergence
        if convergence.get('strongest'):
            projections.append({
                'source': 'cycle_convergence',
                'candles_ahead': convergence['strongest']['candles_ahead'],
                'type': 'major_turning_point',
                'confidence': min(convergence['strongest']['convergence_strength'] * 50, 90)
            })

        # Sort by confidence
        projections.sort(key=lambda x: x['confidence'], reverse=True)

        self.results['next_turning_point'] = {
            'projections': projections[:3],
            'most_likely': projections[0] if projections else None,
            'summary': f"Next major move expected in ~{projections[0]['candles_ahead']} candles" if projections else "No clear timing signal"
        }

    def get_summary(self) -> dict:
        """Return complete time cycle analysis"""
        return {
            'engine': 'time_cycles',
            'analysis': self.results,
            'current_price': round(float(self.df['close'].iloc[-1]), 4),
            'data_points': len(self.df)
        }
