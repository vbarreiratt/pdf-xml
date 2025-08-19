#!/usr/bin/env python3
"""
Test script for MISSÃO 4 - Quality Assessment
"""

import sys
import asyncio
from pathlib import Path

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline import MaestroPipeline

async def test_mission4():
    # Initialize pipeline
    pipeline = MaestroPipeline(test_flight=True)
    
    # Test with existing MusicXML file
    musicxml_path = "temp/a-dama-de-espadas__ver=marcilio-lopes_1755566827.114572_filtered.mxl"
    
    print("🧪 Testing MISSÃO 4 - Quality Assessment")
    print(f"📁 File: {musicxml_path}")
    print("="*60)
    
    # Run quality assessment
    result = await pipeline._mission_4_quality_assessment(musicxml_path)
    
    if result['success']:
        print(f"✅ SUCCESS")
        print(f"📊 Quality Score: {result['score']:.3f}")
        print(f"📋 Assessment: {result['assessment']}")
        print(f"📏 File Size: {result['file_size']:,} bytes")
        
        print("\n🔍 Detailed Metrics:")
        metrics = result['metrics']
        print(f"   • XML Valid: {metrics['xml_valid']}")
        print(f"   • MusicXML Version: {metrics.get('musicxml_version', 'Unknown')}")
        print(f"   • Parts: {metrics['parts_count']}")
        print(f"   • Measures: {metrics['measures_count']}")
        print(f"   • Notes: {metrics['notes_count']}")
        print(f"   • Rests: {metrics['rests_count']}")
        print(f"   • Chords: {metrics['chords_count']}")
        print(f"   • Time Signatures: {metrics['time_signatures']}")
        print(f"   • Key Signatures: {metrics['key_signatures']}")
        print(f"   • Tempo Markings: {metrics['tempo_markings']}")
        print(f"   • Dynamics: {metrics['dynamics']}")
        print(f"   • Has Lyrics: {metrics['has_lyrics']}")
        print(f"   • Has Articulations: {metrics['has_articulations']}")
        print(f"   • Has Ornaments: {metrics['has_ornaments']}")
        print(f"   • Estimated Systems: {metrics['systems_estimated']}")
        print(f"   • Complexity Score: {metrics['complexity_score']:.3f}")
        
        print("\n⚖️ Quality Factors:")
        factors = result['quality_factors']
        for factor, score in factors.items():
            print(f"   • {factor.replace('_', ' ').title()}: {score:.3f}")
        
    else:
        print(f"❌ FAILED: {result.get('error', 'Unknown error')}")
        if 'metrics' in result:
            print(f"📋 XML Valid: {result['metrics'].get('xml_valid', 'Unknown')}")

if __name__ == "__main__":
    asyncio.run(test_mission4())
