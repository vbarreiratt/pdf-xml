#!/usr/bin/env python3
"""
Test Google Sheets connection and logging functionality
"""

import sys
import logging
import os
from pathlib import Path
from datetime import datetime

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

from src.sheets_logger import SheetsLogger
from config import config

def test_sheets_connection():
    """Test Google Sheets connection and logging"""
    print("📊 Testing Google Sheets Connection...")
    print(f"Credentials file: {config.GOOGLE_APPLICATION_CREDENTIALS}")
    print(f"Sheet URL: {config.GOOGLE_SHEET_URL}")
    print("-" * 50)
    
    try:
        # Initialize sheets logger
        logger = SheetsLogger()
        
        # Test connection
        if not logger.test_connection():
            print("❌ Google Sheets connection failed!")
            return False
        
        print("✅ Google Sheets connection successful!")
        print(f"✅ Worksheet '{logger.SHEET_TAB_NAME}' is ready")
        
        # Test logging functionality
        print("\n📝 Testing logging functionality...")
        
        # Test conversion start logging
        test_file_id = f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        test_metadata = {
            'composer': 'Test Composer',
            'title': 'Test Title',
            'pdf_type': 'vector'
        }
        
        print(f"Logging conversion start for: {test_file_id}")
        if logger.log_conversion_start(
            file_id=test_file_id,
            s3_uri=f"s3://test-bucket/{test_file_id}.pdf",
            metadata=test_metadata
        ):
            print("✅ Conversion start logged successfully")
        else:
            print("❌ Failed to log conversion start")
            return False
        
        # Test conversion success logging
        print("Logging conversion success...")
        if logger.log_conversion_success(
            file_id=test_file_id,
            quality_score=0.85,
            processing_time=45.2,
            musicxml_local_path=f"/output/{test_file_id}.musicxml",
            audiveris_warnings=2,
            pages_processed=3,
            upload_to_s3=False  # Test flight validation mode
        ):
            print("✅ Conversion success logged successfully")
        else:
            print("❌ Failed to log conversion success")
            return False
        
        # Test statistics
        print("\n📈 Testing statistics...")
        stats = logger.get_conversion_stats()
        if stats:
            print(f"✅ Statistics retrieved:")
            print(f"  • Total processed: {stats.get('total_processed', 0)}")
            print(f"  • Success rate: {stats.get('success_rate', 0)}%")
            print(f"  • Review needed: {stats.get('review_needed', 0)}")
        else:
            print("⚠️ Could not retrieve statistics")
        
        return True
        
    except Exception as e:
        print(f"❌ Sheets test failed: {str(e)}")
        return False

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Check if credentials file exists
    if not Path(config.GOOGLE_APPLICATION_CREDENTIALS).exists():
        print(f"❌ Google credentials file not found: {config.GOOGLE_APPLICATION_CREDENTIALS}")
        print("Please place your service_account.json file in the project root.")
        sys.exit(1)
    
    success = test_sheets_connection()
    
    if success:
        print("\n🎉 All Google Sheets tests passed!")
        print("Check your Google Sheet to see the test entries.")
        sys.exit(0)
    else:
        print("\n💥 Google Sheets tests failed!")
        sys.exit(1)
