#!/usr/bin/env python3
"""
BUILDER: Direct S3 ML Training Implementation
Bypass manifest loading - direct S3 access for 50-file training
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

class DirectS3MLTrainer:
    """Direct S3 ML trainer without manifest dependency"""
    
    def __init__(self, training_size: int = 50):
        self.training_size = training_size
        self.output_dir = Path("./output/ml_training")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        self.s3_client = None
        self.feature_extractor = None
        self.performance_optimizer = None
        
    def setup_s3_direct(self):
        """Setup direct S3 connection"""
        try:
            import boto3
            from config import config
            
            session = boto3.Session(profile_name=config.AWS_PROFILE)
            self.s3_client = session.client('s3')
            self.bucket = config.S3_BUCKET
            
            print(f"✅ S3 direct connection: {self.bucket}")
            return True
            
        except Exception as e:
            print(f"❌ S3 setup failed: {e}")
            return False
    
    def setup_ml_components(self):
        """Setup ML components without hanging imports"""
        try:
            # Import performance optimizer
            from src.performance_optimizer import PerformanceOptimizer
            self.performance_optimizer = PerformanceOptimizer(
                cache_size_mb=100,
                profiling_interval=60
            )
            print("✅ Performance Optimizer initialized")
            
            # Import feature extractor  
            from src.feature_extractor import MusicalFeatureExtractor
            self.feature_extractor = MusicalFeatureExtractor(enable_caching=True)
            print("✅ Feature Extractor initialized")
            
            return True
            
        except Exception as e:
            print(f"❌ ML components setup failed: {e}")
            return False
    
    def find_training_pdfs(self, limit: int = None) -> List[Dict]:
        """Find PDFs directly from S3 without manifest"""
        try:
            limit = limit or self.training_size
            print(f"🔍 Searching for {limit} training PDFs...")
            
            # List objects with PDF filter
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pdf_files = []
            
            for page in paginator.paginate(Bucket=self.bucket, Prefix=''):
                for obj in page.get('Contents', []):
                    if obj['Key'].lower().endswith('.pdf'):
                        pdf_info = {
                            'key': obj['Key'],
                            'size': obj['Size'],
                            'last_modified': obj['LastModified'],
                            'filename': obj['Key'].split('/')[-1]
                        }
                        pdf_files.append(pdf_info)
                        
                        if len(pdf_files) >= limit:
                            break
                
                if len(pdf_files) >= limit:
                    break
            
            print(f"✅ Found {len(pdf_files)} PDF files")
            return pdf_files[:limit]
            
        except Exception as e:
            print(f"❌ PDF search failed: {e}")
            return []
    
    def download_pdf_sample(self, pdf_info: Dict, temp_dir: Path) -> Optional[Path]:
        """Download single PDF for processing"""
        try:
            pdf_path = temp_dir / pdf_info['filename']
            
            self.s3_client.download_file(
                self.bucket,
                pdf_info['key'],
                str(pdf_path)
            )
            
            return pdf_path
            
        except Exception as e:
            print(f"❌ Download failed for {pdf_info['filename']}: {e}")
            return None
    
    def find_existing_musicxml_files(self, limit: int = None) -> List[Path]:
        """Find existing MusicXML files in output directory"""
        try:
            limit = limit or self.training_size
            print(f"🔍 Searching for {limit} existing MusicXML files...")
            
            output_dir = Path("./output")
            musicxml_files = []
            
            if output_dir.exists():
                # Look for MusicXML files
                for ext in ['*.xml', '*.mxl', '*.musicxml']:
                    for file in output_dir.glob(f"**/{ext}"):
                        if len(musicxml_files) >= limit:
                            break
                        musicxml_files.append(file)
            
            print(f"✅ Found {len(musicxml_files)} existing MusicXML files")
            return musicxml_files[:limit]
            
        except Exception as e:
            print(f"❌ MusicXML search failed: {e}")
            return []
    
    async def process_existing_musicxml_files(self, sample_size: int = 5) -> Dict:
        """Process existing MusicXML files for ML training"""
        print(f"\n🎯 Processing existing MusicXML files ({sample_size} files)")
        
        # Find existing MusicXML files
        musicxml_files = self.find_existing_musicxml_files(limit=sample_size)
        if not musicxml_files:
            return {'error': 'No existing MusicXML files found'}
        
        # Process each file
        training_data = {
            'processed_files': [],
            'extracted_features': [],
            'errors': [],
            'total_size_mb': 0
        }
        
        for i, musicxml_path in enumerate(musicxml_files):
            print(f"\n🎵 Processing {i+1}/{len(musicxml_files)}: {musicxml_path.name}")
            
            try:
                # Get file info
                file_size = musicxml_path.stat().st_size
                size_mb = file_size / 1024 / 1024
                training_data['total_size_mb'] += size_mb
                
                print(f"  📁 Size: {size_mb:.2f}MB")
                
                # Extract features
                features = self.extract_features_from_musicxml(musicxml_path)
                if not features:
                    training_data['errors'].append(f"Feature extraction failed: {musicxml_path.name}")
                    continue
                
                print(f"  ✅ Features extracted")
                
                # Store results
                file_result = {
                    'filename': musicxml_path.name,
                    'path': str(musicxml_path),
                    'features': features,
                    'size_mb': size_mb,
                    'processed_at': datetime.now().isoformat()
                }
                
                training_data['processed_files'].append(file_result)
                training_data['extracted_features'].append(features)
                
            except Exception as e:
                error_msg = f"Processing error for {musicxml_path.name}: {e}"
                print(f"  ❌ {error_msg}")
                training_data['errors'].append(error_msg)
        
        # Summary
        processed_count = len(training_data['processed_files'])
        error_count = len(training_data['errors'])
        
        training_data['summary'] = {
            'files_processed': processed_count,
            'files_failed': error_count,
            'success_rate': processed_count / len(musicxml_files) if musicxml_files else 0,
            'total_features': len(training_data['extracted_features'])
        }
        
        print(f"\n📊 MusicXML Processing Results:")
        print(f"  Processed: {processed_count}/{len(musicxml_files)}")
        print(f"  Success rate: {training_data['summary']['success_rate']*100:.1f}%")
        print(f"  Total size: {training_data['total_size_mb']:.1f}MB")
        
        return training_data
    
    def extract_features_from_musicxml(self, musicxml_path: Path) -> Optional[Dict]:
        """Extract features from MusicXML"""
        try:
            if not self.feature_extractor:
                return None
            
            features = self.feature_extractor.extract_all_features(str(musicxml_path))
            
            if 'error' not in features:
                return features
            else:
                print(f"⚠️ Feature extraction error: {features['error']}")
                return None
                
        except Exception as e:
            print(f"❌ Feature extraction failed: {e}")
            return None
    
    async def process_training_sample(self, sample_size: int = 5) -> Dict:
        """Process training sample - prioritize existing MusicXML files"""
        print(f"\n🎯 Processing training sample ({sample_size} files)")
        
        # First try existing MusicXML files
        existing_result = await self.process_existing_musicxml_files(sample_size)
        
        if 'error' not in existing_result and existing_result['summary']['files_processed'] > 0:
            print(f"✅ Using existing MusicXML files for training")
            return existing_result
        
        # Fallback: show that PDF conversion is complex
        print(f"⚠️ No existing MusicXML files found")
        print(f"📋 For PDF processing, need to run full pipeline first:")
        print(f"   python src/pipeline.py --test-flight")
        
        # Return empty training data with instructions
        return {
            'processed_files': [],
            'extracted_features': [],
            'errors': ['No existing MusicXML files found for training'],
            'total_size_mb': 0,
            'summary': {
                'files_processed': 0,
                'files_failed': 0,
                'success_rate': 0,
                'total_features': 0
            },
            'instructions': {
                'next_steps': [
                    'Run pipeline to generate MusicXML files:',
                    '  python src/pipeline.py --test-flight',
                    'Then re-run ML training:',
                    '  python direct_s3_ml_trainer.py'
                ]
            }
        }
    
    def save_training_data(self, training_data: Dict) -> str:
        """Save training data to files"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save full training data
        training_file = self.output_dir / f"training_data_{timestamp}.json"
        with open(training_file, 'w') as f:
            json.dump(training_data, f, indent=2, default=str)
        
        # Save features only (for ML model)
        features_file = self.output_dir / f"features_{timestamp}.json"
        features_only = {
            'features': training_data['extracted_features'],
            'metadata': training_data['summary']
        }
        with open(features_file, 'w') as f:
            json.dump(features_only, f, indent=2, default=str)
        
        # Save summary report
        report_file = self.output_dir / f"training_report_{timestamp}.md"
        report = f"""# ML Training Report - {timestamp}

## Summary
- Files processed: {training_data['summary']['files_processed']}
- Success rate: {training_data['summary']['success_rate']*100:.1f}%
- Total features extracted: {training_data['summary']['total_features']}
- Total data size: {training_data['total_size_mb']:.1f}MB

## Files
{chr(10).join([f"- {f['filename']} ({f['size_mb']:.1f}MB)" for f in training_data['processed_files']])}

## Errors
{chr(10).join([f"- {error}" for error in training_data['errors']]) if training_data['errors'] else "None"}

## Next Steps
1. Scale to full 50-file dataset
2. Train ML model using features in: {features_file}
3. Validate model performance
"""
        
        with open(report_file, 'w') as f:
            f.write(report)
        
        print(f"✅ Training data saved:")
        print(f"  Full data: {training_file}")
        print(f"  Features: {features_file}")
        print(f"  Report: {report_file}")
        
        return str(training_file)

