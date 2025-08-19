#!/usr/bin/env python3
"""
BUILDER: ML Training Phase 2 Implementation
Direct S3 training data collection for 50-file dataset
"""

import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime

# Add to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def start_ml_training_phase2():
    """
    BUILDER: Start ML Training Phase 2
    Direct implementation bypassing hanging imports
    """
    
    print("🎯 BUILDER: ML TRAINING PHASE 2")
    print("=" * 50)
    print(f"Timestamp: {datetime.now()}")
    
    # Phase 2A: Direct S3 Training Data Collection
    print("\n📥 PHASE 2A: Training Data Collection")
    
    try:
        # Import our ML training manager
        from src.ml_training_manager import MLTrainingDataManager
        
        # Initialize with 50-file training size (user specified)
        print("Initializing ML Training Data Manager for 50 files...")
        training_manager = MLTrainingDataManager(training_size=50)
        
        # Get status
        status = training_manager.get_training_status()
        print(f"✅ ML Training Manager initialized")
        print(f"   Ready: {status['is_ready']}")
        print(f"   Features enabled: {status['feature_extraction_enabled']}")
        print(f"   Performance optimization: {status['performance_optimization_enabled']}")
        
        return training_manager
        
    except Exception as e:
        print(f"❌ Failed to initialize training manager: {e}")
        return None

async def collect_training_data(training_manager, sample_size=5):
    """
    BUILDER: Collect training data from S3
    Start with small sample then scale to 50
    """
    
    print(f"\n📊 PHASE 2B: Data Collection (sample: {sample_size})")
    
    try:
        # Start training data collection
        print("Starting training data collection...")
        
        # This will use the S3Manager with PDF files
        training_data = await training_manager.collect_training_data(
            limit=sample_size,
            include_features=True,
            use_performance_optimization=True
        )
        
        if training_data and 'success' in training_data:
            print(f"✅ Training data collected")
            print(f"   Files processed: {training_data.get('files_processed', 0)}")
            print(f"   Features extracted: {training_data.get('features_extracted', 0)}")
            print(f"   Total size: {training_data.get('total_size_mb', 0):.1f}MB")
            
            return training_data
        else:
            print(f"⚠️ Training data collection returned: {training_data}")
            return None
            
    except Exception as e:
        print(f"❌ Training data collection failed: {e}")
        return None

def save_training_results(training_data, output_dir="./output/ml_training"):
    """
    BUILDER: Save training results for next phase
    """
    
    print(f"\n💾 PHASE 2C: Saving Results")
    
    try:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Save training manifest
        import json
        manifest_file = output_path / f"training_manifest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(manifest_file, 'w') as f:
            json.dump(training_data, f, indent=2, default=str)
        
        print(f"✅ Training manifest saved: {manifest_file}")
        
        # Create next steps file
        next_steps = f"""
# ML Training Phase 2 Complete

## Results Summary
- Files processed: {training_data.get('files_processed', 0)}
- Features extracted: {training_data.get('features_extracted', 0)}
- Training data size: {training_data.get('total_size_mb', 0):.1f}MB
- Manifest: {manifest_file}

## Next Steps (Phase 3)
1. Scale to full 50-file dataset
2. Train ML model on extracted features
3. Validate model performance
4. Deploy for production use

## Commands for Phase 3
```bash
# Scale to 50 files
python src/ml_training_manager.py --scale-to-50

# Train model
python src/ml_model_trainer.py --manifest {manifest_file}

# Validate
python src/ml_validator.py --model output/trained_model.pkl
```
"""
        
        next_steps_file = output_path / "next_steps.md"
        with open(next_steps_file, 'w') as f:
            f.write(next_steps)
        
        print(f"✅ Next steps saved: {next_steps_file}")
        
        return str(manifest_file)
        
    except Exception as e:
        print(f"❌ Failed to save results: {e}")
        return None

async def main():
    """
    BUILDER: Main ML Training Phase 2 Execution
    """
    
    print("🚀 STARTING ML TRAINING PHASE 2")
    print("User request: 'seguir com a implementação, utilizar os pdfs disponíveis no bucket do aws para treinar o ml. vamo focar em um primeiro flight de 50 para treinamento inicial'")
    print("\n" + "=" * 80)
    
    # Phase 2A: Initialize Training Manager
    training_manager = start_ml_training_phase2()
    
    if not training_manager:
        print("❌ PHASE 2 FAILED: Cannot initialize training manager")
        print("\n🔧 TROUBLESHOOTING:")
        print("1. Check S3 credentials and access")
        print("2. Verify manifest loading (may be hanging on large CSV)")
        print("3. Try alternative: python src/s3_manager.py --test")
        return
    
    # Phase 2B: Collect small sample first (5 files)
    print("\n" + "=" * 50)
    training_data = await collect_training_data(training_manager, sample_size=5)
    
    if not training_data:
        print("❌ PHASE 2B FAILED: Cannot collect training data")
        print("\n🔧 TROUBLESHOOTING:")
        print("1. Check S3 bucket has PDFs available")
        print("2. Verify AWS permissions for bucket access")
        print("3. Check network connectivity to S3")
        return
    
    # Phase 2C: Save results
    print("\n" + "=" * 50)
    manifest_file = save_training_results(training_data)
    
    if manifest_file:
        print("\n" + "=" * 80)
        print("🎉 PHASE 2 COMPLETE!")
        print("=" * 80)
        print("✅ ML Training Phase 2 successfully completed")
        print(f"✅ Training data collected and saved")
        print(f"✅ Ready for scaling to 50 files")
        
        print("\n🚀 IMMEDIATE NEXT STEPS:")
        print("1. Review training results in output/ml_training/")
        print("2. Scale to full 50-file dataset:")
        print("   python src/ml_training_manager.py --scale-to-50")
        print("3. Begin model training on collected features")
        
    else:
        print("⚠️ PHASE 2 PARTIALLY COMPLETE: Data collected but not saved")

if __name__ == "__main__":
    # Run the ML training phase 2
    asyncio.run(main())
