#!/usr/bin/env python3
"""
Quick test for ML Training Data Collection
Tests the complete pipeline from S3 to ML features
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test all required imports"""
    print("Testing imports...")
    try:
        from src.s3_manager import S3Manager
        print("✅ S3Manager imported")
        
        from src.feature_extractor import MusicalFeatureExtractor
        print("✅ FeatureExtractor imported")
        
        from src.performance_optimizer import PerformanceOptimizer
        print("✅ PerformanceOptimizer imported")
        
        # Test music21 (critical for features)
        from music21 import converter
        print("✅ music21 imported")
        
        # Test ML libraries
        import numpy as np
        import pandas as pd
        import sklearn
        print("✅ ML libraries imported")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def test_s3_connection():
    """Test S3 connection"""
    print("\nTesting S3 connection...")
    try:
        from src.s3_manager import S3Manager
        s3 = S3Manager()
        
        # Try to list files
        files = s3.list_files(prefix='')
        print(f"✅ S3 connected - found {len(files)} total files")
        
        # Look for PDFs specifically
        pdf_files = [f for f in files if f.lower().endswith('.pdf')]
        print(f"✅ Found {len(pdf_files)} PDF files")
        
        if pdf_files:
            print("Sample PDFs:")
            for i, pdf in enumerate(pdf_files[:3]):
                print(f"  {i+1}. {pdf}")
        
        return True, pdf_files
        
    except Exception as e:
        print(f"❌ S3 connection failed: {e}")
        return False, []

def test_feature_extractor():
    """Test feature extractor with a simple example"""
    print("\nTesting Feature Extractor...")
    try:
        from src.feature_extractor import MusicalFeatureExtractor
        
        extractor = MusicalFeatureExtractor(enable_caching=False)
        print("✅ FeatureExtractor initialized")
        
        # Test with a simple MusicXML if available
        test_files = []
        
        # Look for existing MusicXML files in output
        output_dir = "/Users/vitor/Desktop/Encantaria Suite/convert-pipeline/maestro-pipeline/output"
        if os.path.exists(output_dir):
            for file in os.listdir(output_dir):
                if file.lower().endswith(('.xml', '.mxl', '.musicxml')):
                    test_files.append(os.path.join(output_dir, file))
        
        if test_files:
            test_file = test_files[0]
            print(f"Testing with: {test_file}")
            
            features = extractor.extract_all_features(test_file)
            if 'error' not in features:
                print("✅ Feature extraction successful")
                print(f"  Categories: {list(features.keys())}")
                
                # Show sample features
                if 'harmonic' in features:
                    harmonic = features['harmonic']
                    print(f"  Key: {harmonic.get('key_signature', 'Unknown')}")
                
                return True
            else:
                print(f"❌ Feature extraction failed: {features['error']}")
                return False
        else:
            print("⚠️ No MusicXML files found for testing")
            return True  # Not a failure, just no test data
            
    except Exception as e:
        print(f"❌ Feature extractor test failed: {e}")
        return False

def test_performance_optimizer():
    """Test performance optimizer"""
    print("\nTesting Performance Optimizer...")
    try:
        from src.performance_optimizer import PerformanceOptimizer
        
        optimizer = PerformanceOptimizer(cache_size_mb=50, profiling_interval=60)
        print("✅ PerformanceOptimizer initialized")
        
        # Test system profiling
        profile = optimizer.profile_system_resources()
        if profile:
            print(f"✅ System profiling successful")
            print(f"  CPU: {profile.get('cpu', {}).get('percent', 'Unknown')}%")
            print(f"  Memory: {profile.get('memory', {}).get('available_gb', 'Unknown')}GB available")
            
            # Test batch optimization
            batch_size = optimizer.optimize_batch_size('feature_extraction')
            print(f"  Optimal batch size: {batch_size}")
            
        optimizer.stop_monitoring()
        return True
        
    except Exception as e:
        print(f"❌ Performance optimizer test failed: {e}")
        return False

async def test_ml_pipeline_simulation():
    """Simulate the ML training pipeline"""
    print("\nSimulating ML Training Pipeline...")
    try:
        # Test basic workflow without actual file processing
        from src.ml_training_manager import MLTrainingDataManager
        
        manager = MLTrainingDataManager(training_size=3)  # Small test
        print("✅ MLTrainingDataManager initialized")
        
        # Test status
        status = manager.get_training_status()
        print(f"✅ Status check successful: {status['is_ready']}")
        
        print("✅ ML Pipeline simulation complete")
        return True
        
    except Exception as e:
        print(f"❌ ML pipeline simulation failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("🚀 ML TRAINING SYSTEM TEST")
    print("=" * 50)
    
    test_results = []
    
    # Test 1: Imports
    test_results.append(test_imports())
    
    # Test 2: S3 Connection  
    s3_success, pdf_files = test_s3_connection()
    test_results.append(s3_success)
    
    # Test 3: Feature Extractor
    test_results.append(test_feature_extractor())
    
    # Test 4: Performance Optimizer
    test_results.append(test_performance_optimizer())
    
    # Test 5: ML Pipeline Simulation
    test_results.append(await test_ml_pipeline_simulation())
    
    # Summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED - ML system ready!")
        
        if pdf_files:
            print(f"\n📊 Training data available:")
            print(f"  {len(pdf_files)} PDF files in S3")
            print(f"  Ready for training data collection")
            
            # Suggest next steps
            print(f"\n🚀 NEXT STEPS:")
            print(f"  1. Run ML training data collection:")
            print(f"     python src/ml_training_manager.py")
            print(f"  2. Start with 5-10 files for initial testing")
            print(f"  3. Scale up to 50 files for production training")
        else:
            print("\n⚠️ No PDF files found in S3 - upload training data first")
            
    else:
        failed_tests = total - passed
        print(f"❌ {failed_tests} tests failed - check errors above")
        
        # Suggest fixes
        print(f"\n🔧 TROUBLESHOOTING:")
        if not test_results[0]:
            print("  - Install missing dependencies: pip install -r requirements.txt")
        if not test_results[1]:
            print("  - Check AWS credentials and S3 access")
            print("  - Verify config.py has correct S3 settings")

if __name__ == "__main__":
    asyncio.run(main())