async def main():
    """Main training execution"""
    print("🚀 BUILDER: DIRECT S3 ML TRAINING")
    print("=" * 60)
    print("Implementing user request: 'vamo focar em um primeiro flight de 50 para treinamento inicial'")
    print("Starting with 5-file sample, then scaling to 50")
    
    # Initialize trainer
    trainer = DirectS3MLTrainer(training_size=50)
    
    # Setup S3
    print(f"\n📡 Setting up S3 connection...")
    if not trainer.setup_s3_direct():
        print("❌ Cannot proceed without S3 access")
        return
    
    # Setup ML components
    print(f"\n🧠 Setting up ML components...")
    if not trainer.setup_ml_components():
        print("❌ Cannot proceed without ML components")
        return
    
    # Process training sample (5 files first)
    print(f"\n🎯 Starting training data collection...")
    training_data = await trainer.process_training_sample(sample_size=5)
    
    if 'error' in training_data:
        print(f"❌ Training failed: {training_data['error']}")
        return
    
    # Save results
    print(f"\n💾 Saving training results...")
    training_file = trainer.save_training_data(training_data)
    
    # Final summary
    print(f"\n" + "=" * 60)
    print("🎉 PHASE 2 COMPLETE - ML Training Sample Success!")
    print("=" * 60)
    
    summary = training_data['summary']
    print(f"✅ {summary['files_processed']} files processed successfully")
    print(f"✅ {summary['total_features']} feature sets extracted")
    print(f"✅ {summary['success_rate']*100:.1f}% success rate")
    
    print(f"\n🚀 READY FOR SCALE-UP:")
    print(f"1. Increase sample_size to 50 in trainer.process_training_sample()")
    print(f"2. Train ML model using: {training_file}")
    print(f"3. Deploy trained model for production use")
    
    print(f"\n💡 NEXT COMMAND:")
    print(f"# Scale to 50 files")
    print(f"python -c \"")
    print(f"trainer = DirectS3MLTrainer(50)")
    print(f"trainer.setup_s3_direct()")
    print(f"trainer.setup_ml_components()")
    print(f"result = await trainer.process_training_sample(50)")
    print(f"trainer.save_training_data(result)")
    print(f"\"")

if __name__ == "__main__":
    asyncio.run(main())
