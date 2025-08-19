#!/usr/bin/env python3
"""
Quick test for Google Sheets connection
"""

import sys
import os
from pathlib import Path

# Load environment variables manually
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

def test_quick_sheets():
    """Quick test for Sheets configuration"""
    print("📊 Quick Google Sheets Configuration Test...")
    print(f"Service Account: {'SET' if config.GOOGLE_APPLICATION_CREDENTIALS else 'NOT SET'}")
    print(f"Sheet URL: {'SET' if config.GOOGLE_SHEET_URL else 'NOT SET'}")
    
    # Test if service account file exists
    if config.GOOGLE_APPLICATION_CREDENTIALS:
        service_file = Path(config.GOOGLE_APPLICATION_CREDENTIALS)
        print(f"Service file exists: {service_file.exists()}")
    
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        
        # Test authentication
        if config.GOOGLE_APPLICATION_CREDENTIALS and Path(config.GOOGLE_APPLICATION_CREDENTIALS).exists():
            scope = ['https://spreadsheets.google.com/feeds',
                    'https://www.googleapis.com/auth/drive']
            creds = Credentials.from_service_account_file(config.GOOGLE_APPLICATION_CREDENTIALS, scopes=scope)
            client = gspread.authorize(creds)
            
            # Extract sheet ID from URL
            sheet_id = config.GOOGLE_SHEET_URL.split('/d/')[1].split('/')[0]
            
            # Test sheet access (without creating worksheets)
            sheet = client.open_by_key(sheet_id)
            print(f"✅ Successfully connected to sheet: {sheet.title}")
            print(f"   Worksheets: {[ws.title for ws in sheet.worksheets()]}")
            return True
        else:
            print("❌ Service account file not found")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = test_quick_sheets()
    if success:
        print("\n🎉 Google Sheets configuration is working!")
    else:
        print("\n❌ Google Sheets configuration needs attention")
