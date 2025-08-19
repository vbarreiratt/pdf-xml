"""
ML Training Data Manager for Maestro Pipeline
Manages training data collection from S3, feature extraction, and ML model preparation
"""

import os
import json
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
import asyncio
import concurrent.futures
from pathlib import Path

# Import pipeline components
from src.s3_manager import S3Manager
from src.pipeline import PipelineOrchestrator
from src.feature_extractor import MusicalFeatureExtractor
from src.performance_optimizer import get_performance_optimizer
import config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MLTrainingDataManager:
    """Manage ML training data collection and preparation"""
    
    def __init__(self, training_size: int = 50):
        """
        Initialize ML Training Data Manager
        
        Args:
            training_size: Number of files to process for initial training
        """
        self.training_size = training_size
        self.s3_manager = S3Manager()
        self.pipeline = PipelineOrchestrator()
        self.feature_extractor = MusicalFeatureExtractor(enable_caching=True)
        self.performance_optimizer = get_performance_optimizer()
        
        # Data storage paths
        self.data_dir = Path(config.PROJECT_ROOT) / "data" / "ml_training"
        self.features_dir = self.data_dir / "features"
        self.models_dir = Path(config.PROJECT_ROOT) / "data" / "models"
        
        # Create directories
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.features_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        # Training data tracking
        self.training_manifest = {
            'created_at': datetime.now().isoformat(),
            'target_size': training_size,
            'processed_files': [],
            'failed_files': [],
            'feature_summary': {},
            'training_ready': False
        }
        
        logger.info(f"MLTrainingDataManager initialized for {training_size} files")
    
    async def collect_training_data(self) -> Dict[str, Any]:
        """
        Collect and process training data from S3
        
        Returns:
            Dict with collection results and statistics
        """
        try:
            logger.info(f"Starting training data collection for {self.training_size} files")
            
            # Step 1: Get available PDFs from S3
            available_pdfs = await self._get_available_pdfs()
            if len(available_pdfs) < self.training_size:
                logger.warning(f"Only {len(available_pdfs)} PDFs available, requested {self.training_size}")
                self.training_size = len(available_pdfs)
            
            # Step 2: Select files for training
            selected_files = self._select_training_files(available_pdfs)
            
            # Step 3: Process files through pipeline (PDF → MusicXML)
            musicxml_files = await self._process_pdfs_to_musicxml(selected_files)
            
            # Step 4: Extract features from MusicXML files
            training_features = await self._extract_training_features(musicxml_files)
            
            # Step 5: Prepare training dataset
            dataset = self._prepare_training_dataset(training_features)
            
            # Step 6: Save training data
            self._save_training_data(dataset, training_features)
            
            # Update manifest
            self.training_manifest.update({
                'completed_at': datetime.now().isoformat(),
                'actual_size': len(training_features),
                'training_ready': True,
                'dataset_stats': self._calculate_dataset_stats(dataset)
            })
            
            result = {
                'success': True,
                'files_processed': len(training_features),
                'files_failed': len(self.training_manifest['failed_files']),
                'dataset_path': str(self.data_dir / "training_dataset.json"),
                'features_path': str(self.features_dir),
                'manifest': self.training_manifest
            }
            
            logger.info(f"Training data collection completed: {result['files_processed']} files processed")
            return result
            
        except Exception as e:
            logger.error(f"Error collecting training data: {e}")
            return {
                'success': False,
                'error': str(e),
                'files_processed': 0,
                'manifest': self.training_manifest
            }
    
    async def _get_available_pdfs(self) -> List[str]:
        """Get list of available PDF files from S3"""
        try:
            # List PDFs in S3 bucket
            pdf_files = self.s3_manager.list_files(prefix='pdf/')
            
            # Filter for actual PDF files
            pdf_files = [f for f in pdf_files if f.lower().endswith('.pdf')]
            
            logger.info(f"Found {len(pdf_files)} PDF files in S3")
            return pdf_files
            
        except Exception as e:
            logger.error(f"Error listing S3 files: {e}")
            return []
    
    def _select_training_files(self, available_files: List[str]) -> List[str]:
        """
        Select files for training based on diversity and quality
        
        Args:
            available_files: List of available PDF files
            
        Returns:
            List of selected files for training
        """
        try:
            # For initial implementation, select first N files
            # TODO: Implement intelligent selection based on metadata
            selected = available_files[:self.training_size]
            
            logger.info(f"Selected {len(selected)} files for training")
            return selected
            
        except Exception as e:
            logger.error(f"Error selecting training files: {e}")
            return available_files[:min(self.training_size, len(available_files))]
    
    async def _process_pdfs_to_musicxml(self, pdf_files: List[str]) -> List[str]:
        """
        Process PDF files through pipeline to generate MusicXML
        
        Args:
            pdf_files: List of PDF file paths in S3
            
        Returns:
            List of generated MusicXML file paths
        """
        musicxml_files = []
        failed_files = []
        
        # Use performance optimizer for batch sizing
        batch_size = self.performance_optimizer.optimize_batch_size('pdf_processing') if self.performance_optimizer else 3
        
        logger.info(f"Processing {len(pdf_files)} PDFs in batches of {batch_size}")
        
        for i in range(0, len(pdf_files), batch_size):
            batch = pdf_files[i:i+batch_size]
            
            # Process batch
            for pdf_file in batch:
                try:
                    logger.info(f"Processing PDF {len(musicxml_files)+len(failed_files)+1}/{len(pdf_files)}: {pdf_file}")
                    
                    # Download PDF from S3
                    local_pdf_path = await self._download_file_from_s3(pdf_file)
                    if not local_pdf_path:
                        failed_files.append({'file': pdf_file, 'error': 'Download failed'})
                        continue
                    
                    # Process through pipeline
                    result = await self._process_single_pdf(local_pdf_path)
                    if result['success'] and result.get('output_path'):
                        musicxml_files.append(result['output_path'])
                        self.training_manifest['processed_files'].append({
                            'pdf_file': pdf_file,
                            'musicxml_file': result['output_path'],
                            'quality_score': result.get('quality_score', 0.0),
                            'processed_at': datetime.now().isoformat()
                        })
                    else:
                        failed_files.append({
                            'file': pdf_file,
                            'error': result.get('error', 'Pipeline processing failed')
                        })
                        
                    # Cleanup local PDF
                    if os.path.exists(local_pdf_path):
                        os.remove(local_pdf_path)
                        
                except Exception as e:
                    logger.error(f"Error processing {pdf_file}: {e}")
                    failed_files.append({'file': pdf_file, 'error': str(e)})
            
            # Brief pause between batches
            if i + batch_size < len(pdf_files):
                await asyncio.sleep(1)
        
        self.training_manifest['failed_files'].extend(failed_files)
        
        logger.info(f"PDF processing completed: {len(musicxml_files)} successful, {len(failed_files)} failed")
        return musicxml_files
    
    async def _download_file_from_s3(self, s3_key: str) -> Optional[str]:
        """Download file from S3 to local temp directory"""
        try:
            # Create temp directory
            temp_dir = Path(config.PROJECT_ROOT) / "temp" / "ml_training"
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Local file path
            local_path = temp_dir / Path(s3_key).name
            
            # Download file
            success = self.s3_manager.download_file(s3_key, str(local_path))
            if success and local_path.exists():
                return str(local_path)
            else:
                return None
                
        except Exception as e:
            logger.error(f"Error downloading {s3_key}: {e}")
            return None
    
    async def _process_single_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """Process single PDF through pipeline"""
        try:
            # Use pipeline orchestrator
            result = self.pipeline.process_single_file(pdf_path)
            return result
            
        except Exception as e:
            logger.error(f"Error processing PDF {pdf_path}: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _extract_training_features(self, musicxml_files: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Extract features from MusicXML files for training
        
        Args:
            musicxml_files: List of MusicXML file paths
            
        Returns:
            Dict mapping file paths to extracted features
        """
        try:
            logger.info(f"Extracting features from {len(musicxml_files)} MusicXML files")
            
            # Use batch feature extraction with performance optimization
            features = self.feature_extractor.extract_features_batch(musicxml_files)
            
            # Filter out failed extractions
            successful_features = {}
            failed_extractions = []
            
            for file_path, feature_data in features.items():
                if 'error' not in feature_data:
                    successful_features[file_path] = feature_data
                else:
                    failed_extractions.append({
                        'file': file_path,
                        'error': feature_data['error']
                    })
            
            if failed_extractions:
                self.training_manifest['failed_files'].extend(failed_extractions)
                logger.warning(f"{len(failed_extractions)} feature extractions failed")
            
            logger.info(f"Feature extraction completed: {len(successful_features)} successful")
            return successful_features
            
        except Exception as e:
            logger.error(f"Error extracting training features: {e}")
            return {}
    
    def _prepare_training_dataset(self, features_data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """
        Prepare structured training dataset from extracted features
        
        Args:
            features_data: Dict of extracted features per file
            
        Returns:
            Structured training dataset
        """
        try:
            dataset = {
                'metadata': {
                    'created_at': datetime.now().isoformat(),
                    'num_samples': len(features_data),
                    'feature_version': '1.0.0',
                    'description': 'ML training dataset from Brazilian sheet music'
                },
                'samples': [],
                'feature_schema': {},
                'statistics': {}
            }
            
            # Process each file's features
            for file_path, features in features_data.items():
                try:
                    # Create sample record
                    sample = {
                        'id': self._generate_sample_id(file_path),
                        'source_file': file_path,
                        'features': self._flatten_features(features),
                        'metadata': features.get('metadata', {}),
                        'extraction_info': features.get('extraction_info', {})
                    }
                    
                    dataset['samples'].append(sample)
                    
                except Exception as e:
                    logger.warning(f"Error processing features for {file_path}: {e}")
                    continue
            
            # Generate feature schema
            if dataset['samples']:
                sample_features = dataset['samples'][0]['features']
                dataset['feature_schema'] = self._generate_feature_schema(sample_features)
            
            # Calculate dataset statistics
            dataset['statistics'] = self._calculate_dataset_stats(dataset)
            
            logger.info(f"Training dataset prepared with {len(dataset['samples'])} samples")
            return dataset
            
        except Exception as e:
            logger.error(f"Error preparing training dataset: {e}")
            return {'error': str(e)}
    
    def _flatten_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Flatten nested feature structure for ML consumption"""
        flattened = {}
        
        for category, category_features in features.items():
            if category in ['metadata', 'extraction_info']:
                continue  # Skip metadata for features
                
            if isinstance(category_features, dict):
                for feature_name, feature_value in category_features.items():
                    if isinstance(feature_value, (int, float, str, bool)):
                        flattened[f"{category}_{feature_name}"] = feature_value
                    elif isinstance(feature_value, dict):
                        # Flatten nested dicts
                        for sub_name, sub_value in feature_value.items():
                            if isinstance(sub_value, (int, float, str, bool)):
                                flattened[f"{category}_{feature_name}_{sub_name}"] = sub_value
                    elif isinstance(feature_value, list) and len(feature_value) > 0:
                        # Take first few elements of lists for features
                        if isinstance(feature_value[0], (int, float)):
                            for i, val in enumerate(feature_value[:5]):  # First 5 elements
                                flattened[f"{category}_{feature_name}_{i}"] = val
        
        return flattened
    
    def _generate_feature_schema(self, sample_features: Dict[str, Any]) -> Dict[str, str]:
        """Generate schema description for features"""
        schema = {}
        for feature_name, feature_value in sample_features.items():
            if isinstance(feature_value, bool):
                schema[feature_name] = 'boolean'
            elif isinstance(feature_value, int):
                schema[feature_name] = 'integer'
            elif isinstance(feature_value, float):
                schema[feature_name] = 'float'
            elif isinstance(feature_value, str):
                schema[feature_name] = 'string'
            else:
                schema[feature_name] = 'unknown'
        
        return schema
    
    def _calculate_dataset_stats(self, dataset: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate statistics for the dataset"""
        try:
            if not dataset.get('samples'):
                return {}
            
            stats = {
                'num_samples': len(dataset['samples']),
                'num_features': len(dataset['samples'][0]['features']) if dataset['samples'] else 0,
                'feature_types': {},
                'missing_values': {},
                'value_ranges': {}
            }
            
            # Analyze feature types and ranges
            if dataset['samples']:
                all_features = [sample['features'] for sample in dataset['samples']]
                
                # Collect all feature names
                all_feature_names = set()
                for features in all_features:
                    all_feature_names.update(features.keys())
                
                # Analyze each feature
                for feature_name in all_feature_names:
                    values = []
                    missing_count = 0
                    
                    for features in all_features:
                        if feature_name in features:
                            values.append(features[feature_name])
                        else:
                            missing_count += 1
                    
                    stats['missing_values'][feature_name] = missing_count
                    
                    if values:
                        # Determine feature type and range
                        first_value = values[0]
                        if isinstance(first_value, (int, float)):
                            stats['feature_types'][feature_name] = 'numeric'
                            numeric_values = [v for v in values if isinstance(v, (int, float))]
                            if numeric_values:
                                stats['value_ranges'][feature_name] = {
                                    'min': min(numeric_values),
                                    'max': max(numeric_values),
                                    'mean': sum(numeric_values) / len(numeric_values)
                                }
                        else:
                            stats['feature_types'][feature_name] = 'categorical'
                            unique_values = list(set(str(v) for v in values))
                            stats['value_ranges'][feature_name] = {
                                'unique_count': len(unique_values),
                                'top_values': unique_values[:10]  # Top 10 values
                            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error calculating dataset stats: {e}")
            return {'error': str(e)}
    
    def _generate_sample_id(self, file_path: str) -> str:
        """Generate unique ID for training sample"""
        return f"sample_{abs(hash(file_path))}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    def _save_training_data(self, dataset: Dict[str, Any], features_data: Dict[str, Dict[str, Any]]):
        """Save training data to files"""
        try:
            # Save main dataset
            dataset_path = self.data_dir / "training_dataset.json"
            with open(dataset_path, 'w', encoding='utf-8') as f:
                json.dump(dataset, f, indent=2, ensure_ascii=False)
            
            # Save individual feature files
            for file_path, features in features_data.items():
                feature_filename = f"features_{abs(hash(file_path))}.json"
                feature_path = self.features_dir / feature_filename
                with open(feature_path, 'w', encoding='utf-8') as f:
                    json.dump(features, f, indent=2, ensure_ascii=False)
            
            # Save manifest
            manifest_path = self.data_dir / "training_manifest.json"
            with open(manifest_path, 'w', encoding='utf-8') as f:
                json.dump(self.training_manifest, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Training data saved to {self.data_dir}")
            
        except Exception as e:
            logger.error(f"Error saving training data: {e}")
    
    def get_training_status(self) -> Dict[str, Any]:
        """Get current training data collection status"""
        return {
            'manifest': self.training_manifest,
            'data_directory': str(self.data_dir),
            'is_ready': self.training_manifest.get('training_ready', False),
            'files_processed': len(self.training_manifest.get('processed_files', [])),
            'files_failed': len(self.training_manifest.get('failed_files', []))
        }

# Async convenience function
async def collect_ml_training_data(training_size: int = 50) -> Dict[str, Any]:
    """
    Convenience function to collect ML training data
    
    Args:
        training_size: Number of files to process for training
        
    Returns:
        Collection results
    """
    manager = MLTrainingDataManager(training_size=training_size)
    return await manager.collect_training_data()

if __name__ == "__main__":
    import asyncio
    
    async def main():
        print("ML Training Data Manager Test")
        print("=" * 50)
        
        # Test with 5 files for quick validation
        manager = MLTrainingDataManager(training_size=5)
        
        print("Collecting training data...")
        result = await manager.collect_training_data()
        
        print(f"\nResults:")
        print(f"  Success: {result['success']}")
        print(f"  Files processed: {result.get('files_processed', 0)}")
        print(f"  Files failed: {result.get('files_failed', 0)}")
        
        if result['success']:
            print(f"  Dataset path: {result['dataset_path']}")
            print(f"  Features path: {result['features_path']}")
    
    # Run the test
    asyncio.run(main())
