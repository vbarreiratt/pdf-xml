#!/usr/bin/env python3
"""
BUILDER: ML System Status Report
Quick validation of ML training readiness
"""

import sys
import os
from pathlib import Path

print("🎯 BUILDER: ML SYSTEM STATUS REPORT")
print("=" * 50)

# Test 1: Core ML Libraries
print("📊 Core ML Libraries:")
ml_libs = {
    'numpy': False,
    'pandas': False, 
    'sklearn': False,
    'librosa': False,
    'psutil': False,
    'cachetools': False
}

for lib in ml_libs:
    try:
        __import__(lib)
        ml_libs[lib] = True
        print(f"✅ {lib}")
    except ImportError:
        print(f"❌ {lib}")

# Test 2: music21 (separately due to potential hang)
print(f"\n🎵 Music Analysis:")
try:
    # Test with timeout simulation
    import signal
    def timeout_handler(signum, frame):
        raise TimeoutError("music21 import timeout")
    
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(5)  # 5 second timeout
    
    from music21 import converter
    signal.alarm(0)  # Cancel timeout
    print("✅ music21")
    music21_ok = True
except TimeoutError:
    print("⚠️ music21 (import timeout - may need system config)")
    music21_ok = False
except ImportError as e:
    print(f"❌ music21: {e}")
    music21_ok = False
except Exception as e:
    print(f"⚠️ music21: {e}")
    music21_ok = False

# Test 3: Custom ML Modules
print(f"\n🔧 Custom ML Modules:")
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

modules = {
    'feature_extractor': False,
    'performance_optimizer': False,
    'ml_training_manager': False
}

for module in modules:
    try:
        __import__(f'src.{module}')
        modules[module] = True
        print(f"✅ {module}")
    except ImportError as e:
        print(f"❌ {module}: {e}")

# Test 4: File System Setup
print(f"\n📁 File System:")
directories = {
    './src': Path('./src').exists(),
    './output': Path('./output').exists(),
    './data': Path('./data').exists(),
    './logs': Path('./logs').exists()
}

for dir_path, exists in directories.items():
    status = "✅" if exists else "❌"
    print(f"{status} {dir_path}")

# Test 5: Config and Infrastructure
print(f"\n⚙️ Infrastructure:")
try:
    import config
    print("✅ config")
    config_ok = True
except ImportError:
    print("❌ config")
    config_ok = False

try:
    from src.s3_manager import S3Manager
    print("✅ s3_manager (import only)")
    s3_ok = True
except ImportError:
    print("❌ s3_manager") 
    s3_ok = False

# Calculate readiness score
total_checks = len(ml_libs) + 1 + len(modules) + len(directories) + 2  # +1 for music21, +2 for config/s3
passed_checks = (
    sum(ml_libs.values()) + 
    int(music21_ok) + 
    sum(modules.values()) + 
    sum(directories.values()) + 
    int(config_ok) + 
    int(s3_ok)
)

readiness_score = (passed_checks / total_checks) * 100

# Summary
print("\n" + "=" * 50)
print("READINESS SUMMARY")
print("=" * 50)
print(f"Score: {readiness_score:.1f}% ({passed_checks}/{total_checks})")

if readiness_score >= 90:
    print("🎉 EXCELLENT - ML system fully ready!")
    print("\n🚀 RECOMMENDED NEXT STEPS:")
    print("1. Start ML training data collection")
    print("2. Begin with 5-10 files for testing")
    print("3. Scale to 50 files for production training")
    
elif readiness_score >= 70:
    print("✅ GOOD - ML system mostly ready")
    print("\n⚠️ Minor issues to address:")
    if not music21_ok:
        print("- music21 may need system configuration")
    if not all(modules.values()):
        print("- Some custom modules need attention")
        
elif readiness_score >= 50:
    print("⚠️ PARTIAL - Some components missing")
    print("\n🔧 Issues to fix:")
    missing_libs = [lib for lib, ok in ml_libs.items() if not ok]
    if missing_libs:
        print(f"- Install: {', '.join(missing_libs)}")
    if not config_ok:
        print("- Fix config.py import")
        
else:
    print("❌ NOT READY - Major components missing")
    print("\n🚨 Critical fixes needed:")
    print("- Install missing ML dependencies") 
    print("- Check Python environment")
    print("- Verify project structure")

print(f"\n📋 BUILDER STATUS: {'READY FOR PHASE 2' if readiness_score >= 70 else 'BLOCKED - FIX ISSUES ABOVE'}")
