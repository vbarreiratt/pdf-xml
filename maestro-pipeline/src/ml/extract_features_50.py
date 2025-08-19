#!/usr/bin/env python3
"""
BUILDER: ML Feature Extraction for 50-File Training Dataset
Extract features from MusicXML files and prepare for ML training
"""

import asyncio
import sys
import os
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# Add to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class MLFeatureExtractor50:
    """Extract ML features from 50 MusicXML files"""
    
    def __init__(self):
        self.output_dir = Path("./output")
        self.ml_output_dir = Path("./output/ml_training_50")
        self.ml_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        self.feature_extractor = None
        self.performance_optimizer = None
        
    def setup_ml_components(self):
        """Setup ML components"""
        try:
            # Import performance optimizer
            from src.performance_optimizer import PerformanceOptimizer
            self.performance_optimizer = PerformanceOptimizer(
                cache_size_mb=200,  # Increased for 50 files
                profiling_interval=30
            )
            print("✅ Performance Optimizer initialized (200MB cache)")
            
            # Import feature extractor  
            from src.feature_extractor import MusicalFeatureExtractor
            self.feature_extractor = MusicalFeatureExtractor(enable_caching=True)
            print("✅ Feature Extractor initialized")
            
            return True
            
        except Exception as e:
            print(f"❌ ML components setup failed: {e}")
            return False
    
    def find_musicxml_files(self, target_count: int = 50) -> List[Path]:
        """Find all MusicXML files up to target count"""
        print(f"🔍 Searching for up to {target_count} MusicXML files...")
        
        musicxml_files = []
        
        # Search patterns
        patterns = ['*.mxl', '*.xml', '*.musicxml']
        
        for pattern in patterns:
            for file in self.output_dir.glob(f"**/{pattern}"):
                if len(musicxml_files) >= target_count:
                    break
                # Skip if already in list (avoid duplicates)
                if file not in musicxml_files:
                    musicxml_files.append(file)
        
        print(f"✅ Found {len(musicxml_files)} MusicXML files")
        return musicxml_files[:target_count]
    
    def extract_features_from_file(self, musicxml_path: Path) -> Optional[Dict]:
        """Extract features from single MusicXML file"""
        try:
            if not self.feature_extractor:
                return None
            
            features = self.feature_extractor.extract_all_features(str(musicxml_path))
            
            if 'error' not in features:
                return features
            else:
                return None
                
        except Exception as e:
            print(f"❌ Feature extraction failed for {musicxml_path.name}: {e}")
            return None
    
    async def process_musicxml_batch(self, files: List[Path], batch_size: int = 10) -> Dict:
        """Process MusicXML files in batches"""
        print(f"\n🎯 Processing {len(files)} MusicXML files in batches of {batch_size}")
        
        training_data = {
            'processed_files': [],
            'extracted_features': [],
            'errors': [],
            'total_size_mb': 0,
            'processing_time': 0
        }
        
        start_time = datetime.now()
        
        # Process in batches
        for batch_start in range(0, len(files), batch_size):
            batch_end = min(batch_start + batch_size, len(files))
            batch_files = files[batch_start:batch_end]
            
            print(f"\n📦 Batch {batch_start//batch_size + 1}: Processing files {batch_start+1}-{batch_end}")
            
            for i, musicxml_path in enumerate(batch_files):
                file_index = batch_start + i + 1
                print(f"  🎵 {file_index}/{len(files)}: {musicxml_path.name}")
                
                try:
                    # Get file info
                    file_size = musicxml_path.stat().st_size
                    size_mb = file_size / 1024 / 1024
                    training_data['total_size_mb'] += size_mb
                    
                    # Extract features
                    features = self.extract_features_from_file(musicxml_path)
                    if not features:
                        training_data['errors'].append(f"Feature extraction failed: {musicxml_path.name}")
                        print(f"    ❌ Feature extraction failed")
                        continue
                    
                    print(f"    ✅ Features extracted ({size_mb:.2f}MB)")
                    
                    # Store results
                    file_result = {
                        'filename': musicxml_path.name,
                        'path': str(musicxml_path),
                        'features': features,
                        'size_mb': size_mb,
                        'processed_at': datetime.now().isoformat(),
                        'batch': batch_start//batch_size + 1
                    }
                    
                    training_data['processed_files'].append(file_result)
                    training_data['extracted_features'].append(features)
                    
                    # Save intermediate results every 10 files
                    if len(training_data['processed_files']) % 10 == 0:
                        await self.save_intermediate_results(training_data)
                    
                except Exception as e:
                    error_msg = f"Processing error for {musicxml_path.name}: {e}"
                    print(f"    ❌ {error_msg}")
                    training_data['errors'].append(error_msg)
            
            # Brief pause between batches
            await asyncio.sleep(0.5)
        
        # Calculate processing time
        end_time = datetime.now()
        training_data['processing_time'] = (end_time - start_time).total_seconds()
        
        # Final summary
        processed_count = len(training_data['processed_files'])
        error_count = len(training_data['errors'])
        
        training_data['summary'] = {
            'files_processed': processed_count,
            'files_failed': error_count,
            'success_rate': processed_count / len(files) if files else 0,
            'total_features': len(training_data['extracted_features']),
            'processing_time_minutes': training_data['processing_time'] / 60,
            'average_time_per_file': training_data['processing_time'] / len(files) if files else 0
        }
        
        print(f"\n📊 Final Processing Results:")
        print(f"  Processed: {processed_count}/{len(files)} ({training_data['summary']['success_rate']*100:.1f}%)")
        print(f"  Total size: {training_data['total_size_mb']:.1f}MB")
        print(f"  Processing time: {training_data['summary']['processing_time_minutes']:.1f} minutes")
        print(f"  Average per file: {training_data['summary']['average_time_per_file']:.1f} seconds")
        
        return training_data
    
    async def save_intermediate_results(self, training_data: Dict):
        """Save intermediate results"""
        try:
            processed_count = len(training_data['processed_files'])
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Save intermediate features
            intermediate_file = self.ml_output_dir / f"features_intermediate_{processed_count}files_{timestamp}.json"
            features_data = {
                'features': training_data['extracted_features'],
                'processed_count': processed_count,
                'timestamp': timestamp
            }
            
            with open(intermediate_file, 'w') as f:
                json.dump(features_data, f, indent=2, default=str)
            
            print(f"    💾 Intermediate save: {processed_count} files → {intermediate_file.name}")
            
        except Exception as e:
            print(f"    ⚠️ Intermediate save failed: {e}")
    
    def save_final_training_data(self, training_data: Dict) -> str:
        """Save final training data"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        processed_count = training_data['summary']['files_processed']
        
        # Save full training data
        training_file = self.ml_output_dir / f"training_data_50files_{timestamp}.json"
        with open(training_file, 'w') as f:
            json.dump(training_data, f, indent=2, default=str)
        
        # Save features only (optimized for ML model)
        features_file = self.ml_output_dir / f"features_50files_{timestamp}.json"
        features_optimized = {
            'features': training_data['extracted_features'],
            'metadata': training_data['summary'],
            'file_count': processed_count,
            'total_size_mb': training_data['total_size_mb'],
            'creation_date': timestamp
        }
        with open(features_file, 'w') as f:
            json.dump(features_optimized, f, indent=2, default=str)
        
        # Save training manifest for ML model
        manifest_file = self.ml_output_dir / f"training_manifest_50files_{timestamp}.json"
        manifest = {
            'dataset_info': {
                'name': 'Brazilian Sheet Music 50-File Training Dataset',
                'files_processed': processed_count,
                'success_rate': training_data['summary']['success_rate'],
                'total_size_mb': training_data['total_size_mb'],
                'processing_time_minutes': training_data['summary']['processing_time_minutes']
            },
            'file_paths': {
                'full_data': str(training_file),
                'features_only': str(features_file),
                'manifest': str(manifest_file)
            },
            'ml_ready': True,
            'next_steps': [
                f"Train ML model using: {features_file}",
                "Validate model performance",
                "Deploy for production use"
            ]
        }
        
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2, default=str)
        
        # Save detailed report
        report_file = self.ml_output_dir / f"training_report_50files_{timestamp}.md"
        report = f"""# ML Training Dataset Report - 50 Files
