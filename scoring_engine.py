#!/usr/bin/env python3
"""
Scoring Engine Module
Implements the multiobjective paper scoring and ranking algorithm
"""

import re
import numpy as np
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
import math
from collections import defaultdict
import logging

@dataclass
class ScoringConfig:
    """Configuration για scoring parameters"""
    title_weight: float = 3.0
    abstract_weight: float = 1.0
    category_weight: float = 0.5
    relevance_threshold: float = 4.0
    novelty_baseline: float = 2.0
    tool_baseline: float = 2.0
    reproducibility_baseline: float = 2.0
    impact_relevance_weight: float = 0.6
    impact_tool_weight: float = 0.4

class ScoringEngine:
    """
    Multiobjective scoring engine για paper evaluation.
    Υλοποιεί το 5-dimensional scoring system: Relevance, Novelty, Tool Value, Reproducibility, Impact
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Keyword patterns για novelty detection
        self.novelty_keywords = [
            'novel', 'new', 'first', 'breakthrough', 'innovative', 'pioneering',
            'unprecedented', 'original', 'state-of-the-art', 'cutting-edge',
            'ground-breaking', 'revolutionary', 'seminal'
        ]
        
        # Tool value indicators
        self.tool_keywords = [
            'code', 'implementation', 'software', 'algorithm', 'method',
            'framework', 'library', 'package', 'tool', 'system',
            'platform', 'open source', 'github', 'reproducible'
        ]
        
        # Reproducibility indicators
        self.reproducibility_keywords = [
            'code', 'github', 'implementation', 'reproducible', 'replication',
            'open source', 'data', 'dataset', 'benchmark', 'evaluation',
            'experiment', 'validation', 'comparison', 'ablation'
        ]
        
        # High-impact venues and collaboration patterns
        self.impact_indicators = [
            'collaboration', 'multi-institutional', 'international',
            'large-scale', 'comprehensive', 'extensive', 'systematic'
        ]
    
    def score_papers(self, papers: List, config: Dict) -> List[Dict]:
        """
        Main scoring function - επιστρέφει sorted list of evaluated papers
        """
        scoring_config = ScoringConfig(
            title_weight=config.get('weights', {}).get('title_weight', 3.0),
            abstract_weight=config.get('weights', {}).get('abstract_weight', 1.0),
            category_weight=config.get('weights', {}).get('category_weight', 0.5),
            relevance_threshold=config.get('weights', {}).get('relevance_threshold', 4.0)
        )
        
        evaluated_papers = []
        
        for paper in papers:
            # Step 1: Calculate filter-based relevance scores
            filter_scores = self._calculate_filter_scores(paper, config['filters'], scoring_config)
            
            # Step 2: Calculate 5-dimensional scores
            overall_scores = self._calculate_overall_scores(paper, filter_scores, scoring_config)
            
            # Step 3: Create evaluation entry
            evaluation = {
                'paper': paper,
                'filter_scores': filter_scores,
                'overall_scores': overall_scores,
                'total_relevance': max(filter_scores.values()) if filter_scores.values() else 0.0,
                'composite_score': self._calculate_composite_score(overall_scores)
            }
            
            evaluated_papers.append(evaluation)
        
        # Sort by composite score (primary) and relevance (secondary)
        evaluated_papers.sort(
            key=lambda x: (x['composite_score'], x['total_relevance']), 
            reverse=True
        )
        
        return evaluated_papers
    
    def _calculate_filter_scores(self, paper, filters: Dict, config: ScoringConfig) -> Dict[str, float]:
        """Calculate relevance scores για κάθε research filter"""
        scores = {}
        
        # Prepare text για analysis
        title_text = paper.title.lower() if paper.title else ""
        abstract_text = paper.abstract.lower() if paper.abstract else ""
        category_text = paper.category.lower() if paper.category else ""
        
        for filter_name, keywords in filters.items():
            score = 0.0
            
            # Keyword matching με weighted contributions
            for keyword in keywords:
                keyword_lower = keyword.lower()
                
                # Title matches (highest weight)
                if keyword_lower in title_text:
                    score += config.title_weight
                
                # Abstract matches
                elif keyword_lower in abstract_text:
                    # Contextual weighting - phrases in key sentences get bonus
                    sentences = abstract_text.split('.')
                    for sentence in sentences:
                        if keyword_lower in sentence:
                            # Bonus for sentences with method/result indicators
                            if any(indicator in sentence for indicator in ['propose', 'introduce', 'develop', 'show', 'demonstrate', 'achieve']):
                                score += config.abstract_weight * 1.5
                            else:
                                score += config.abstract_weight
                            break
                
                # Category matches (lowest weight)
                elif keyword_lower in category_text:
                    score += config.category_weight
            
            # Normalize and cap score
            scores[filter_name] = min(score, 5.0)
        
        return scores
    
    def _calculate_overall_scores(self, paper, filter_scores: Dict, config: ScoringConfig) -> Dict[str, float]:
        """Calculate 5-dimensional evaluation scores"""
        
        # 1. RELEVANCE: Maximum filter score
        relevance = max(filter_scores.values()) if filter_scores.values() else 0.0
        
        # 2. NOVELTY: Base score + novelty indicators
        novelty = config.novelty_baseline
        text = f"{paper.title} {paper.abstract}".lower()
        
        novelty_matches = sum(1 for keyword in self.novelty_keywords if keyword in text)
        novelty += min(novelty_matches * 0.5, 3.0)  # Cap novelty boost
        
        # Bonus for "first", "new", "novel" in title
        title_novelty_bonus = sum(0.5 for keyword in ['first', 'new', 'novel'] if keyword in paper.title.lower())
        novelty += title_novelty_bonus
        
        novelty = min(novelty, 5.0)
        
        # 3. TOOL VALUE: Practical implementation potential
        tool_value = config.tool_baseline
        
        tool_matches = sum(1 for keyword in self.tool_keywords if keyword in text)
        tool_value += min(tool_matches * 0.4, 2.5)
        
        # Bonus για specific technical contributions
        technical_patterns = [
            r'algorithm\s+\w+', r'method\s+\w+', r'framework\s+\w+',
            r'approach\s+\w+', r'technique\s+\w+', r'system\s+\w+'
        ]
        
        for pattern in technical_patterns:
            if re.search(pattern, text):
                tool_value += 0.3
                break
        
        tool_value = min(tool_value, 5.0)
        
        # 4. REPRODUCIBILITY: Code and data availability indicators
        reproducibility = config.reproducibility_baseline
        
        # Check comments για code availability
        comments_text = paper.comments.lower() if paper.comments else ""
        
        # Strong indicators
        if any(indicator in comments_text for indicator in ['code', 'github', 'implementation']):
            reproducibility += 2.0
        elif any(indicator in text for indicator in ['github', 'code available', 'open source']):
            reproducibility += 1.5
        elif any(indicator in text for indicator in ['dataset', 'data available', 'benchmark']):
            reproducibility += 1.0
        
        # Methodology clarity bonus
        methodology_indicators = ['experiment', 'evaluation', 'comparison', 'ablation', 'analysis']
        methodology_score = sum(0.2 for indicator in methodology_indicators if indicator in text)
        reproducibility += min(methodology_score, 1.0)
        
        reproducibility = min(reproducibility, 5.0)
        
        # 5. IMPACT: Weighted combination of relevance and tool value
        impact = (relevance * config.impact_relevance_weight + 
                 tool_value * config.impact_tool_weight)
        
        # Impact modifiers
        impact_modifiers = 0.0
        
        # Multi-disciplinary bonus
        if len([score for score in filter_scores.values() if score > 0]) >= 2:
            impact_modifiers += 0.3
        
        # Scale/scope indicators
        scale_keywords = ['large-scale', 'comprehensive', 'extensive', 'systematic', 'multi-']
        scale_bonus = sum(0.2 for keyword in scale_keywords if keyword in text)
        impact_modifiers += min(scale_bonus, 0.6)
        
        impact = min(impact + impact_modifiers, 5.0)
        
        return {
            'relevance': round(relevance, 1),
            'novelty': round(novelty, 1),
            'tool_value': round(tool_value, 1),
            'reproducibility': round(reproducibility, 1),
            'impact': round(impact, 1)
        }
    
    def _calculate_composite_score(self, scores: Dict[str, float]) -> float:
        """Calculate weighted composite score για overall ranking"""
        weights = {
            'relevance': 0.30,      # Highest weight - domain relevance
            'impact': 0.25,         # Expected contribution
            'tool_value': 0.20,     # Practical utility  
            'novelty': 0.15,        # Innovation factor
            'reproducibility': 0.10 # Scientific rigor
        }
        
        composite = sum(scores[dimension] * weights[dimension] for dimension in weights)
        return round(composite, 2)
    
    def get_priority_classification(self, evaluated_papers: List[Dict], config: ScoringConfig) -> Dict:
        """Classify papers into priority categories"""
        threshold = config.relevance_threshold
        
        priority_a = [p for p in evaluated_papers if p['total_relevance'] >= threshold]
        priority_b = [p for p in evaluated_papers if 3.0 <= p['total_relevance'] < threshold]
        priority_c = [p for p in evaluated_papers if 2.0 <= p['total_relevance'] < 3.0]
        watchlist = [p for p in evaluated_papers if p['total_relevance'] < 2.0]
        
        return {
            'priority_a': priority_a,
            'priority_b': priority_b, 
            'priority_c': priority_c,
            'watchlist': watchlist
        }
    
    def generate_insights(self, evaluated_papers: List[Dict]) -> Dict:
        """Generate analytical insights από το scoring process"""
        if not evaluated_papers:
            return {}
        
        # Score distributions
        relevance_scores = [p['total_relevance'] for p in evaluated_papers]
        composite_scores = [p['composite_score'] for p in evaluated_papers]
        
        # Filter analysis
        filter_performance = defaultdict(list)
        for paper in evaluated_papers:
            for filter_name, score in paper['filter_scores'].items():
                if score > 0:
                    filter_performance[filter_name].append(score)
        
        # Top categories analysis
        category_scores = defaultdict(list)
        for paper in evaluated_papers:
            category = paper['paper'].category or 'unknown'
            category_scores[category].append(paper['total_relevance'])
        
        insights = {
            'total_papers': len(evaluated_papers),
            'score_statistics': {
                'relevance': {
                    'mean': np.mean(relevance_scores),
                    'std': np.std(relevance_scores),
                    'max': np.max(relevance_scores),
                    'min': np.min(relevance_scores)
                },
                'composite': {
                    'mean': np.mean(composite_scores),
                    'std': np.std(composite_scores),
                    'max': np.max(composite_scores),
                    'min': np.min(composite_scores)
                }
            },
            'filter_effectiveness': {
                name: {
                    'matches': len(scores),
                    'avg_score': np.mean(scores),
                    'max_score': np.max(scores)
                }
                for name, scores in filter_performance.items()
            },
            'category_performance': {
                category: {
                    'count': len(scores),
                    'avg_relevance': np.mean(scores),
                    'max_relevance': np.max(scores)
                }
                for category, scores in category_scores.items()
                if len(scores) >= 2  # Minimum 2 papers για meaningful stats
            }
        }
        
        return insights
    
    def explain_scoring(self, paper_evaluation: Dict) -> Dict:
        """Provide detailed explanation για paper scoring"""
        paper = paper_evaluation['paper']
        filter_scores = paper_evaluation['filter_scores']
        overall_scores = paper_evaluation['overall_scores']
        
        explanation = {
            'paper_id': paper.arxiv_id,
            'title': paper.title,
            'total_relevance': paper_evaluation['total_relevance'],
            'composite_score': paper_evaluation['composite_score'],
            'filter_breakdown': {},
            'scoring_rationale': {}
        }
        
        # Filter breakdown
        for filter_name, score in filter_scores.items():
            if score > 0:
                explanation['filter_breakdown'][filter_name] = {
                    'score': score,
                    'contributing_keywords': self._find_matching_keywords(paper, filter_name)
                }
        
        # Scoring rationale για κάθε dimension
        text = f"{paper.title} {paper.abstract}".lower()
        
        explanation['scoring_rationale'] = {
            'relevance': f"Maximum filter score: {overall_scores['relevance']}",
            'novelty': f"Base {self.scoring_config.novelty_baseline} + novelty indicators in text",
            'tool_value': f"Base {self.scoring_config.tool_baseline} + technical implementation potential",
            'reproducibility': f"Base {self.scoring_config.reproducibility_baseline} + code/data availability indicators",
            'impact': f"Weighted combination of relevance ({overall_scores['relevance']}) and tool value ({overall_scores['tool_value']})"
        }
        
        return explanation
    
    def _find_matching_keywords(self, paper, filter_name: str) -> List[str]:
        """Find which keywords matched για specific filter"""
        # This would need access to the original filters config
        # For now, return empty list
        return []
    
    def optimize_thresholds(self, evaluated_papers: List[Dict], target_priority_a_count: int = 6) -> Dict:
        """Optimize threshold values για desired priority distribution"""
        if not evaluated_papers:
            return {}
        
        relevance_scores = sorted([p['total_relevance'] for p in evaluated_papers], reverse=True)
        
        # Find optimal threshold για target Priority A count
        if len(relevance_scores) >= target_priority_a_count:
            optimal_threshold = relevance_scores[target_priority_a_count - 1]
        else:
            optimal_threshold = min(relevance_scores)
        
        return {
            'recommended_threshold': optimal_threshold,
            'current_distribution': {
                'above_threshold': len([s for s in relevance_scores if s >= optimal_threshold]),
                'total_papers': len(relevance_scores)
            }
        }
