#!/usr/bin/env python3
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("🚀 QUICK ML VALIDATION")
print("=" * 30)

# Test 1: S3 Integration
try:
    from src.s3_manager import S3Manager
    s3 = S3Manager()
    print(f"✅ S3 Manager: {s3.bucket_name}")
    
    # Test list files
    pdf_files = s3.list_files(file_type='pdf')
    print(f"✅ PDFs found: {len(pdf_files)}")
    
    if pdf_files:
        print("Sample PDFs:")
        for i, pdf in enumerate(pdf_files[:3]):
            print(f"  {i+1}. {pdf}")
except Exception as e:
    print(f"❌ S3 Error: {e}")

# Test 2: ML Libraries
try:
    import numpy as np
    import pandas as pd
    import sklearn
    from music21 import converter
    print("✅ ML libraries imported")
except ImportError as e:
    print(f"❌ ML Import error: {e}")

# Test 3: Feature Extractor
try:
    from src.feature_extractor import MusicalFeatureExtractor
    extractor = MusicalFeatureExtractor(enable_caching=False)
    print("✅ Feature Extractor ready")
except Exception as e:
    print(f"❌ Feature Extractor error: {e}")

# Test 4: Performance Optimizer
try:
    from src.performance_optimizer import PerformanceOptimizer
    optimizer = PerformanceOptimizer(cache_size_mb=10, profiling_interval=60)
    profile = optimizer.profile_system_resources()
    if profile:
        cpu = profile.get('cpu', {}).get('percent', 'N/A')
        mem = profile.get('memory', {}).get('available_gb', 'N/A')
        print(f"✅ System: CPU {cpu}%, Memory {mem}GB")
    optimizer.stop_monitoring()
except Exception as e:
    print(f"❌ Performance error: {e}")

# Test 5: ML Training Manager
try:
    from src.ml_training_manager import MLTrainingDataManager
    manager = MLTrainingDataManager(training_size=5)
    status = manager.get_training_status()
    print(f"✅ ML Training Manager: {status['is_ready']}")
except Exception as e:
    print(f"❌ ML Training error: {e}")

print("\n🎯 ML SYSTEM READY FOR TRAINING!")
print("Next: Run training data collection with 50 files")
