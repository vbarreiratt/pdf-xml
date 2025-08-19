#!/usr/bin/env python3
"""
Quick S3 Connection Test - Bypass manifest loading
"""

import sys
import os
from pathlib import Path

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_s3_direct():
    """Test S3 connection without manifest loading"""
    print("🔧 Testing S3 Direct Connection...")
    
    try:
        # Import boto3 directly
        import boto3
        from botocore.exceptions import ClientError, NoCredentialsError
        
        # Import config
        from config import config
        
        print(f"✅ Config loaded: bucket={config.S3_BUCKET}")
        
        # Create session
        session = boto3.Session(profile_name=config.AWS_PROFILE)
        s3 = session.client('s3')
        
        print(f"✅ S3 client created with profile: {config.AWS_PROFILE}")
        
        # Test bucket access
        try:
            response = s3.head_bucket(Bucket=config.S3_BUCKET)
            print(f"✅ Bucket accessible: {config.S3_BUCKET}")
        except ClientError as e:
            print(f"❌ Bucket access failed: {e}")
            return False
        
        # List a few objects
        try:
            response = s3.list_objects_v2(
                Bucket=config.S3_BUCKET,
                Prefix='',
                MaxKeys=10
            )
            
            objects = response.get('Contents', [])
            print(f"✅ Listed {len(objects)} objects")
            
            # Look for PDFs
            pdf_count = 0
            for obj in objects:
                if obj['Key'].lower().endswith('.pdf'):
                    pdf_count += 1
            
            print(f"✅ Found {pdf_count} PDFs in first 10 objects")
            
            if objects:
                print("Sample files:")
                for i, obj in enumerate(objects[:3]):
                    size_mb = obj['Size'] / 1024 / 1024
                    print(f"  {i+1}. {obj['Key']} ({size_mb:.1f}MB)")
            
            return True
            
        except ClientError as e:
            print(f"❌ List objects failed: {e}")
            return False
    
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def check_training_readiness():
    """Check if we're ready for training without manifest"""
    print("\n📊 Training Readiness Check...")
    
    # Check directories
    output_dir = Path("./output")
    if not output_dir.exists():
        output_dir.mkdir(parents=True)
        print("✅ Created output directory")
    else:
        print("✅ Output directory exists")
    
    # Check if we can import core modules
    try:
        from src.feature_extractor import MusicalFeatureExtractor
        print("✅ FeatureExtractor available")
    except ImportError as e:
        print(f"❌ FeatureExtractor: {e}")
        return False
    
    try:
        from src.performance_optimizer import PerformanceOptimizer
        print("✅ PerformanceOptimizer available")
    except ImportError as e:
        print(f"❌ PerformanceOptimizer: {e}")
        return False
    
    return True

def main():
    print("🚀 S3 DIRECT CONNECTION TEST")
    print("=" * 40)
    
    # Test S3 connection
    s3_ok = test_s3_direct()
    
    # Check training readiness
    training_ok = check_training_readiness()
    
    print("\n" + "=" * 40)
    print("SUMMARY")
    print("=" * 40)
    
    if s3_ok and training_ok:
        print("🎉 READY FOR TRAINING!")
        print("\nNext steps:")
        print("1. Direct PDF processing from S3")
        print("2. Feature extraction pipeline") 
        print("3. Training data collection")
    elif s3_ok:
        print("⚠️ S3 OK but training modules need work")
    elif training_ok:
        print("⚠️ Training modules OK but S3 needs work")
    else:
        print("❌ Both S3 and training need fixes")

if __name__ == "__main__":
    main()
