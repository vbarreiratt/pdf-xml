#!/usr/bin/env python3
"""
Final validation test for all infrastructure components
"""

import sys
import os
from pathlib import Path

# Load environment variables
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

from config import config
from src.s3_manager import S3Manager

def test_infrastructure():
    """Complete infrastructure validation"""
    print("🔧 MAESTRO PIPELINE - Infrastructure Validation")
    print("=" * 50)
    
    # 1. Configuration Test
    print("\n1️⃣ Testing Configuration...")
    issues = config.validate()
    if issues:
        print(f"❌ Configuration issues: {issues}")
        return False
    else:
        print("✅ Configuration is valid")
    
    # 2. S3 Test
    print("\n2️⃣ Testing S3 Connection...")
    try:
        s3_manager = S3Manager()
        pdfs = s3_manager.list_pdfs(limit=3)
        print(f"✅ S3 connected - Found {len(pdfs)} PDFs")
    except Exception as e:
        print(f"❌ S3 error: {e}")
        return False
    
    # 3. Google Sheets Test
    print("\n3️⃣ Testing Google Sheets...")
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        
        scope = ['https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive']
        creds = Credentials.from_service_account_file(config.GOOGLE_APPLICATION_CREDENTIALS, scopes=scope)
        client = gspread.authorize(creds)
        
        sheet_id = config.GOOGLE_SHEET_URL.split('/d/')[1].split('/')[0]
        sheet = client.open_by_key(sheet_id)
        print(f"✅ Google Sheets connected - {sheet.title}")
    except Exception as e:
        print(f"❌ Google Sheets error: {e}")
        return False
    
    # 4. Audiveris Test
    print("\n4️⃣ Testing Audiveris...")
    try:
        import subprocess
        result = subprocess.run([
            config.JAVA_PATH, '-version'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            java_version = result.stderr.split('\n')[0]
            print(f"✅ Java available - {java_version}")
        else:
            print("❌ Java not working")
            return False
            
        # Test Audiveris path
        audiveris_path = Path(config.AUDIVERIS_EXECUTABLE)
        if audiveris_path.exists():
            print(f"✅ Audiveris found - {audiveris_path}")
        else:
            print(f"❌ Audiveris not found - {audiveris_path}")
            return False
            
    except Exception as e:
        print(f"❌ Audiveris test error: {e}")
        return False
    
    # 5. Directory Structure Test
    print("\n5️⃣ Testing Directory Structure...")
    required_dirs = [config.OUTPUT_DIR, config.TEMP_DIR, config.LOGS_DIR]
    for directory in required_dirs:
        if directory.exists():
            print(f"✅ {directory.name}/ exists")
        else:
            print(f"❌ {directory.name}/ missing")
            return False
    
    return True

def main():
    print("🚀 Starting infrastructure validation...")
    
    if test_infrastructure():
        print("\n" + "=" * 50)
        print("🎉 ALL SYSTEMS GO! Infrastructure is ready for MISSÃO 2")
        print("🎯 Next step: Metadata extraction with Gemini")
        print("💡 Run: python src/pipeline.py --test-flight")
        return True
    else:
        print("\n" + "=" * 50)
        print("❌ Infrastructure issues detected - please fix before proceeding")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
