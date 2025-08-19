#!/usr/bin/env python3
"""
Decision Engine for MISSÃO 5 - Automatic Pipeline Decisions
Implements automatic Approve/Retry/Review logic based on quality scores
"""

import logging
from typing import Dict, Tuple, Optional
from enum import Enum

logger = logging.getLogger(__name__)

class Decision(Enum):
    APPROVE = "approve"
    RETRY = "retry" 
    REVIEW = "review"
    REJECT = "reject"

class DecisionEngine:
    """
    Automatic decision engine for pipeline processing
    Based on quality scores and processing metrics
    """
    
    def __init__(self):
        # Quality score thresholds
        self.APPROVE_THRESHOLD = 0.75    # Auto-approve if score >= 0.75
        self.RETRY_THRESHOLD = 0.45      # Retry if score between 0.45-0.75
        self.REVIEW_THRESHOLD = 0.25     # Human review if score 0.25-0.45
        # Below 0.25 = auto-reject
        
        # Retry limits
        self.MAX_RETRIES = 2
        
        # Metrics weights for decision
        self.WEIGHTS = {
            'quality_score': 0.6,
            'structure_completeness': 0.2,
            'musical_content': 0.15,
            'technical_quality': 0.05
        }
    
    def make_decision(self, result: Dict, retry_count: int = 0) -> Tuple[Decision, str, Dict]:
        """
        Make automatic decision based on processing result
        
        Args:
            result: Processing result dictionary
            retry_count: Current retry count
            
        Returns:
            Tuple of (Decision, reason, metadata)
        """
        try:
            # Extract quality metrics
            quality_score = result.get('quality_score', 0.0)
            if quality_score is None:
                quality_score = 0.0
                
            metadata = result.get('quality_factors', {})
            
            # Calculate weighted score
            weighted_score = self._calculate_weighted_score(quality_score, metadata)
            
            # Check retry limit first
            if retry_count >= self.MAX_RETRIES:
                if weighted_score >= self.REVIEW_THRESHOLD:
                    return Decision.REVIEW, f"Max retries reached ({self.MAX_RETRIES}), needs human review", {
                        'weighted_score': weighted_score,
                        'retry_count': retry_count,
                        'final_attempt': True
                    }
                else:
                    return Decision.REJECT, f"Max retries reached, quality too low ({weighted_score:.3f})", {
                        'weighted_score': weighted_score,
                        'retry_count': retry_count,
                        'final_attempt': True
                    }
            
            # Make decision based on weighted score
            if weighted_score >= self.APPROVE_THRESHOLD:
                return Decision.APPROVE, f"High quality score ({weighted_score:.3f})", {
                    'weighted_score': weighted_score,
                    'auto_approved': True
                }
            
            elif weighted_score >= self.RETRY_THRESHOLD:
                return Decision.RETRY, f"Medium quality ({weighted_score:.3f}), retry with different parameters", {
                    'weighted_score': weighted_score,
                    'retry_recommended': True,
                    'suggested_improvements': self._suggest_improvements(result)
                }
            
            elif weighted_score >= self.REVIEW_THRESHOLD:
                return Decision.REVIEW, f"Low quality ({weighted_score:.3f}), needs human review", {
                    'weighted_score': weighted_score,
                    'human_review_required': True,
                    'review_priority': 'medium'
                }
            
            else:
                return Decision.REJECT, f"Very low quality ({weighted_score:.3f}), auto-reject", {
                    'weighted_score': weighted_score,
                    'auto_rejected': True,
                    'rejection_reason': 'quality_too_low'
                }
                
        except Exception as e:
            logger.error(f"Decision engine error: {e}")
            return Decision.REVIEW, f"Decision engine error: {e}", {
                'error': str(e),
                'fallback_decision': True
            }
    
    def _calculate_weighted_score(self, quality_score: float, factors: Dict) -> float:
        """Calculate weighted score based on multiple factors"""
        try:
            if not factors:
                return quality_score
            
            weighted_sum = 0.0
            total_weight = 0.0
            
            # Primary quality score
            weighted_sum += quality_score * self.WEIGHTS['quality_score']
            total_weight += self.WEIGHTS['quality_score']
            
            # Additional factors if available
            for factor, weight in self.WEIGHTS.items():
                if factor in factors:
                    weighted_sum += factors[factor] * weight
                    total_weight += weight
            
            # Normalize
            if total_weight > 0:
                return weighted_sum / total_weight
            else:
                return quality_score
                
        except Exception as e:
            logger.warning(f"Error calculating weighted score: {e}")
            return quality_score
    
    def _suggest_improvements(self, result: Dict) -> list:
        """Suggest improvements for retry attempts"""
        suggestions = []
        
        try:
            metrics = result.get('metrics', {})
            
            # Analyze common issues
            if metrics.get('notes_count', 0) < 10:
                suggestions.append("increase_sensitivity")
            
            if metrics.get('measures_count', 0) < 5:
                suggestions.append("improve_structure_detection")
            
            if not metrics.get('time_signatures'):
                suggestions.append("enhance_time_signature_detection")
                
            if metrics.get('complexity_score', 0) < 0.3:
                suggestions.append("boost_musical_content_extraction")
            
            # Default suggestions if none specific
            if not suggestions:
                suggestions.extend(["retry_with_different_parameters", "manual_preprocessing"])
                
        except Exception as e:
            logger.warning(f"Error generating suggestions: {e}")
            suggestions.append("manual_review_recommended")
        
        return suggestions
    
    def should_retry(self, result: Dict, retry_count: int) -> bool:
        """Quick check if should retry"""
        decision, _, _ = self.make_decision(result, retry_count)
        return decision == Decision.RETRY
    
    def get_decision_stats(self) -> Dict:
        """Get decision engine configuration stats"""
        return {
            'approve_threshold': self.APPROVE_THRESHOLD,
            'retry_threshold': self.RETRY_THRESHOLD,
            'review_threshold': self.REVIEW_THRESHOLD,
            'max_retries': self.MAX_RETRIES,
            'weights': self.WEIGHTS
        }
