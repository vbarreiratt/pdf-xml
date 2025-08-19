#!/usr/bin/env python3
"""
Generate MusicXML Files for ML Training
Quick pipeline run to create MusicXML files from S3 PDFs
"""

import asyncio
import sys
import os
from pathlib import Path

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def generate_musicxml_for_training(count: int = 5):
    """Generate MusicXML files for ML training"""
    print(f"🎯 Generating {count} MusicXML files for ML training")
    print("=" * 50)
    
    try:
        # Import pipeline
        from src.pipeline import MaestroPipeline
        
        # Create pipeline for test flight (small batch)
        print("📡 Initializing pipeline...")
        pipeline = MaestroPipeline(
            test_flight=True,
            no_s3_upload=True,  # Save locally
            batch_size=count,
            max_concurrent=2
        )
        
        print("🚀 Running pipeline to generate MusicXML files...")
        
        # Run pipeline
        result = await pipeline.run_pipeline()
        
        if result and 'summary' in result:
            print(f"✅ Pipeline completed")
            print(f"📊 Summary: {result['summary']}")
            
            # Check output directory
            output_dir = Path("./output")
            musicxml_files = []
            for ext in ['*.xml', '*.mxl', '*.musicxml']:
                musicxml_files.extend(output_dir.glob(f"**/{ext}"))
            
            print(f"📁 Generated {len(musicxml_files)} MusicXML files:")
            for file in musicxml_files[:5]:  # Show first 5
                size_mb = file.stat().st_size / 1024 / 1024
                print(f"  - {file.name} ({size_mb:.2f}MB)")
            
            return len(musicxml_files) > 0
            
        else:
            print(f"❌ Pipeline failed: {result}")
            return False
            
    except Exception as e:
        print(f"❌ Error generating MusicXML files: {e}")
        return False

async def main():
    """Main function"""
    print("🎼 MUSICXML GENERATOR FOR ML TRAINING")
    print("=" * 60)
    
    # Generate 5 MusicXML files
    success = await generate_musicxml_for_training(count=5)
    
    if success:
        print("\n🎉 SUCCESS!")
        print("✅ MusicXML files generated")
        print("\n🚀 Next steps:")
        print("1. Run ML training:")
        print("   python direct_s3_ml_trainer.py")
        print("2. The trainer will use existing MusicXML files")
        print("3. Features will be extracted for ML model training")
    else:
        print("\n❌ FAILED to generate MusicXML files")
        print("🔧 Troubleshooting:")
        print("1. Check S3 connection and credentials")
        print("2. Verify Audiveris is working")
        print("3. Check logs for detailed errors")

if __name__ == "__main__":
    asyncio.run(main())
