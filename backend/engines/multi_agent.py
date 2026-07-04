"""
Multi-Agent Debate System
Simulates debate between AI agents (Bullish, Bearish, Macro Analyst)
to produce the most accurate consensus signal.
"""
import numpy as np
from datetime import datetime


class MultiAgentDebate:
    """Multi-agent debate system for signal consensus"""

    def __init__(self):
        self.agents = {}
        self.debate_log = []
        self.results = {}

    def run_debate(self, analysis_data: dict) -> dict:
        """Run a structured debate between agents"""
        # Initialize agents with their biases and analysis focus
        bullish_agent = self._create_bullish_agent(analysis_data)
        bearish_agent = self._create_bearish_agent(analysis_data)
        macro_agent = self._create_macro_agent(analysis_data)

        # Round 1: Initial positions
        round1 = {
            'bullish': bullish_agent,
            'bearish': bearish_agent,
            'macro': macro_agent
        }
        self.debate_log.append({'round': 1, 'positions': round1})

        # Round 2: Counter-arguments
        round2 = self._counter_arguments(round1)
        self.debate_log.append({'round': 2, 'adjustments': round2})

        # Round 3: Final positions after considering counter-arguments
        round3 = self._final_positions(round1, round2)
        self.debate_log.append({'round': 3, 'final': round3})

        # Consensus
        self._calculate_consensus(round3)
        return self.get_summary()

    def _create_bullish_agent(self, data: dict) -> dict:
        """Bullish agent focuses on positive signals"""
        score = 0
        arguments = []
        confidence = 50

        # Check technical signals
        tech = data.get('technical', {})
        if tech:
            indicators = tech.get('indicators', {})
            
            if indicators.get('rsi', {}).get('signal') == 'oversold':
                score += 2
                arguments.append('RSI in oversold territory - bounce expected')
                confidence += 10

            if indicators.get('macd', {}).get('signal') == 'bullish':
                score += 1.5
                arguments.append('MACD bullish signal/crossover')
                confidence += 8

            ma_trend = indicators.get('moving_averages', {}).get('trend', '')
            if 'bullish' in ma_trend:
                score += 2
                arguments.append(f'Moving average alignment: {ma_trend}')
                confidence += 10

        # Check SMC
        smc = data.get('smc', {})
        if smc:
            results = smc.get('results', {})
            structure = results.get('market_structure', {}).get('trend', '')
            if structure == 'bullish':
                score += 2
                arguments.append('Bullish market structure (HH, HL)')
                confidence += 10

            if results.get('structure_breaks', {}).get('choch'):
                choch = results['structure_breaks']['choch']
                if any('bullish' in c.get('type', '') for c in choch):
                    score += 2.5
                    arguments.append('Bullish Change of Character detected')
                    confidence += 12

        # Check on-chain
        onchain = data.get('onchain', {})
        if onchain:
            analysis = onchain.get('analysis', {})
            if analysis.get('exchange_flows', {}).get('signal') in ['accumulation', 'strong_accumulation']:
                score += 1.5
                arguments.append('Exchange outflows indicate accumulation')
                confidence += 8
            
            if analysis.get('whale_activity', {}).get('signal') == 'bullish':
                score += 1.5
                arguments.append('Whale accumulation detected')
                confidence += 8

        # Check intermarket
        intermarket = data.get('intermarket', {})
        if intermarket:
            analysis = intermarket.get('analysis', {})
            if analysis.get('dxy', {}).get('crypto_implication') == 'bullish':
                score += 1
                arguments.append('Weakening dollar supports crypto')
                confidence += 5

        confidence = min(95, confidence)

        return {
            'agent': 'Bullish Analyst',
            'position': 'LONG',
            'score': round(score, 1),
            'confidence': confidence,
            'arguments': arguments[:5],
            'conviction': 'strong' if score > 5 else 'moderate' if score > 2 else 'weak'
        }

    def _create_bearish_agent(self, data: dict) -> dict:
        """Bearish agent focuses on negative signals"""
        score = 0
        arguments = []
        confidence = 50

        # Check technical signals
        tech = data.get('technical', {})
        if tech:
            indicators = tech.get('indicators', {})
            
            if indicators.get('rsi', {}).get('signal') == 'overbought':
                score += 2
                arguments.append('RSI overbought - correction likely')
                confidence += 10

            if indicators.get('macd', {}).get('signal') == 'bearish':
                score += 1.5
                arguments.append('MACD bearish signal')
                confidence += 8

            ma_trend = indicators.get('moving_averages', {}).get('trend', '')
            if 'bearish' in ma_trend:
                score += 2
                arguments.append(f'Bearish MA alignment: {ma_trend}')
                confidence += 10

            if indicators.get('bollinger_bands', {}).get('signal') == 'overbought':
                score += 1
                arguments.append('Price at upper Bollinger Band')
                confidence += 5

        # Check SMC
        smc = data.get('smc', {})
        if smc:
            results = smc.get('results', {})
            structure = results.get('market_structure', {}).get('trend', '')
            if structure == 'bearish':
                score += 2
                arguments.append('Bearish market structure (LH, LL)')
                confidence += 10

        # Check on-chain
        onchain = data.get('onchain', {})
        if onchain:
            analysis = onchain.get('analysis', {})
            if analysis.get('exchange_flows', {}).get('signal') in ['distribution', 'strong_distribution']:
                score += 1.5
                arguments.append('Exchange inflows suggest selling pressure')
                confidence += 8

            if analysis.get('whale_activity', {}).get('signal') == 'bearish':
                score += 1.5
                arguments.append('Whale distribution detected')
                confidence += 8

        # Check black swan
        black_swan = data.get('black_swan', {})
        if black_swan:
            analysis = black_swan.get('analysis', {})
            risk = analysis.get('composite_risk', {}).get('risk_level', 'normal')
            if risk in ['warning', 'critical', 'black_swan']:
                score += 3
                arguments.append(f'Black Swan risk: {risk} - extreme caution needed')
                confidence += 15

        confidence = min(95, confidence)

        return {
            'agent': 'Bearish Analyst',
            'position': 'SHORT',
            'score': round(score, 1),
            'confidence': confidence,
            'arguments': arguments[:5],
            'conviction': 'strong' if score > 5 else 'moderate' if score > 2 else 'weak'
        }

    def _create_macro_agent(self, data: dict) -> dict:
        """Macro agent provides broader context"""
        score = 0  # Positive = bullish, negative = bearish
        arguments = []
        confidence = 50

        # Intermarket analysis
        intermarket = data.get('intermarket', {})
        if intermarket:
            analysis = intermarket.get('analysis', {})
            
            risk_env = analysis.get('risk_environment', {}).get('overall_risk', '')
            if risk_env == 'risk_on':
                score += 2
                arguments.append('Macro environment: Risk-On')
                confidence += 10
            elif risk_env == 'risk_off':
                score -= 2
                arguments.append('Macro environment: Risk-Off')
                confidence += 10

            dxy_impl = analysis.get('dxy', {}).get('crypto_implication', '')
            if dxy_impl == 'bullish':
                score += 1
                arguments.append('Dollar weakness supports crypto')
                confidence += 5
            elif dxy_impl == 'bearish':
                score -= 1
                arguments.append('Dollar strength pressures crypto')
                confidence += 5

        # Time cycles
        time_cycles = data.get('time_cycles', {})
        if time_cycles:
            analysis = time_cycles.get('analysis', {})
            turning_point = analysis.get('next_turning_point', {}).get('most_likely', {})
            if turning_point:
                candles_ahead = turning_point.get('candles_ahead', 999)
                if candles_ahead < 5:
                    arguments.append(f'Major cycle turning point in ~{candles_ahead} candles')
                    confidence += 10

        # Elliott Wave context
        elliott = data.get('elliott', {})
        if elliott:
            waves = elliott.get('waves', {})
            if waves.get('type') == 'bullish_impulse' and waves.get('valid'):
                score += 1
                arguments.append('Valid bullish Elliott impulse structure')
                confidence += 5
            elif waves.get('type') == 'bearish_impulse' and waves.get('valid'):
                score -= 1
                arguments.append('Valid bearish Elliott impulse structure')
                confidence += 5

        # MTF confluence
        mtf = data.get('mtf', {})
        if mtf:
            analysis = mtf.get('analysis', {})
            confluence = analysis.get('confluence', {})
            if confluence.get('quality') == 'strong':
                direction = analysis.get('signal', {}).get('direction', '')
                if direction == 'bullish':
                    score += 2
                    arguments.append('Strong multi-timeframe bullish confluence')
                    confidence += 12
                elif direction == 'bearish':
                    score -= 2
                    arguments.append('Strong multi-timeframe bearish confluence')
                    confidence += 12

        confidence = min(95, confidence)
        direction = 'LONG' if score > 1 else 'SHORT' if score < -1 else 'NEUTRAL'

        return {
            'agent': 'Macro Strategist',
            'position': direction,
            'score': round(score, 1),
            'confidence': confidence,
            'arguments': arguments[:5],
            'conviction': 'strong' if abs(score) > 3 else 'moderate' if abs(score) > 1 else 'weak'
        }

    def _counter_arguments(self, round1):
        """Each agent provides counter-arguments to others"""
        adjustments = {}

        bull_score = round1['bullish']['score']
        bear_score = round1['bearish']['score']
        macro_score = round1['macro']['score']

        # Bullish agent acknowledges bear concerns
        if bear_score > 4:
            adjustments['bullish'] = {
                'adjustment': -1,
                'reason': 'Acknowledging significant bearish signals',
                'revised_confidence': max(30, round1['bullish']['confidence'] - 15)
            }
        else:
            adjustments['bullish'] = {
                'adjustment': 0,
                'reason': 'Bearish case not compelling enough',
                'revised_confidence': round1['bullish']['confidence']
            }

        # Bearish agent acknowledges bull case
        if bull_score > 4:
            adjustments['bearish'] = {
                'adjustment': -1,
                'reason': 'Acknowledging strong bullish signals',
                'revised_confidence': max(30, round1['bearish']['confidence'] - 15)
            }
        else:
            adjustments['bearish'] = {
                'adjustment': 0,
                'reason': 'Bullish case not compelling',
                'revised_confidence': round1['bearish']['confidence']
            }

        # Macro agent stays objective
        adjustments['macro'] = {
            'adjustment': 0,
            'reason': 'Maintaining objective macro view',
            'revised_confidence': round1['macro']['confidence']
        }

        return adjustments

    def _final_positions(self, round1, round2):
        """Calculate final positions after debate"""
        final = {}

        for agent in ['bullish', 'bearish', 'macro']:
            original = round1[agent]
            adjustment = round2.get(agent, {})
            
            final[agent] = {
                'agent': original['agent'],
                'position': original['position'],
                'final_score': original['score'] + adjustment.get('adjustment', 0),
                'final_confidence': adjustment.get('revised_confidence', original['confidence']),
                'conviction': original['conviction'],
                'key_argument': original['arguments'][0] if original['arguments'] else 'No strong argument'
            }

        return final

    def _calculate_consensus(self, final_positions):
        """Calculate debate consensus"""
        bull = final_positions['bullish']
        bear = final_positions['bearish']
        macro = final_positions['macro']

        # Weighted voting (macro has tie-breaking power)
        bull_weighted = bull['final_score'] * (bull['final_confidence'] / 100)
        bear_weighted = bear['final_score'] * (bear['final_confidence'] / 100)
        macro_weighted = macro['final_score'] * (macro['final_confidence'] / 100) * 1.2  # Macro bonus

        # Net score
        if macro['position'] == 'LONG':
            net = bull_weighted - bear_weighted + abs(macro_weighted)
        elif macro['position'] == 'SHORT':
            net = bull_weighted - bear_weighted - abs(macro_weighted)
        else:
            net = bull_weighted - bear_weighted

        # Normalize
        max_possible = 10
        normalized = max(-1, min(1, net / max_possible))

        # Determine consensus
        if normalized > 0.3:
            consensus = 'BULLISH'
            action = 'LONG'
        elif normalized < -0.3:
            consensus = 'BEARISH'
            action = 'SHORT'
        else:
            consensus = 'NEUTRAL'
            action = 'WAIT'

        # Agreement level
        positions = [bull['position'], bear['position'], macro['position']]
        if positions.count('LONG') == 3:
            agreement = 'unanimous_bullish'
        elif positions.count('SHORT') == 3:
            agreement = 'unanimous_bearish'
        elif positions.count('LONG') >= 2:
            agreement = 'majority_bullish'
        elif positions.count('SHORT') >= 2:
            agreement = 'majority_bearish'
        else:
            agreement = 'divided'

        # Confidence
        avg_confidence = (bull['final_confidence'] + bear['final_confidence'] + macro['final_confidence']) / 3
        consensus_confidence = avg_confidence * abs(normalized)

        self.results['consensus'] = {
            'direction': consensus,
            'action': action,
            'score': round(normalized, 3),
            'confidence': round(consensus_confidence, 1),
            'agreement': agreement,
            'winning_arguments': self._get_winning_arguments(final_positions, consensus)
        }

        self.results['agents'] = final_positions
        self.results['debate_rounds'] = len(self.debate_log)

    def _get_winning_arguments(self, positions, consensus):
        """Get the strongest arguments supporting the consensus"""
        arguments = []
        
        if consensus == 'BULLISH':
            arguments.extend([positions['bullish'].get('key_argument', '')])
            if positions['macro']['position'] == 'LONG':
                arguments.append(positions['macro'].get('key_argument', ''))
        elif consensus == 'BEARISH':
            arguments.extend([positions['bearish'].get('key_argument', '')])
            if positions['macro']['position'] == 'SHORT':
                arguments.append(positions['macro'].get('key_argument', ''))
        else:
            arguments.append('No clear consensus - conflicting signals')

        return [a for a in arguments if a]

    def get_summary(self) -> dict:
        """Return complete debate results"""
        return {
            'engine': 'multi_agent_debate',
            'results': self.results
        }
