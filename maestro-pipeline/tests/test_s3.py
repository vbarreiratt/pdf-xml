#!/usr/bin/env python3
"""
Test S3 connection and bucket access
"""

import sys
import logging
import os
from pathlib import Path

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(env_path)
except ImportError:
    # Fallback: try to load manually
    env_path = Path(__file__).parent.parent / '.env'
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                if '=' in line and not line.strip().startswith('#'):
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.s3_manager import S3Manager
from config import config

def test_s3_connection():
    """Test S3 connection and list PDFs"""
    print("🔍 Testing S3 Connection...")
    print(f"AWS Profile: {config.AWS_PROFILE}")
    print(f"S3 Bucket: {config.S3_BUCKET}")
    print("-" * 50)
    
    try:
        # Initialize S3 manager
        s3 = S3Manager()
        
        # Test connection
        if not s3.test_connection():
            print("❌ S3 connection failed!")
            return False
        
        print("✅ S3 connection successful!")
        
        # Test manifest loading
        print("\n📄 Testing manifest.json...")
        manifest = s3.load_manifest()
        print(f"✅ Manifest loaded with {len(manifest.get('files', []))} entries")
        
        # List first 5 PDFs
        print("\n📚 Listing first 5 PDFs...")
        pdfs = s3.list_pdfs(limit=5)
        
        if pdfs:
            print(f"✅ Found {len(pdfs)} PDFs:")
            for pdf in pdfs:
                print(f"  • {pdf['work_slug']} ({pdf['size']} bytes)")
        else:
            print("⚠️ No PDFs found in bucket")
        
        # Test flight PDFs
        print(f"\n🚀 Testing test flight selection...")
        test_pdfs = s3.get_test_flight_pdfs(count=10)
        print(f"✅ Selected {len(test_pdfs)} PDFs for test flight")
        
        return True
        
    except Exception as e:
        print(f"❌ S3 test failed: {str(e)}")
        return False

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Check configuration
    issues = config.validate()
    if issues:
        print("⚠️ Configuration issues found:")
        for issue in issues:
            print(f"  • {issue}")
        print("\nPlease fix configuration issues before testing.")
        sys.exit(1)
    
    success = test_s3_connection()
    
    if success:
        print("\n🎉 All S3 tests passed!")
        sys.exit(0)
    else:
        print("\n💥 S3 tests failed!")
        sys.exit(1)
