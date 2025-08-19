#!/usr/bin/env python3
"""
Test MISSÃO 2: Gemini metadata extraction
"""

import sys
import os
import asyncio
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

from src.gemini_analyzer import GeminiAnalyzer
from src.s3_manager import S3Manager

async def test_metadata_extraction():
    """Test Gemini metadata extraction on a sample PDF"""
    print("🧠 Testing MISSÃO 2: Gemini Metadata Extraction")
    print("=" * 50)
    
    try:
        # Initialize components
        print("1️⃣ Initializing Gemini Analyzer...")
        gemini = GeminiAnalyzer()
        print("✅ Gemini initialized")
        
        print("\n2️⃣ Getting sample PDF from S3...")
        s3_manager = S3Manager()
        pdfs = s3_manager.list_pdfs(limit=1)
        
        if not pdfs:
            print("❌ No PDFs found in S3")
            return False
        
        sample_pdf = pdfs[0]
        print(f"📄 Selected: {sample_pdf['key']}")
        
        print("\n3️⃣ Downloading PDF for analysis...")
        temp_path = Path("/tmp") / f"test_{sample_pdf['key'].split('/')[-1]}"
        success = s3_manager.download_file(sample_pdf['key'], str(temp_path))
        
        if not success or not temp_path.exists():
            print("❌ Failed to download PDF")
            return False
        
        print(f"✅ Downloaded to: {temp_path}")
        
        print("\n4️⃣ Extracting metadata with Gemini...")
        metadata = await gemini.extract_metadata(temp_path)
        
        print("\n📋 EXTRACTED METADATA:")
        print("-" * 30)
        for key, value in metadata.items():
            if value:  # Only show non-empty values
                print(f"{key:20}: {value}")
        
        print(f"\n🎯 Confidence Score: {metadata.get('confidence', 0):.2f}")
        
        # Cleanup
        temp_path.unlink()
        print("\n✅ Test completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_metadata_extraction())
    if not success:
        sys.exit(1)
