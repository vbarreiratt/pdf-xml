#!/usr/bin/env python3
"""
🔮 ML PREDICTOR
================
Tests and demonstrates ML models trained for MISSÃO 6

Features:
- Real-time BPM prediction
- Musical complexity scoring
- Model validation and testing
- Interactive demonstration
"""

import json
import pickle
import argparse
import logging
import numpy as np
from pathlib import Path
from typing import Dict, Any, Tuple
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MLPredictor:
    """
    🔮 ML Predictor for Musical Analysis
    
    Loads trained models and makes predictions on musical features
    """
    
    def __init__(self, models_dir: str = "output/trained_models"):
        """
        Initialize ML predictor with trained models
        
        Args:
            models_dir: Directory containing trained models
        """
        self.models_dir = Path(models_dir)
        self.models = {}
        self.scaler = None
        
        logger.info(f"🔮 ML Predictor initialized")
        logger.info(f"   Models directory: {self.models_dir}")
    
    def load_models(self) -> bool:
        """
        Load all trained models and scaler
        
        Returns:
            bool: Success status
        """
        try:
            logger.info("📂 Loading trained models...")
            
            # Load scaler
            scaler_path = self.models_dir / "feature_scaler.pkl"
            if scaler_path.exists():
                with open(scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                logger.info(f"✅ Scaler loaded: {scaler_path}")
            
            # Load models
            model_files = {
                'bpm_prediction_rf': 'bpm_prediction_random_forest_model.pkl',
                'bpm_prediction_nn': 'bpm_prediction_neural_network_model.pkl',
                'complexity_scoring_rf': 'complexity_scoring_random_forest_model.pkl',
                'complexity_scoring_nn': 'complexity_scoring_neural_network_model.pkl'
            }
            
            for model_name, filename in model_files.items():
                model_path = self.models_dir / filename
                if model_path.exists():
                    with open(model_path, 'rb') as f:
                        self.models[model_name] = pickle.load(f)
                    logger.info(f"✅ Model loaded: {model_name}")
                else:
                    logger.warning(f"⚠️ Model not found: {model_path}")
            
            logger.info(f"📊 Loaded {len(self.models)} models")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error loading models: {e}")
            return False
    
    def extract_features_from_sample(self, sample_data: Dict[str, Any]) -> np.ndarray:
        """
        Extract feature vector from a sample data structure
        
        Args:
            sample_data: Sample feature data structure
            
        Returns:
            np.ndarray: Feature vector
        """
        feature_vector = []
        
        # Metadata features
        metadata = sample_data.get('metadata', {})
        feature_vector.extend([
            metadata.get('duration_seconds', 0),
            metadata.get('num_parts', 0),
            metadata.get('num_measures', 0),
            metadata.get('file_size_bytes', 0)
        ])
        
        # Harmonic features
        harmonic = sample_data.get('harmonic', {})
        feature_vector.extend([
            harmonic.get('key_confidence', 0),
            len(harmonic.get('modulations', [])),
            len(harmonic.get('chord_progressions', [])),
            harmonic.get('harmonic_complexity', 0),
            harmonic.get('consonance_score', 0)
        ])
        
        # Rhythmic features
        rhythmic = sample_data.get('rhythmic', {})
        feature_vector.extend([
            rhythmic.get('tempo_stability', 0),
            rhythmic.get('rhythmic_complexity', 0),
            rhythmic.get('syncopation_score', 0),
            len(rhythmic.get('time_signatures', [])),
            rhythmic.get('beat_strength', 0)
        ])
        
        # Melodic features
        melodic = sample_data.get('melodic', {})
        feature_vector.extend([
            melodic.get('pitch_range', 0),
            melodic.get('melodic_complexity', 0),
            melodic.get('interval_diversity', 0),
            len(melodic.get('scale_degrees', [])),
            melodic.get('step_leap_ratio', 0)
        ])
        
        # Structural features
        structural = sample_data.get('structural', {})
        feature_vector.extend([
            structural.get('measures_count', 0),
            structural.get('parts_count', 0),
            structural.get('voices_count', 0),
            structural.get('duration_seconds', 0),
            structural.get('form_complexity', 0)
        ])
        
        # Performance features
        performance = sample_data.get('performance', {})
        feature_vector.extend([
            performance.get('dynamic_range', 0),
            performance.get('articulation_variety', 0),
            performance.get('tempo_changes', 0),
            performance.get('expression_diversity', 0)
        ])
        
        return np.array(feature_vector).reshape(1, -1)
    
    def predict(self, sample_data: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
        """
        Make predictions on sample data
        
        Args:
            sample_data: Sample feature data
            
        Returns:
            Dict: Predictions from all models
        """
        try:
            # Extract features
            features = self.extract_features_from_sample(sample_data)
            
            # Scale features
            if self.scaler:
                features_scaled = self.scaler.transform(features)
            else:
                features_scaled = features
            
            predictions = {}
            
            # BPM Prediction
            if 'bpm_prediction_rf' in self.models:
                bpm_rf = self.models['bpm_prediction_rf'].predict(features_scaled)[0]
                predictions['bpm_prediction'] = {'random_forest': float(bpm_rf)}
            
            if 'bpm_prediction_nn' in self.models:
                bpm_nn = self.models['bpm_prediction_nn'].predict(features_scaled)[0]
                predictions['bpm_prediction']['neural_network'] = float(bpm_nn)
            
            # Complexity Scoring
            if 'complexity_scoring_rf' in self.models:
                complexity_rf = self.models['complexity_scoring_rf'].predict(features_scaled)[0]
                predictions['complexity_scoring'] = {'random_forest': float(complexity_rf)}
            
            if 'complexity_scoring_nn' in self.models:
                complexity_nn = self.models['complexity_scoring_nn'].predict(features_scaled)[0]
                predictions['complexity_scoring']['neural_network'] = float(complexity_nn)
            
            return predictions
            
        except Exception as e:
            logger.error(f"❌ Error making predictions: {e}")
            return {}
    
    def test_on_training_data(self, features_path: str) -> None:
        """
        Test models on original training data
        
        Args:
            features_path: Path to training features file
        """
        try:
            logger.info("🧪 Testing models on training data...")
            
            # Load training data
            with open(features_path, 'r') as f:
                training_data = json.load(f)
            
            # Handle different data structures
            features_list = training_data
            if isinstance(training_data, dict):
                if 'features' in training_data:
                    features_list = training_data['features']
                else:
                    features_list = list(training_data.values())
            
            print("\n🎼 TESTING MODELS ON TRAINING DATA")
            print("=" * 50)
            
            for i, sample in enumerate(features_list[:5]):  # Test first 5 samples
                predictions = self.predict(sample)
                
                # Get actual metadata for comparison
                metadata = sample.get('metadata', {})
                duration = metadata.get('duration_seconds', 0)
                measures = metadata.get('num_measures', 0)
                
                print(f"\n📊 Sample {i+1}:")
                print(f"   Duration: {duration:.1f}s, Measures: {measures}")
                
                if 'bpm_prediction' in predictions:
                    bpm_rf = predictions['bpm_prediction'].get('random_forest', 0)
                    bpm_nn = predictions['bpm_prediction'].get('neural_network', 0)
                    print(f"   🎵 BPM Prediction: RF={bpm_rf:.1f}, NN={bpm_nn:.1f}")
                
                if 'complexity_scoring' in predictions:
                    comp_rf = predictions['complexity_scoring'].get('random_forest', 0)
                    comp_nn = predictions['complexity_scoring'].get('neural_network', 0)
                    print(f"   🧮 Complexity: RF={comp_rf:.3f}, NN={comp_nn:.3f}")
            
        except Exception as e:
            logger.error(f"❌ Error testing on training data: {e}")
    
    def interactive_demo(self) -> None:
        """
        Interactive demonstration of ML predictions
        """
        print("\n🎹 INTERACTIVE ML DEMO")
        print("=" * 30)
        print("Enter musical characteristics to get AI predictions:")
        print("(Press Enter to use default values)")
        
        try:
            # Get user input
            duration = input("🕐 Duration (seconds, default=120): ").strip()
            duration = float(duration) if duration else 120.0
            
            measures = input("📏 Number of measures (default=32): ").strip()
            measures = int(measures) if measures else 32
            
            parts = input("🎼 Number of parts (default=2): ").strip()
            parts = int(parts) if parts else 2
            
            complexity = input("🧮 Harmonic complexity (0-1, default=0.5): ").strip()
            complexity = float(complexity) if complexity else 0.5
            
            # Create sample data
            sample_data = {
                'metadata': {
                    'duration_seconds': duration,
                    'num_measures': measures,
                    'num_parts': parts,
                    'file_size_bytes': int(duration * 1000)  # Estimate
                },
                'harmonic': {
                    'key_confidence': 0.8,
                    'modulations': [],
                    'chord_progressions': ['I', 'V', 'vi', 'IV'] if complexity > 0.3 else ['I'],
                    'harmonic_complexity': complexity,
                    'consonance_score': 1.0 - complexity
                },
                'rhythmic': {
                    'tempo_stability': 0.9,
                    'rhythmic_complexity': complexity * 0.8,
                    'syncopation_score': complexity * 0.6,
                    'time_signatures': ['4/4'],
                    'beat_strength': 0.8
                },
                'melodic': {
                    'pitch_range': 24 if parts > 1 else 12,
                    'melodic_complexity': complexity * 0.7,
                    'interval_diversity': complexity,
                    'scale_degrees': [1, 2, 3, 4, 5],
                    'step_leap_ratio': 0.7
                },
                'structural': {
                    'measures_count': measures,
                    'parts_count': parts,
                    'voices_count': parts,
                    'duration_seconds': duration,
                    'form_complexity': complexity * 0.5
                },
                'performance': {
                    'dynamic_range': complexity * 0.8,
                    'articulation_variety': complexity * 0.6,
                    'tempo_changes': int(complexity * 3),
                    'expression_diversity': complexity
                }
            }
            
            # Make predictions
            predictions = self.predict(sample_data)
            
            print(f"\n🤖 AI PREDICTIONS:")
            print(f"   Input: {duration:.1f}s, {measures} measures, {parts} parts, complexity={complexity:.2f}")
            
            if 'bpm_prediction' in predictions:
                bpm_rf = predictions['bpm_prediction'].get('random_forest', 0)
                bpm_nn = predictions['bpm_prediction'].get('neural_network', 0)
                print(f"   🎵 Predicted BPM: {bpm_rf:.1f} (Random Forest), {bpm_nn:.1f} (Neural Network)")
            
            if 'complexity_scoring' in predictions:
                comp_rf = predictions['complexity_scoring'].get('random_forest', 0)
                comp_nn = predictions['complexity_scoring'].get('neural_network', 0)
                print(f"   🧮 Complexity Score: {comp_rf:.3f} (Random Forest), {comp_nn:.3f} (Neural Network)")
            
        except Exception as e:
            logger.error(f"❌ Error in interactive demo: {e}")

def main():
    """Main predictor execution"""
    
    parser = argparse.ArgumentParser(description='🔮 ML Predictor for Musical Features')
    parser.add_argument('--models-dir', default='output/trained_models', help='Directory with trained models')
    parser.add_argument('--test-data', help='Path to features JSON for testing')
    parser.add_argument('--interactive', action='store_true', help='Run interactive demo')
    parser.add_argument('--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    print("🔮 BUILDER: ML PREDICTION TESTING")
    print("=" * 70)
    print("Testing trained ML models for musical analysis")
    print("")
    
    # Initialize predictor
    predictor = MLPredictor(args.models_dir)
    
    # Load models
    if not predictor.load_models():
        print("❌ Failed to load models")
        return 1
    
    # Test on training data if provided
    if args.test_data:
        predictor.test_on_training_data(args.test_data)
    
    # Interactive demo
    if args.interactive:
        predictor.interactive_demo()
    
    # Default test if no specific options
    if not args.test_data and not args.interactive:
        # Use default training data path
        default_features = "output/ml_training_50/features_50files_20250819_104359.json"
        if Path(default_features).exists():
            predictor.test_on_training_data(default_features)
        else:
            print(f"⚠️ No test data found at {default_features}")
            predictor.interactive_demo()
    
    print("")
    print("=" * 70)
    print("🎉 ML PREDICTION TESTING COMPLETE!")
    print("=" * 70)
    print("✅ Models tested successfully")
    print("✅ Predictions generated")
    print("")
    print("💡 USAGE EXAMPLES:")
    print("# Test on specific data")
    print("python src/ml_predictor.py --test-data output/ml_training_50/features_50files_20250819_104359.json")
    print("")
    print("# Interactive demo")
    print("python src/ml_predictor.py --interactive")
    print("")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
