#!/usr/bin/env python3
"""
🔄 AUTO-MELHORAMENTO CONTÍNUO
=============================
Sistema de aprendizagem automática que se integra ao pipeline principal

Features:
- Detecção automática de novos arquivos MusicXML
- Extração de features incremental  
- Re-treinamento automático de modelos
- Aprendizagem contínua sem intervenção manual
- Monitoramento de performance dos modelos
"""

import json
import pickle
import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import sys
import os
import glob
import hashlib

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from feature_extractor import FeatureExtractor
from ml_model_trainer import MLModelTrainer
from ml_predictor import MLPredictor
import config

class ContinuousLearningSystem:
    """
    🧠 Sistema de Aprendizagem Contínua
    
    Integra-se ao pipeline para:
    1. Detectar novos arquivos MusicXML
    2. Extrair features automaticamente
    3. Re-treinar modelos quando necessário
    4. Manter performance atualizada
    """
    
    def __init__(self, 
                 xml_directory: str = "output",
                 ml_output_dir: str = "output/ml_continuous",
                 model_dir: str = "output/trained_models",
                 min_new_files: int = 10,
                 max_retrain_interval_hours: int = 24):
        
        self.xml_directory = Path(xml_directory)
        self.ml_output_dir = Path(ml_output_dir)
        self.model_dir = Path(model_dir)
        self.min_new_files = min_new_files
        self.max_retrain_interval = timedelta(hours=max_retrain_interval_hours)
        
        # Ensure directories exist
        self.ml_output_dir.mkdir(parents=True, exist_ok=True)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        self.feature_extractor = FeatureExtractor()
        self.ml_trainer = MLModelTrainer()
        self.ml_predictor = MLPredictor()
        
        # State tracking
        self.state_file = self.ml_output_dir / "learning_state.json"
        self.processed_files_file = self.ml_output_dir / "processed_files.json"
        
        # Configure logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Load state
        self.load_state()
    
    def load_state(self):
        """Carregar estado do sistema de aprendizagem"""
        try:
            if self.state_file.exists():
                with open(self.state_file, 'r') as f:
                    self.state = json.load(f)
            else:
                self.state = {
                    'last_training': None,
                    'model_version': 1,
                    'total_files_processed': 0,
                    'last_performance': {},
                    'training_history': []
                }
            
            if self.processed_files_file.exists():
                with open(self.processed_files_file, 'r') as f:
                    self.processed_files = set(json.load(f))
            else:
                self.processed_files = set()
                
        except Exception as e:
            self.logger.error(f"Error loading state: {e}")
            self.state = {
                'last_training': None,
                'model_version': 1,
                'total_files_processed': 0,
                'last_performance': {},
                'training_history': []
            }
            self.processed_files = set()
    
    def save_state(self):
        """Salvar estado do sistema"""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2, default=str)
            
            with open(self.processed_files_file, 'w') as f:
                json.dump(list(self.processed_files), f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving state: {e}")
    
    def detect_new_files(self) -> List[Path]:
        """Detectar novos arquivos MusicXML não processados"""
        xml_files = list(self.xml_directory.glob("*.mxl")) + list(self.xml_directory.glob("*.xml"))
        
        new_files = []
        for xml_file in xml_files:
            file_hash = self._get_file_hash(xml_file)
            if file_hash not in self.processed_files:
                new_files.append(xml_file)
        
        self.logger.info(f"🔍 Detected {len(new_files)} new files out of {len(xml_files)} total")
        return new_files
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Gerar hash único para arquivo"""
        hasher = hashlib.md5()
        hasher.update(str(file_path.name).encode())
        hasher.update(str(file_path.stat().st_size).encode())
        hasher.update(str(file_path.stat().st_mtime).encode())
        return hasher.hexdigest()
    
    async def extract_features_from_new_files(self, new_files: List[Path]) -> Dict:
        """Extrair features de novos arquivos"""
        if not new_files:
            return {'success': True, 'files_processed': 0, 'features': []}
        
        self.logger.info(f"🎵 Extracting features from {len(new_files)} new files...")
        
        all_features = []
        processed_count = 0
        
        for xml_file in new_files:
            try:
                self.logger.info(f"Processing: {xml_file.name}")
                
                # Extract features
                features = await self._extract_features_async(xml_file)
                
                if features:
                    all_features.append({
                        'file': xml_file.name,
                        'features': features,
                        'timestamp': datetime.now().isoformat()
                    })
                    
                    # Mark as processed
                    file_hash = self._get_file_hash(xml_file)
                    self.processed_files.add(file_hash)
                    processed_count += 1
                    
                    self.logger.info(f"✅ {xml_file.name}: {len(features)} features extracted")
                
            except Exception as e:
                self.logger.error(f"❌ Error processing {xml_file.name}: {e}")
        
        # Save features
        if all_features:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            features_file = self.ml_output_dir / f"features_continuous_{timestamp}.json"
            
            with open(features_file, 'w') as f:
                json.dump(all_features, f, indent=2)
            
            self.logger.info(f"💾 Features saved to: {features_file}")
        
        return {
            'success': True,
            'files_processed': processed_count,
            'features': all_features,
            'features_file': features_file if all_features else None
        }
    
    async def _extract_features_async(self, xml_file: Path) -> Dict:
        """Extrair features de forma assíncrona"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self.feature_extractor.extract_all_features, str(xml_file)
        )
    
    def should_retrain_models(self, new_files_count: int) -> Tuple[bool, str]:
        """Determinar se modelos devem ser retreinados"""
        reasons = []
        
        # Critério 1: Número mínimo de novos arquivos
        if new_files_count >= self.min_new_files:
            reasons.append(f"Min files threshold reached ({new_files_count} >= {self.min_new_files})")
        
        # Critério 2: Tempo desde último treinamento
        if self.state['last_training']:
            last_training = datetime.fromisoformat(self.state['last_training'])
            time_since_training = datetime.now() - last_training
            if time_since_training > self.max_retrain_interval:
                reasons.append(f"Max time interval exceeded ({time_since_training} > {self.max_retrain_interval})")
        else:
            reasons.append("No previous training found")
        
        # Critério 3: Performance degradation (se implementado)
        # Aqui poderia adicionar lógica para detectar queda de performance
        
        should_retrain = len(reasons) > 0
        reason_str = "; ".join(reasons) if reasons else "No retraining needed"
        
        return should_retrain, reason_str
    
    async def retrain_models_with_new_data(self) -> Dict:
        """Re-treinar modelos com todos os dados disponíveis"""
        self.logger.info("🧠 Starting model retraining with expanded dataset...")
        
        try:
            # Collect all feature files
            feature_files = list(self.ml_output_dir.glob("features_*.json"))
            
            if not feature_files:
                return {'success': False, 'error': 'No feature files found'}
            
            # Combine all features
            all_features = []
            for feature_file in feature_files:
                try:
                    with open(feature_file, 'r') as f:
                        features_data = json.load(f)
                        if isinstance(features_data, list):
                            all_features.extend(features_data)
                        else:
                            all_features.append(features_data)
                except Exception as e:
                    self.logger.warning(f"Could not load {feature_file}: {e}")
            
            if not all_features:
                return {'success': False, 'error': 'No features data found'}
            
            # Save combined dataset
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            combined_file = self.ml_output_dir / f"features_combined_{timestamp}.json"
            
            with open(combined_file, 'w') as f:
                json.dump(all_features, f, indent=2)
            
            self.logger.info(f"📊 Combined dataset: {len(all_features)} samples")
            
            # Train models
            training_result = await self._train_models_async(str(combined_file))
            
            if training_result.get('success', False):
                # Update state
                self.state['last_training'] = datetime.now().isoformat()
                self.state['model_version'] += 1
                self.state['total_files_processed'] = len(all_features)
                self.state['last_performance'] = training_result.get('performance', {})
                self.state['training_history'].append({
                    'timestamp': datetime.now().isoformat(),
                    'samples': len(all_features),
                    'performance': training_result.get('performance', {})
                })
                
                self.save_state()
                
                self.logger.info(f"🎉 Model retraining completed successfully!")
                self.logger.info(f"   Model version: {self.state['model_version']}")
                self.logger.info(f"   Total samples: {len(all_features)}")
                
                return {
                    'success': True,
                    'model_version': self.state['model_version'],
                    'samples_trained': len(all_features),
                    'performance': training_result.get('performance', {}),
                    'combined_file': str(combined_file)
                }
            else:
                return {'success': False, 'error': 'Model training failed'}
                
        except Exception as e:
            self.logger.error(f"Error during model retraining: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _train_models_async(self, features_file: str) -> Dict:
        """Treinar modelos de forma assíncrona"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._train_models_sync, features_file
        )
    
    def _train_models_sync(self, features_file: str) -> Dict:
        """Treinar modelos (versão síncrona)"""
        try:
            # Use o ML trainer existente
            result = self.ml_trainer.train_from_features_file(
                features_file, 
                output_dir=str(self.model_dir),
                verbose=True
            )
            return {'success': True, 'performance': result}
        except Exception as e:
            self.logger.error(f"Model training error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def run_continuous_learning_cycle(self) -> Dict:
        """
        🔄 Ciclo principal de aprendizagem contínua
        
        Executa:
        1. Detecção de novos arquivos
        2. Extração de features
        3. Avaliação da necessidade de retreinar
        4. Re-treinamento se necessário
        """
        self.logger.info("🚀 Starting continuous learning cycle...")
        
        cycle_start = datetime.now()
        
        # 1. Detect new files
        new_files = self.detect_new_files()
        
        if not new_files:
            self.logger.info("✅ No new files detected. Cycle complete.")
            return {
                'success': True,
                'new_files': 0,
                'features_extracted': 0,
                'models_retrained': False,
                'reason': 'No new files'
            }
        
        # 2. Extract features from new files
        feature_result = await self.extract_features_from_new_files(new_files)
        
        if not feature_result['success']:
            return {
                'success': False,
                'error': 'Feature extraction failed',
                'new_files': len(new_files)
            }
        
        # 3. Check if retraining is needed
        should_retrain, retrain_reason = self.should_retrain_models(
            feature_result['files_processed']
        )
        
        retrain_result = None
        if should_retrain:
            self.logger.info(f"🔄 Retraining triggered: {retrain_reason}")
            retrain_result = await self.retrain_models_with_new_data()
        else:
            self.logger.info(f"⏸️ Retraining skipped: {retrain_reason}")
        
        # Update processed files state
        self.save_state()
        
        cycle_end = datetime.now()
        cycle_time = (cycle_end - cycle_start).total_seconds()
        
        result = {
            'success': True,
            'cycle_time_seconds': cycle_time,
            'new_files': len(new_files),
            'features_extracted': feature_result['files_processed'],
            'models_retrained': should_retrain and retrain_result and retrain_result.get('success', False),
            'retrain_reason': retrain_reason,
            'state': self.state.copy()
        }
        
        if retrain_result:
            result['retrain_result'] = retrain_result
        
        self.logger.info(f"🏁 Continuous learning cycle completed in {cycle_time:.1f}s")
        
        return result
    
    def get_system_status(self) -> Dict:
        """Obter status atual do sistema de aprendizagem"""
        new_files = self.detect_new_files()
        should_retrain, retrain_reason = self.should_retrain_models(len(new_files))
        
        return {
            'system_version': '1.0',
            'state': self.state.copy(),
            'new_files_detected': len(new_files),
            'total_processed_files': len(self.processed_files),
            'should_retrain': should_retrain,
            'retrain_reason': retrain_reason,
            'last_cycle': datetime.now().isoformat()
        }


async def main():
    """Função principal para teste do sistema"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Sistema de Aprendizagem Contínua")
    parser.add_argument('--run-cycle', action='store_true', help='Executar ciclo de aprendizagem')
    parser.add_argument('--status', action='store_true', help='Mostrar status do sistema')
    parser.add_argument('--xml-dir', default='output', help='Diretório dos arquivos MusicXML')
    parser.add_argument('--min-files', type=int, default=10, help='Mínimo de arquivos para retreinar')
    
    args = parser.parse_args()
    
    # Initialize system
    learning_system = ContinuousLearningSystem(
        xml_directory=args.xml_dir,
        min_new_files=args.min_files
    )
    
    if args.status:
        status = learning_system.get_system_status()
        print("📊 CONTINUOUS LEARNING STATUS")
        print("=" * 50)
        print(f"Model Version: {status['state']['model_version']}")
        print(f"Total Files Processed: {status['total_processed_files']}")
        print(f"New Files Detected: {status['new_files_detected']}")
        print(f"Should Retrain: {status['should_retrain']}")
        print(f"Retrain Reason: {status['retrain_reason']}")
        if status['state']['last_training']:
            print(f"Last Training: {status['state']['last_training']}")
        return
    
    if args.run_cycle:
        result = await learning_system.run_continuous_learning_cycle()
        print("🔄 CONTINUOUS LEARNING CYCLE RESULT")
        print("=" * 50)
        print(f"Success: {result['success']}")
        print(f"New Files: {result['new_files']}")
        print(f"Features Extracted: {result['features_extracted']}")
        print(f"Models Retrained: {result['models_retrained']}")
        print(f"Cycle Time: {result.get('cycle_time_seconds', 0):.1f}s")
        return
    
    # Default: show help
    parser.print_help()


if __name__ == "__main__":
    asyncio.run(main())