## Generated: {timestamp}

## Summary
- **Files Processed**: {processed_count}/{len(training_data.get('processed_files', [])) + len(training_data.get('errors', []))}
- **Success Rate**: {training_data['summary']['success_rate']*100:.1f}%
- **Total Features**: {training_data['summary']['total_features']}
- **Dataset Size**: {training_data['total_size_mb']:.1f}MB
- **Processing Time**: {training_data['summary']['processing_time_minutes']:.1f} minutes

## Performance Metrics
- **Average Time per File**: {training_data['summary']['average_time_per_file']:.1f} seconds
- **Throughput**: {processed_count / (training_data['summary']['processing_time_minutes'] / 60):.1f} files/hour

## Files Processed
{chr(10).join([f"- {f['filename']} ({f['size_mb']:.2f}MB)" for f in training_data['processed_files']])}

## Errors
{chr(10).join([f"- {error}" for error in training_data['errors']]) if training_data.get('errors') else "None"}

## ML Training Commands
```bash
# Train ML model
python src/ml_model_trainer.py --features {features_file}

# Validate model
python src/ml_validator.py --manifest {manifest_file}

# Deploy model
python src/ml_deployer.py --model output/trained_model.pkl
```

## File Locations
- **Full Training Data**: `{training_file}`
- **Features Only**: `{features_file}`
- **Training Manifest**: `{manifest_file}`
"""
        
        with open(report_file, 'w') as f:
            f.write(report)
        
        print(f"\n💾 Final training data saved:")
        print(f"  📊 Full data: {training_file}")
        print(f"  🧠 ML features: {features_file}")
        print(f"  📋 Manifest: {manifest_file}")
        print(f"  📄 Report: {report_file}")
        
        return str(manifest_file)

async def main():
    """Main execution"""
    print("🚀 BUILDER: ML FEATURE EXTRACTION - 50 FILES")
    print("=" * 70)
    print("Extracting features from MusicXML files for ML training")
    
    # Initialize extractor
    extractor = MLFeatureExtractor50()
    
    # Setup ML components
    print(f"\n🧠 Setting up ML components...")
    if not extractor.setup_ml_components():
        print("❌ Cannot proceed without ML components")
        return
    
    # Find MusicXML files
    print(f"\n📁 Searching for MusicXML files...")
    musicxml_files = extractor.find_musicxml_files(target_count=50)
    
    if not musicxml_files:
        print("❌ No MusicXML files found!")
        print("🔧 Solution: Run pipeline first to generate MusicXML files:")
        print("   python src/pipeline.py --test-flight --batch-size 50")
        return
    
    # Process files
    print(f"\n🎯 Processing {len(musicxml_files)} files for ML training...")
    training_data = await extractor.process_musicxml_batch(musicxml_files, batch_size=10)
    
    # Save results
    print(f"\n💾 Saving final training data...")
    manifest_file = extractor.save_final_training_data(training_data)
    
    # Final summary
    print(f"\n" + "=" * 70)
    print("🎉 ML FEATURE EXTRACTION COMPLETE!")
    print("=" * 70)
    
    summary = training_data['summary']
    print(f"✅ {summary['files_processed']} files processed successfully")
    print(f"✅ {summary['total_features']} feature sets extracted")
    print(f"✅ {summary['success_rate']*100:.1f}% success rate")
    print(f"✅ {summary['processing_time_minutes']:.1f} minutes processing time")
    
    print(f"\n🚀 READY FOR ML MODEL TRAINING:")
    print(f"📋 Training manifest: {manifest_file}")
    print(f"🧠 Features ready for ML algorithms")
    print(f"📊 Dataset optimized for training")
    
    print(f"\n💡 NEXT COMMANDS:")
    print(f"# Start ML model training")
    print(f"python src/ml_model_trainer.py --manifest {manifest_file}")

if __name__ == "__main__":
    asyncio.run(main())
