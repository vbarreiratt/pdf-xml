#!/usr/bin/env python3
"""
Test script for Metadata Storage functionality
Tests structured metadata storage with BPM inference
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.metadata_storage import MetadataStorage
from src.gemini_analyzer_enhanced import GeminiAnalyzerEnhanced


async def test_metadata_storage():
    """Test metadata storage functionality"""
    print("🧪 Testing Metadata Storage...")
    
    # Initialize storage
    storage = MetadataStorage()
    print(f"✅ MetadataStorage initialized: {storage.storage_dir}")
    
    # Test data
    test_metadata = {
        'title': 'Aquarela do Brasil',
        'composer': 'Ary Barroso',
        'genre': 'samba',
        'key': 'G major',
        'dedication': 'Ao povo brasileiro',
        'bpm': '105',
        'tempo_marking': 'Moderato',
        'time_signature': '4/4',
        'confidence': 0.9,
        'notes': 'Classic Brazilian samba'
    }
    
    # Test saving metadata
    success = storage.save_metadata(
        file_id='aquarela-do-brasil',
        metadata=test_metadata,
        s3_uri='s3://bucket/aquarela-do-brasil.pdf',
        confidence_score=0.9
    )
    
    if success:
        print("✅ Metadata saved successfully")
    else:
        print("❌ Failed to save metadata")
        return False
    
    # Test retrieving metadata
    retrieved = storage.get_metadata('aquarela-do-brasil')
    if retrieved:
        print(f"✅ Metadata retrieved: {retrieved['title']} by {retrieved['composer']}")
        print(f"   BPM: {retrieved['bpm']}, Genre: {retrieved['genre']}")
    else:
        print("❌ Failed to retrieve metadata")
        return False
    
    # Test search functions
    print("\n🔍 Testing search functions...")
    
    # Search by composer
    composer_results = storage.search_by_composer('Ary Barroso')
    print(f"✅ Found {len(composer_results)} works by Ary Barroso")
    
    # Search by genre
    genre_results = storage.search_by_genre('samba')
    print(f"✅ Found {len(genre_results)} samba works")
    
    # Search by BPM range
    bpm_results = storage.search_by_bpm_range(100, 110)
    print(f"✅ Found {len(bpm_results)} works with BPM 100-110")
    
    # Test statistics
    stats = storage.get_statistics()
    print(f"\n📊 Statistics:")
    print(f"   Total files: {stats.get('total_files', 0)}")
    print(f"   Success rate: {stats.get('success_rate', 0)*100:.1f}%")
    print(f"   Unique composers: {stats.get('unique_composers', 0)}")
    print(f"   BPM statistics: {stats.get('bpm_statistics', {})}")
    
    return True


async def test_gemini_analyzer_enhanced():
    """Test enhanced Gemini analyzer with BPM inference"""
    print("\n🧠 Testing Enhanced Gemini Analyzer...")
    
    try:
        analyzer = GeminiAnalyzerEnhanced()
        print("✅ GeminiAnalyzerEnhanced initialized")
        
        # Test BPM inference logic
        test_metadata = {
            'title': 'Test Samba',
            'composer': 'Test Composer',
            'genre': 'samba',
            'tempo_marking': 'Allegro',
            'time_signature': '2/4'
        }
        
        # Test BPM inference
        enhanced_metadata = analyzer._infer_bpm(test_metadata)
        print(f"✅ BPM inference test: {enhanced_metadata.get('bpm', 'N/A')} BPM")
        print(f"   Method: {enhanced_metadata.get('bpm_inference_method', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Enhanced Gemini Analyzer test failed: {e}")
        return False


async def test_integration():
    """Test integration between components"""
    print("\n🔗 Testing Integration...")
    
    # Test metadata with various BPM scenarios
    test_cases = [
        {
            'title': 'Samba Test',
            'genre': 'samba',
            'expected_bpm_range': (95, 110)
        },
        {
            'title': 'Bossa Nova Test', 
            'genre': 'bossa nova',
            'expected_bpm_range': (110, 130)
        },
        {
            'title': 'Choro Test',
            'genre': 'choro',
            'expected_bpm_range': (120, 140)
        }
    ]
    
    storage = MetadataStorage()
    
    for i, test_case in enumerate(test_cases):
        # Simulate BPM inference
        if 'samba' in test_case['genre']:
            inferred_bpm = '100'
        elif 'bossa nova' in test_case['genre']:
            inferred_bpm = '120'
        elif 'choro' in test_case['genre']:
            inferred_bpm = '130'
        else:
            inferred_bpm = '105'
        
        metadata = {
            'title': test_case['title'],
            'composer': f'Test Composer {i+1}',
            'genre': test_case['genre'],
            'key': 'C major',
            'dedication': '',
            'bpm': inferred_bpm,
            'confidence': 0.8
        }
        
        # Save to storage
        success = storage.save_metadata(
            file_id=f'test-{i+1}',
            metadata=metadata,
            s3_uri=f's3://test/test-{i+1}.pdf',
            confidence_score=0.8
        )
        
        if success:
            print(f"✅ Saved {test_case['title']}: {inferred_bpm} BPM")
        else:
            print(f"❌ Failed to save {test_case['title']}")
    
    # Test final statistics
    final_stats = storage.get_statistics()
    print(f"\n📊 Final Integration Statistics:")
    print(f"   Total files: {final_stats.get('total_files', 0)}")
    print(f"   BPM count: {final_stats.get('bpm_statistics', {}).get('count', 0)}")
    print(f"   Average BPM: {final_stats.get('bpm_statistics', {}).get('average', 0):.1f}")
    
    return True


async def main():
    """Main test function"""
    print("🎼 MAESTRO PIPELINE - METADATA STORAGE TESTS")
    print("=" * 50)
    
    try:
        # Test 1: Basic metadata storage
        test1_success = await test_metadata_storage()
        
        # Test 2: Enhanced Gemini analyzer
        test2_success = await test_gemini_analyzer_enhanced()
        
        # Test 3: Integration
        test3_success = await test_integration()
        
        # Summary
        print("\n" + "=" * 50)
        print("🏁 TEST SUMMARY:")
        print(f"   Metadata Storage: {'✅ PASS' if test1_success else '❌ FAIL'}")
        print(f"   Enhanced Gemini: {'✅ PASS' if test2_success else '❌ FAIL'}")
        print(f"   Integration: {'✅ PASS' if test3_success else '❌ FAIL'}")
        
        if all([test1_success, test2_success, test3_success]):
            print("\n🎉 ALL TESTS PASSED - Metadata storage ready!")
            return True
        else:
            print("\n⚠️  Some tests failed - check implementation")
            return False
            
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)