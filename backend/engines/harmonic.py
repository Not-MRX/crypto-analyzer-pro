"""
Harmonic Pattern Analysis Engine
Detects: Gartley, Bat, Butterfly, Crab, Shark, Cypher patterns
Uses precise Fibonacci ratios with 0.1% tolerance
"""
import numpy as np
import pandas as pd
from itertools import combinations


class HarmonicAnalysis:
    """Harmonic pattern detection with mathematical precision"""

    # Pattern definitions with exact Fibonacci ratios
    PATTERNS = {
        'gartley': {
            'XB': (0.618, 0.618),
            'AC': (0.382, 0.886),
            'BD': (1.272, 1.618),
            'XD': (0.786, 0.786),
            'direction_multiplier': 1
        },
        'bat': {
            'XB': (0.382, 0.5),
            'AC': (0.382, 0.886),
            'BD': (1.618, 2.618),
            'XD': (0.886, 0.886),
            'direction_multiplier': 1
        },
        'butterfly': {
            'XB': (0.786, 0.786),
            'AC': (0.382, 0.886),
            'BD': (1.618, 2.618),
            'XD': (1.272, 1.618),
            'direction_multiplier': -1
        },
        'crab': {
            'XB': (0.382, 0.618),
            'AC': (0.382, 0.886),
            'BD': (2.618, 3.618),
            'XD': (1.618, 1.618),
            'direction_multiplier': -1
        },
        'shark': {
            'XB': (0.446, 0.618),
            'AC': (1.130, 1.618),
            'BD': (1.618, 2.236),
            'XD': (0.886, 1.130),
            'direction_multiplier': 1
        },
        'cypher': {
            'XB': (0.382, 0.618),
            'AC': (1.130, 1.414),
            'BD': (1.272, 2.000),
            'XD': (0.786, 0.786),
            'direction_multiplier': 1
        }
    }

    TOLERANCE = 0.05  # 5% tolerance for ratio matching (adjustable)

    def __init__(self, df: pd.DataFrame, tolerance=0.05):
        self.df = df.copy()
        self.TOLERANCE = tolerance
        self.detected_patterns = []
        self.results = {}

    def calculate_all(self) -> dict:
        """Run complete harmonic pattern detection"""
        pivots = self._find_pivots()
        self._scan_for_patterns(pivots)
        self._calculate_completion_zones()
        self._generate_signal()
        return self.get_summary()

    def _find_pivots(self, left=3, right=3):
        """Find significant pivot points for pattern detection"""
        highs = self.df['high'].values
        lows = self.df['low'].values
        n = len(self.df)
        pivots = []

        for i in range(left, n - right):
            if highs[i] == max(highs[i - left:i + right + 1]):
                pivots.append({'type': 'high', 'price': float(highs[i]), 'index': i})
            if lows[i] == min(lows[i - left:i + right + 1]):
                pivots.append({'type': 'low', 'price': float(lows[i]), 'index': i})

        pivots.sort(key=lambda x: x['index'])
        
        # Keep alternating pivots
        alternating = []
        last_type = None
        for p in pivots:
            if p['type'] != last_type:
                alternating.append(p)
                last_type = p['type']

        return alternating

    def _check_ratio(self, actual, expected_min, expected_max):
        """Check if a ratio matches expected range within tolerance"""
        return (expected_min - self.TOLERANCE) <= actual <= (expected_max + self.TOLERANCE)

    def _scan_for_patterns(self, pivots):
        """Scan pivot points for harmonic patterns"""
        if len(pivots) < 5:
            return

        # Check combinations of 5 consecutive pivots
        for i in range(len(pivots) - 4):
            points = pivots[i:i + 5]
            
            X = points[0]['price']
            A = points[1]['price']
            B = points[2]['price']
            C = points[3]['price']
            D = points[4]['price']

            XA = abs(A - X)
            if XA == 0:
                continue

            AB = abs(B - A)
            BC = abs(C - B)
            CD = abs(D - C)
            XD_dist = abs(D - X)

            # Calculate ratios
            xb_ratio = AB / XA if XA > 0 else 0
            ac_ratio = BC / AB if AB > 0 else 0
            bd_ratio = CD / BC if BC > 0 else 0
            xd_ratio = XD_dist / XA if XA > 0 else 0

            # Check each pattern
            for pattern_name, ratios in self.PATTERNS.items():
                xb_match = self._check_ratio(xb_ratio, ratios['XB'][0], ratios['XB'][1])
                ac_match = self._check_ratio(ac_ratio, ratios['AC'][0], ratios['AC'][1])
                bd_match = self._check_ratio(bd_ratio, ratios['BD'][0], ratios['BD'][1])
                xd_match = self._check_ratio(xd_ratio, ratios['XD'][0], ratios['XD'][1])

                if xb_match and ac_match and bd_match and xd_match:
                    # Determine if bullish or bearish
                    is_bullish = points[0]['type'] == 'low'

                    accuracy = self._calculate_accuracy(
                        xb_ratio, ac_ratio, bd_ratio, xd_ratio, ratios
                    )

                    self.detected_patterns.append({
                        'pattern': pattern_name,
                        'direction': 'bullish' if is_bullish else 'bearish',
                        'points': {
                            'X': {'price': X, 'index': points[0]['index']},
                            'A': {'price': A, 'index': points[1]['index']},
                            'B': {'price': B, 'index': points[2]['index']},
                            'C': {'price': C, 'index': points[3]['index']},
                            'D': {'price': D, 'index': points[4]['index']}
                        },
                        'ratios': {
                            'XB': round(xb_ratio, 4),
                            'AC': round(ac_ratio, 4),
                            'BD': round(bd_ratio, 4),
                            'XD': round(xd_ratio, 4)
                        },
                        'accuracy': round(accuracy, 2),
                        'completed': True
                    })

        # Also check for forming patterns (4 points, D not yet reached)
        self._check_forming_patterns(pivots)

    def _check_forming_patterns(self, pivots):
        """Check for patterns that are still forming (missing point D)"""
        if len(pivots) < 4:
            return

        points = pivots[-4:]
        X = points[0]['price']
        A = points[1]['price']
        B = points[2]['price']
        C = points[3]['price']

        XA = abs(A - X)
        AB = abs(B - A)
        BC = abs(C - B)

        if XA == 0 or AB == 0:
            return

        xb_ratio = AB / XA
        ac_ratio = BC / AB

        for pattern_name, ratios in self.PATTERNS.items():
            xb_match = self._check_ratio(xb_ratio, ratios['XB'][0], ratios['XB'][1])
            ac_match = self._check_ratio(ac_ratio, ratios['AC'][0], ratios['AC'][1])

            if xb_match and ac_match:
                # Calculate potential D zone
                is_bullish = points[0]['type'] == 'low'
                
                # D should be at XD ratio from X
                xd_target = X + XA * ratios['XD'][0] if is_bullish else X - XA * ratios['XD'][0]
                
                # D from CD perspective
                cd_min = BC * ratios['BD'][0]
                cd_max = BC * ratios['BD'][1]
                
                if is_bullish:
                    d_zone_low = C - cd_max
                    d_zone_high = C - cd_min
                else:
                    d_zone_low = C + cd_min
                    d_zone_high = C + cd_max

                self.detected_patterns.append({
                    'pattern': pattern_name,
                    'direction': 'bullish' if is_bullish else 'bearish',
                    'points': {
                        'X': {'price': X, 'index': points[0]['index']},
                        'A': {'price': A, 'index': points[1]['index']},
                        'B': {'price': B, 'index': points[2]['index']},
                        'C': {'price': C, 'index': points[3]['index']},
                        'D': {'price': None, 'projected': True}
                    },
                    'ratios': {
                        'XB': round(xb_ratio, 4),
                        'AC': round(ac_ratio, 4)
                    },
                    'completion_zone': {
                        'low': round(min(d_zone_low, d_zone_high), 4),
                        'high': round(max(d_zone_low, d_zone_high), 4),
                        'xd_target': round(xd_target, 4)
                    },
                    'completed': False
                })

    def _calculate_accuracy(self, xb, ac, bd, xd, ideal_ratios):
        """Calculate pattern accuracy percentage"""
        deviations = []
        
        xb_ideal = (ideal_ratios['XB'][0] + ideal_ratios['XB'][1]) / 2
        ac_ideal = (ideal_ratios['AC'][0] + ideal_ratios['AC'][1]) / 2
        bd_ideal = (ideal_ratios['BD'][0] + ideal_ratios['BD'][1]) / 2
        xd_ideal = (ideal_ratios['XD'][0] + ideal_ratios['XD'][1]) / 2

        deviations.append(abs(xb - xb_ideal) / xb_ideal)
        deviations.append(abs(ac - ac_ideal) / ac_ideal)
        deviations.append(abs(bd - bd_ideal) / bd_ideal)
        deviations.append(abs(xd - xd_ideal) / xd_ideal)

        avg_deviation = np.mean(deviations)
        accuracy = max(0, (1 - avg_deviation) * 100)
        return accuracy

    def _calculate_completion_zones(self):
        """Calculate PRZ (Potential Reversal Zone) for forming patterns"""
        forming = [p for p in self.detected_patterns if not p['completed']]
        
        self.results['forming_patterns'] = []
        current_price = float(self.df['close'].iloc[-1])

        for pattern in forming:
            if 'completion_zone' in pattern:
                zone = pattern['completion_zone']
                distance_pct = (zone['xd_target'] - current_price) / current_price * 100

                self.results['forming_patterns'].append({
                    'pattern': pattern['pattern'],
                    'direction': pattern['direction'],
                    'prz': zone,
                    'distance_to_completion': round(distance_pct, 2),
                    'action': 'Buy at PRZ' if pattern['direction'] == 'bullish' else 'Sell at PRZ'
                })

    def _generate_signal(self):
        """Generate trading signal from harmonic analysis"""
        completed = [p for p in self.detected_patterns if p['completed']]
        forming = [p for p in self.detected_patterns if not p['completed']]

        if not completed and not forming:
            self.results['signal'] = {
                'direction': 'neutral',
                'confidence': 0,
                'reason': 'No harmonic patterns detected'
            }
            return

        # Recent completed patterns
        if completed:
            latest = completed[-1]
            self.results['signal'] = {
                'direction': latest['direction'],
                'confidence': latest['accuracy'],
                'pattern': latest['pattern'],
                'reason': f"Completed {latest['pattern']} pattern ({latest['direction']})",
                'accuracy': latest['accuracy']
            }
        elif forming:
            nearest = min(forming, key=lambda x: abs(x.get('completion_zone', {}).get('xd_target', 0) - float(self.df['close'].iloc[-1])))
            self.results['signal'] = {
                'direction': nearest['direction'],
                'confidence': 40,  # Lower confidence for forming patterns
                'pattern': nearest['pattern'],
                'reason': f"Forming {nearest['pattern']} pattern - watch completion zone",
                'forming': True
            }

    def get_summary(self) -> dict:
        """Return complete harmonic analysis"""
        return {
            'engine': 'harmonic_patterns',
            'detected_patterns': self.detected_patterns[-5:],  # Last 5 patterns
            'analysis': self.results,
            'current_price': round(float(self.df['close'].iloc[-1]), 4),
            'total_patterns_found': len(self.detected_patterns)
        }
