#!/usr/bin/env python3
"""
ML Training Quick Start - Bypass manifest loading for immediate training
"""

import sys
import os
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_ml_dependencies():
    """Test ML dependencies without S3"""
    print("🔧 Testing ML Dependencies...")
    
    dependencies = [
        ("numpy", "import numpy as np"),
        ("pandas", "import pandas as pd"), 
        ("sklearn", "import sklearn"),
        ("music21", "from music21 import converter"),
        ("librosa", "import librosa"),
        ("psutil", "import psutil"),
        ("cachetools", "import cachetools")
    ]
    
    passed = 0
    for name, import_cmd in dependencies:
        try:
            exec(import_cmd)
            print(f"✅ {name}")
            passed += 1
        except ImportError as e:
            print(f"❌ {name}: {e}")
    
    print(f"\n📊 Dependencies: {passed}/{len(dependencies)} available")
    return passed == len(dependencies)

def test_feature_extractor():
    """Test feature extractor without files"""
    print("\n🎵 Testing Feature Extractor...")
    try:
        from src.feature_extractor import MusicalFeatureExtractor
        
        # Initialize with minimal settings
        extractor = MusicalFeatureExtractor(enable_caching=False)
        print("✅ MusicalFeatureExtractor initialized")
        
        # Test capabilities
        capabilities = {
            'harmonic_analysis': hasattr(extractor, 'extract_harmonic_features'),
            'rhythmic_analysis': hasattr(extractor, 'extract_rhythmic_features'),
            'melodic_analysis': hasattr(extractor, 'extract_melodic_features'),
            'structural_analysis': hasattr(extractor, 'extract_structural_features')
        }
        
        for feature, available in capabilities.items():
            status = "✅" if available else "❌"
            print(f"{status} {feature}")
        
        return all(capabilities.values())
        
    except Exception as e:
        print(f"❌ Feature extractor error: {e}")
        return False

def test_performance_optimizer():
    """Test performance optimizer"""
    print("\n⚡ Testing Performance Optimizer...")
    try:
        from src.performance_optimizer import PerformanceOptimizer
        
        # Initialize with minimal settings
        optimizer = PerformanceOptimizer(cache_size_mb=10, profiling_interval=120)
        print("✅ PerformanceOptimizer initialized")
        
        # Quick system profile
        profile = optimizer.profile_system_resources()
        if profile:
            cpu = profile.get('cpu', {}).get('percent', 'N/A')
            memory = profile.get('memory', {}).get('available_gb', 'N/A')
            print(f"✅ System Profile: CPU {cpu}%, Memory {memory}GB available")
        
        # Test batch optimization
        batch_size = optimizer.optimize_batch_size('feature_extraction')
        print(f"✅ Recommended batch size: {batch_size}")
        
        # Cleanup
        optimizer.stop_monitoring()
        return True
        
    except Exception as e:
        print(f"❌ Performance optimizer error: {e}")
        return False

def create_training_data_collector():
    """Create minimal training data collector without S3 dependency"""
    print("\n📁 Setting up Training Data Collector...")
    
    collector_code = '''#!/usr/bin/env python3
"""
Minimal ML Training Data Collector
Collects PDFs from local directory for training
"""

import os
import json
from pathlib import Path
from typing import List, Dict

class MinimalTrainingCollector:
    """Collect training data without S3 dependency"""
    
    def __init__(self, local_pdf_dir: str = None):
        self.local_pdf_dir = Path(local_pdf_dir) if local_pdf_dir else Path("./data/training_pdfs")
        self.output_dir = Path("./output/training_data")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def collect_local_pdfs(self, limit: int = 50) -> List[Dict]:
        """Collect PDFs from local directory"""
        pdf_files = []
        
        if self.local_pdf_dir.exists():
            for pdf_file in self.local_pdf_dir.glob("*.pdf"):
                if len(pdf_files) >= limit:
                    break
                
                pdf_info = {
                    'filename': pdf_file.name,
                    'path': str(pdf_file),
                    'size': pdf_file.stat().st_size,
                    'source': 'local'
                }
                pdf_files.append(pdf_info)
        
        print(f"Found {len(pdf_files)} local PDF files")
        return pdf_files
    
    def prepare_training_manifest(self, pdf_files: List[Dict]) -> str:
        """Create training manifest"""
        manifest = {
            'training_files': pdf_files,
            'total_count': len(pdf_files),
            'source': 'local_collection',
            'timestamp': str(datetime.now())
        }
        
        manifest_path = self.output_dir / "training_manifest.json"
        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"Training manifest saved: {manifest_path}")
        return str(manifest_path)

if __name__ == "__main__":
    # Example usage
    collector = MinimalTrainingCollector()
    pdfs = collector.collect_local_pdfs(limit=10)
    if pdfs:
        manifest = collector.prepare_training_manifest(pdfs)
        print(f"Ready for training with {len(pdfs)} files")
    else:
        print("No PDF files found. Add PDFs to ./data/training_pdfs/")
'''
    
    collector_path = Path("./src/minimal_training_collector.py")
    with open(collector_path, 'w') as f:
        f.write(collector_code)
    
    print(f"✅ Training collector created: {collector_path}")
    return str(collector_path)

def main():
    """Main test and setup"""
    print("🚀 ML TRAINING QUICK START")
    print("=" * 50)
    
    # Test dependencies
    deps_ok = test_ml_dependencies()
    
    # Test feature extractor
    features_ok = test_feature_extractor()
    
    # Test performance optimizer  
    perf_ok = test_performance_optimizer()
    
    # Create training collector
    collector_path = create_training_data_collector()
    
    # Summary
    print("\n" + "=" * 50)
    print("QUICK START SUMMARY")
    print("=" * 50)
    
    if deps_ok and features_ok and perf_ok:
        print("🎉 ML SYSTEM READY!")
        print("\n🚀 NEXT STEPS:")
        print("1. Add PDF files to ./data/training_pdfs/")
        print("2. Run training collector:")
        print("   python src/minimal_training_collector.py")
        print("3. Start feature extraction and training")
        
        # Create directories
        training_dir = Path("./data/training_pdfs")
        training_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n📁 Created training directory: {training_dir}")
        
    else:
        print("❌ Some components failed - check errors above")
        print("\nTroubleshooting:")
        if not deps_ok:
            print("- Install missing ML dependencies")
        if not features_ok:
            print("- Check feature extractor configuration")
        if not perf_ok:
            print("- Verify performance optimizer setup")

if __name__ == "__main__":
    main()
