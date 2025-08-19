#!/usr/bin/env python3
"""
Setup script for Maestro Pipeline
Handles initial setup, dependencies check, and Audiveris installation
"""

import sys
import os
import subprocess
import urllib.request
import platform
from pathlib import Path

def check_python_version():
    """Check Python version requirement"""
    print("🐍 Checking Python version...")
    if sys.version_info < (3, 9):
        print(f"❌ Python 3.9+ required. Current version: {sys.version}")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} OK")
    return True

def check_java():
    """Check Java installation for Audiveris"""
    print("☕ Checking Java installation...")
    try:
        result = subprocess.run(['java', '-version'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            # Java version is in stderr
            version_line = result.stderr.split('\n')[0]
            print(f"✅ Java found: {version_line}")
            return True
        else:
            print("❌ Java not found")
            return False
    except FileNotFoundError:
        print("❌ Java not found in PATH")
        print("Please install Java 11+ for Audiveris support")
        return False

def install_dependencies():
    """Install Python dependencies"""
    print("📦 Installing Python dependencies...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], 
                      check=True)
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def download_audiveris():
    """Download Audiveris JAR file"""
    print("🎼 Downloading Audiveris...")
    
    # Audiveris download URL (latest stable version)
    audiveris_url = "https://github.com/Audiveris/audiveris/releases/download/5.3.1/audiveris-5.3.1.jar"
    audiveris_jar = Path("audiveris-latest.jar")
    
    if audiveris_jar.exists():
        print(f"✅ Audiveris already exists: {audiveris_jar}")
        return True
    
    try:
        print(f"Downloading from: {audiveris_url}")
        urllib.request.urlretrieve(audiveris_url, audiveris_jar)
        print(f"✅ Audiveris downloaded: {audiveris_jar}")
        return True
    except Exception as e:
        print(f"❌ Failed to download Audiveris: {e}")
        print("Please download manually from: https://github.com/Audiveris/audiveris/releases")
        return False

def test_audiveris():
    """Test Audiveris installation"""
    print("🎵 Testing Audiveris...")
    audiveris_jar = Path("audiveris-latest.jar")
    
    if not audiveris_jar.exists():
        print("❌ Audiveris JAR not found")
        return False
    
    try:
        # Test Audiveris with help command
        result = subprocess.run([
            'java', '-jar', str(audiveris_jar), '-help'
        ], capture_output=True, text=True, timeout=30)
        
        if "Audiveris" in result.stdout or "Audiveris" in result.stderr:
            print("✅ Audiveris is working correctly")
            return True
        else:
            print("❌ Audiveris test failed - unexpected output")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Audiveris test timed out")
        return False
    except Exception as e:
        print(f"❌ Audiveris test failed: {e}")
        return False

def create_directories():
    """Create necessary project directories"""
    print("📁 Creating project directories...")
    
    directories = [
        'data', 'data/profiles', 'data/models', 'data/samples',
        'logs', 'temp', 'scripts', 'web'
    ]
    
    for dir_name in directories:
        Path(dir_name).mkdir(exist_ok=True)
        
    print("✅ Project directories created")

def create_env_file():
    """Create .env file from template if it doesn't exist"""
    print("⚙️ Setting up environment configuration...")
    
    env_file = Path('.env')
    env_example = Path('.env.example')
    
    if env_file.exists():
        print("✅ .env file already exists")
        return True
    
    if env_example.exists():
        # Copy example to .env
        with open(env_example) as f:
            content = f.read()
        
        with open(env_file, 'w') as f:
            f.write(content)
        
        print("✅ .env file created from template")
        print("⚠️ Please edit .env file with your actual API keys and settings")
        return True
    else:
        print("❌ .env.example template not found")
        return False

def main():
    """Main setup function"""
    print("🚀 Maestro Pipeline Setup")
    print("=" * 50)
    
    # Change to script directory
    os.chdir(Path(__file__).parent)
    
    success = True
    
    # Check requirements
    if not check_python_version():
        success = False
    
    if not check_java():
        success = False
        print("💡 Tip: Install Java with 'brew install openjdk@11' on macOS")
    
    if not success:
        print("\n❌ System requirements not met. Please fix the issues above.")
        return False
    
    # Install dependencies
    if not install_dependencies():
        success = False
    
    # Create directories
    create_directories()
    
    # Setup environment
    if not create_env_file():
        success = False
    
    # Download and test Audiveris
    if download_audiveris():
        if not test_audiveris():
            print("⚠️ Audiveris download succeeded but test failed")
    else:
        success = False
    
    print("\n" + "=" * 50)
    
    if success:
        print("🎉 Setup completed successfully!")
        print("\nNext steps:")
        print("1. Edit .env file with your API keys")
        print("2. Place service_account.json in project root")
        print("3. Run: python tests/test_s3.py")
        print("4. Run: python tests/test_sheets.py")
    else:
        print("💥 Setup completed with some issues")
        print("Please review the errors above and fix them.")
    
    return success

if __name__ == "__main__":
    main()
