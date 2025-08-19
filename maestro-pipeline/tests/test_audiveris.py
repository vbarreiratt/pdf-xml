#!/usr/bin/env python3
"""
Test Audiveris installation and configuration
"""

import os
import subprocess
import sys
from pathlib import Path

def test_audiveris():
    """Test Audiveris executable"""
    print("🎼 Testing Audiveris Installation...")
    print("-" * 50)
    
    # Test paths
    audiveris_exe = "/Applications/Audiveris.app/Contents/MacOS/Audiveris"
    java_path = "/opt/homebrew/opt/openjdk@21/bin/java"
    
    # Check if files exist
    if not Path(audiveris_exe).exists():
        print(f"❌ Audiveris executable not found: {audiveris_exe}")
        return False
    
    if not Path(java_path).exists():
        print(f"❌ Java 21 not found: {java_path}")
        return False
    
    print(f"✅ Audiveris executable found: {audiveris_exe}")
    print(f"✅ Java 21 found: {java_path}")
    
    # Test Java version
    try:
        result = subprocess.run([java_path, '-version'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            version_line = result.stderr.split('\n')[0]
            print(f"✅ Java version: {version_line}")
        else:
            print("❌ Failed to get Java version")
            return False
    except Exception as e:
        print(f"❌ Java test failed: {e}")
        return False
    
    # Test Audiveris
    try:
        env = os.environ.copy()
        env['PATH'] = f"/opt/homebrew/opt/openjdk@21/bin:{env.get('PATH', '')}"
        
        result = subprocess.run([audiveris_exe, '-help'], 
                              capture_output=True, text=True, 
                              env=env, timeout=30)
        
        output = result.stdout + result.stderr
        
        if result.returncode == 0 and ("Audiveris Version" in output or "5.6" in output):
            # Extract version from output
            lines = output.split('\n')
            version_line = [line for line in lines if "Audiveris Version" in line or "5.6" in line]
            if version_line:
                print(f"✅ Audiveris working: Version {version_line[0].strip()}")
            else:
                print("✅ Audiveris is working")
            return True
        else:
            print("❌ Audiveris test failed")
            print(f"Return code: {result.returncode}")
            print(f"Output: {output[:500]}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Audiveris test timed out")
        return False
    except Exception as e:
        print(f"❌ Audiveris test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_audiveris()
    
    if success:
        print("\n🎉 Audiveris setup is working correctly!")
        print("\nNext steps:")
        print("1. Run: python tests/test_s3.py")
        print("2. Run: python tests/test_sheets.py")
        sys.exit(0)
    else:
        print("\n💥 Audiveris setup needs attention")
        sys.exit(1)
