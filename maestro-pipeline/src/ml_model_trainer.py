#!/usr/bin/env python3
"""
🧠 ML MODEL TRAINER
====================
Trains machine learning models using extracted musical features for MISSÃO 6

Features:
- Multi-algorithm training (Random Forest, SVM, Neural Network)
- Cross-validation scoring
- Model persistence and evaluation
- Performance benchmarking
"""

import json
import pickle
import argparse
import logging
import numpy as np
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Any
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.svm import SVR, SVC
from sklearn.neural_network import MLPRegressor, MLPClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score, classification_report
import warnings
warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MLModelTrainer:
    """
    🧠 ML Model Trainer for Musical Feature Analysis
    
    Trains multiple ML models to predict:
    - BPM prediction (regression)
    - Genre classification
    - Composer identification
    - Musical complexity scoring
    """
    
    def __init__(self, features_path: str, output_dir: str = "output/trained_models"):
        """
        Initialize ML trainer with features data
        
        Args:
            features_path: Path to extracted features JSON
            output_dir: Directory to save trained models
        """
        self.features_path = Path(features_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.models = {}
        self.feature_data = None
        self.X = None
        self.y_targets = {}
        
        # Model configurations
        self.model_configs = {
            'bpm_prediction': {
                'type': 'regression',
                'models': {
                    'random_forest': RandomForestRegressor(n_estimators=100, random_state=42),
                    'neural_network': MLPRegressor(hidden_layer_sizes=(100, 50), random_state=42, max_iter=1000)
                }
            },
            'complexity_scoring': {
                'type': 'regression', 
                'models': {
                    'random_forest': RandomForestRegressor(n_estimators=50, random_state=42),
                    'neural_network': MLPRegressor(hidden_layer_sizes=(50,), random_state=42, max_iter=500)
                }
            }
        }
        
        logger.info(f"🧠 ML Model Trainer initialized")
        logger.info(f"   Features: {self.features_path}")
        logger.info(f"   Output: {self.output_dir}")
    
    def load_features(self) -> bool:
        """
        Load extracted musical features from JSON
        
        Returns:
            bool: Success status
        """
        try:
            logger.info(f"📊 Loading features from {self.features_path}")
            
            with open(self.features_path, 'r') as f:
                self.feature_data = json.load(f)
            
            logger.info(f"✅ Loaded {len(self.feature_data)} feature sets")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error loading features: {e}")
            return False
    
    def prepare_training_data(self) -> bool:
        """
        Prepare feature matrix and target variables for training
        
        Returns:
            bool: Success status
        """
        try:
            logger.info("🔧 Preparing training data...")
            
            # Extract features into matrix
            feature_vectors = []
            bpm_targets = []
            complexity_targets = []
            
            # Handle different data structures
            features_list = self.feature_data
            if isinstance(self.feature_data, dict):
                if 'features' in self.feature_data:
                    features_list = self.feature_data['features']
                else:
                    features_list = list(self.feature_data.values())
            
            for features in features_list:
                # Flatten all numerical features
                feature_vector = []
                
                # Metadata features
                metadata = features.get('metadata', {})
                feature_vector.extend([
                    metadata.get('duration_seconds', 0),
                    metadata.get('num_parts', 0),
                    metadata.get('num_measures', 0),
                    metadata.get('file_size_bytes', 0)
                ])
                
                # Harmonic features
                harmonic = features.get('harmonic', {})
                feature_vector.extend([
                    harmonic.get('key_confidence', 0),
                    len(harmonic.get('modulations', [])),
                    len(harmonic.get('chord_progressions', [])),
                    harmonic.get('harmonic_complexity', 0),
                    harmonic.get('consonance_score', 0)
                ])
                
                # Rhythmic features
                rhythmic = features.get('rhythmic', {})
                feature_vector.extend([
                    rhythmic.get('tempo_stability', 0),
                    rhythmic.get('rhythmic_complexity', 0),
                    rhythmic.get('syncopation_score', 0),
                    len(rhythmic.get('time_signatures', [])),
                    rhythmic.get('beat_strength', 0)
                ])
                
                # Melodic features
                melodic = features.get('melodic', {})
                feature_vector.extend([
                    melodic.get('pitch_range', 0),
                    melodic.get('melodic_complexity', 0),
                    melodic.get('interval_diversity', 0),
                    len(melodic.get('scale_degrees', [])),
                    melodic.get('step_leap_ratio', 0)
                ])
                
                # Structural features
                structural = features.get('structural', {})
                feature_vector.extend([
                    structural.get('measures_count', 0),
                    structural.get('parts_count', 0),
                    structural.get('voices_count', 0),
                    structural.get('duration_seconds', 0),
                    structural.get('form_complexity', 0)
                ])
                
                # Performance features
                performance = features.get('performance', {})
                feature_vector.extend([
                    performance.get('dynamic_range', 0),
                    performance.get('articulation_variety', 0),
                    performance.get('tempo_changes', 0),
                    performance.get('expression_diversity', 0)
                ])
                
                feature_vectors.append(feature_vector)
                
                # Target variables - estimate BPM from tempo or use default
                estimated_bpm = 120  # Default
                if rhythmic.get('estimated_bpm'):
                    estimated_bpm = rhythmic.get('estimated_bpm')
                elif metadata.get('tempo'):
                    # Try to parse tempo if it's a string
                    tempo_str = str(metadata.get('tempo', ''))
                    import re
                    bpm_match = re.search(r'(\d+)', tempo_str)
                    if bpm_match:
                        estimated_bpm = int(bpm_match.group(1))
                
                bpm_targets.append(estimated_bpm)
                
                # Calculate complexity score (0-1)
                complexity = (
                    min(harmonic.get('harmonic_complexity', 0), 1.0) * 0.3 +
                    min(rhythmic.get('rhythmic_complexity', 0), 1.0) * 0.3 +
                    min(melodic.get('melodic_complexity', 0), 1.0) * 0.4
                )
                complexity_targets.append(min(complexity, 1.0))
            
            # Convert to numpy arrays
            self.X = np.array(feature_vectors)
            self.y_targets = {
                'bpm_prediction': np.array(bpm_targets),
                'complexity_scoring': np.array(complexity_targets)
            }
            
            # Scale features
            self.X = self.scaler.fit_transform(self.X)
            
            logger.info(f"✅ Training data prepared:")
            logger.info(f"   Feature matrix: {self.X.shape}")
            logger.info(f"   Samples: {len(features_list)}")
            logger.info(f"   BPM targets: {len(self.y_targets['bpm_prediction'])}")
            logger.info(f"   Complexity targets: {len(self.y_targets['complexity_scoring'])}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error preparing training data: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False
    
    def train_models(self) -> Dict[str, Dict[str, float]]:
        """
        Train all configured ML models
        
        Returns:
            Dict: Training results and metrics
        """
        results = {}
        
        try:
            logger.info("🏋️ Starting model training...")
            
            for task_name, config in self.model_configs.items():
                logger.info(f"📈 Training {task_name} models...")
                
                y = self.y_targets[task_name]
                task_results = {}
                
                # Split data
                X_train, X_test, y_train, y_test = train_test_split(
                    self.X, y, test_size=0.2, random_state=42
                )
                
                for model_name, model in config['models'].items():
                    logger.info(f"   🤖 Training {model_name}...")
                    
                    # Train model
                    model.fit(X_train, y_train)
                    
                    # Predictions
                    y_pred = model.predict(X_test)
                    
                    # Evaluate
                    if config['type'] == 'regression':
                        mse = mean_squared_error(y_test, y_pred)
                        r2 = r2_score(y_test, y_pred)
                        
                        # Cross-validation
                        cv_scores = cross_val_score(model, self.X, y, cv=3, scoring='r2')
                        
                        task_results[model_name] = {
                            'mse': float(mse),
                            'r2': float(r2),
                            'cv_mean': float(cv_scores.mean()),
                            'cv_std': float(cv_scores.std())
                        }
                        
                        logger.info(f"      MSE: {mse:.4f}, R²: {r2:.4f}, CV: {cv_scores.mean():.4f}±{cv_scores.std():.4f}")
                    
                    # Save model
                    model_path = self.output_dir / f"{task_name}_{model_name}_model.pkl"
                    with open(model_path, 'wb') as f:
                        pickle.dump(model, f)
                    
                    logger.info(f"      💾 Model saved: {model_path}")
                
                results[task_name] = task_results
            
            # Save scaler
            scaler_path = self.output_dir / "feature_scaler.pkl"
            with open(scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)
            
            logger.info(f"💾 Feature scaler saved: {scaler_path}")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error training models: {e}")
            return {}
    
    def generate_report(self, results: Dict[str, Dict[str, float]]) -> str:
        """
        Generate training report
        
        Args:
            results: Training results
            
        Returns:
            str: Report file path
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_path = self.output_dir / f"training_report_{timestamp}.md"
            
            with open(report_path, 'w') as f:
                f.write(f"# ML Model Training Report\n")
                f.write(f"## Generated: {timestamp}\n\n")
                
                f.write(f"## Training Data Summary\n")
                f.write(f"- **Features Dataset**: {self.features_path.name}\n")
                f.write(f"- **Samples**: {len(self.feature_data)}\n")
                f.write(f"- **Feature Dimensions**: {self.X.shape[1]}\n")
                f.write(f"- **Training Tasks**: {len(self.model_configs)}\n\n")
                
                f.write(f"## Model Performance\n\n")
                
                for task_name, task_results in results.items():
                    f.write(f"### {task_name.replace('_', ' ').title()}\n\n")
                    
                    for model_name, metrics in task_results.items():
                        f.write(f"#### {model_name.replace('_', ' ').title()}\n")
                        
                        if 'r2' in metrics:
                            f.write(f"- **R² Score**: {metrics['r2']:.4f}\n")
                            f.write(f"- **MSE**: {metrics['mse']:.4f}\n")
                            f.write(f"- **Cross-Validation**: {metrics['cv_mean']:.4f} ± {metrics['cv_std']:.4f}\n")
                        
                        f.write(f"\n")
                    
                    f.write(f"\n")
                
                f.write(f"## Model Files\n\n")
                
                for task_name in self.model_configs.keys():
                    for model_name in self.model_configs[task_name]['models'].keys():
                        model_file = f"{task_name}_{model_name}_model.pkl"
                        f.write(f"- `{model_file}`\n")
                
                f.write(f"- `feature_scaler.pkl`\n\n")
                
                f.write(f"## Usage Commands\n\n")
                f.write(f"```python\n")
                f.write(f"# Load trained model\n")
                f.write(f"import pickle\n")
                f.write(f"with open('output/trained_models/bpm_prediction_random_forest_model.pkl', 'rb') as f:\n")
                f.write(f"    model = pickle.load(f)\n\n")
                f.write(f"# Load scaler\n")
                f.write(f"with open('output/trained_models/feature_scaler.pkl', 'rb') as f:\n")
                f.write(f"    scaler = pickle.load(f)\n\n")
                f.write(f"# Make predictions\n")
                f.write(f"scaled_features = scaler.transform(new_features)\n")
                f.write(f"prediction = model.predict(scaled_features)\n")
                f.write(f"```\n")
            
            logger.info(f"📄 Training report saved: {report_path}")
            return str(report_path)
            
        except Exception as e:
            logger.error(f"❌ Error generating report: {e}")
            return ""

def main():
    """Main training execution"""
    
    parser = argparse.ArgumentParser(description='🧠 ML Model Trainer for Musical Features')
    parser.add_argument('--features', required=True, help='Path to features JSON file')
    parser.add_argument('--output', default='output/trained_models', help='Output directory for models')
    parser.add_argument('--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    print("🧠 BUILDER: ML MODEL TRAINING")
    print("=" * 70)
    print("Training machine learning models from extracted musical features")
    print("")
    
    # Initialize trainer
    trainer = MLModelTrainer(args.features, args.output)
    
    # Load features
    if not trainer.load_features():
        print("❌ Failed to load features")
        return 1
    
    # Prepare training data
    if not trainer.prepare_training_data():
        print("❌ Failed to prepare training data")
        return 1
    
    # Train models
    print("🏋️ Training ML models...")
    results = trainer.train_models()
    
    if not results:
        print("❌ Training failed")
        return 1
    
    # Generate report
    report_path = trainer.generate_report(results)
    
    print("")
    print("=" * 70)
    print("🎉 ML MODEL TRAINING COMPLETE!")
    print("=" * 70)
    print(f"✅ {len(trainer.model_configs)} tasks trained")
    print(f"✅ {sum(len(task_results) for task_results in results.values())} models created")
    print(f"✅ Models saved to: {trainer.output_dir}")
    
    if report_path:
        print(f"📄 Training report: {report_path}")
    
    print("")
    print("💡 NEXT STEPS:")
    print("# Test model predictions")
    print("python src/ml_predictor.py --model output/trained_models/bpm_prediction_random_forest_model.pkl")
    print("")
    print("# Deploy for real-time inference")
    print("python src/ml_server.py --models-dir output/trained_models")
    print("")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
