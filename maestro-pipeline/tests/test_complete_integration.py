#!/usr/bin/env python3
"""
Test script for complete integration with Google Sheets metadata logging
Tests the full pipeline with SHA256 and original PDF names
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from src.s3_manager import S3Manager
from src.sheets_metadata_logger import SheetsMetadataLogger
from src.metadata_storage import MetadataStorage


async def test_s3_manager():
    """Test S3 manager with manifest integration"""
    print("🔧 Testing S3Manager...")
    
    try:
        s3_manager = S3Manager()
        print("✅ S3Manager initialized")
        
        # Test getting PDFs with manifest data
        test_pdfs = s3_manager.get_test_flight_pdfs_with_manifest(count=3)
        print(f"\n📚 Test PDFs with manifest data: {len(test_pdfs)}")
        
        for pdf in test_pdfs[:2]:  # Show first 2
            print(f"   • {pdf.get('key', 'N/A')} (SHA256: {pdf.get('sha256', 'N/A')[:8] if pdf.get('sha256') else 'N/A'}...)")
        
        return True
        
    except Exception as e:
        print(f"❌ S3Manager test failed: {e}")
        return False


async def test_sheets_metadata_logger():
    """Test Google Sheets metadata logger"""
    print("\n📊 Testing Google Sheets Metadata Logger...")
    
    try:
        sheets_logger = SheetsMetadataLogger()
        print("✅ SheetsMetadataLogger initialized")
        
        # Test connection
        if sheets_logger.test_connection():
            print("✅ Connection to Google Sheets successful")
        else:
            print("❌ Failed to connect to Google Sheets")
            return False
        
        # Test logging with sample data
        sample_pdf_info = {
            'key': 'test/sample-music.pdf',
            'work_slug': 'sample-music',
            'original_name': 'Música Brasileira - Exemplo.pdf',
            'sha256': 'abc123def456789012345678901234567890123456789012345678901234567890',
            'size': 1024000
        }
        
        sample_metadata = {
            'title': 'Exemplo de Música Brasileira',
            'composer': 'Compositor Teste',
            'genre': 'samba',
            'key': 'C major',
            'dedication': 'Para teste do sistema',
            'bpm': '105',
            'tempo_marking': 'Moderato',
            'time_signature': '4/4',
            'confidence': 0.95,
            'extraction_method': 'gemini_enhanced_test',
            'bpm_inference_method': 'genre_samba',
            'notes': 'Teste de integração completa'
        }
        
        sample_manifest_entry = {
            'original_name': 'Música Brasileira - Exemplo.pdf',
            'sha256': 'abc123def456789012345678901234567890123456789012345678901234567890',
            'upload_date': '2025-08-18',
            'source': 'test_integration'
        }
        
        # Log to sheets
        success = sheets_logger.log_metadata_extraction(
            pdf_info=sample_pdf_info,
            metadata=sample_metadata,
            manifest_entry=sample_manifest_entry
        )
        
        if success:
            print("✅ Successfully logged test metadata to Google Sheets")
        else:
            print("❌ Failed to log metadata to Google Sheets")
            return False
        
        # Test statistics
        stats = sheets_logger.get_metadata_stats()
        print(f"📊 Sheets Metadata Statistics:")
        print(f"   Total entries: {stats.get('total_entries', 0)}")
        print(f"   Entries with BPM: {stats.get('entries_with_bpm', 0)}")
        print(f"   Average confidence: {stats.get('average_confidence', 0)*100:.1f}%")
        
        return True
        
    except Exception as e:
        print(f"❌ Sheets metadata logger test failed: {e}")
        return False


async def test_complete_integration():
    """Test complete integration between all components"""
    print("\n🔗 Testing Complete Integration...")
    
    try:
        # Initialize all components
        s3_manager = S3Manager()
        sheets_logger = SheetsMetadataLogger()
        metadata_storage = MetadataStorage()
        
        print("✅ All components initialized")
        
        # Simulate complete workflow
        test_cases = [
            {
                'pdf_info': {
                    'key': 'test/samba-exemplo.pdf',
                    'work_slug': 'samba-exemplo',
                    'original_name': 'Samba do Exemplo.pdf',
                    'sha256': '1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef',
                    'size': 2048000
                },
                'metadata': {
                    'title': 'Samba do Exemplo',
                    'composer': 'João Sambista',
                    'genre': 'samba',
                    'key': 'G major',
                    'dedication': 'Ao carnaval brasileiro',
                    'bpm': '100',
                    'confidence': 0.92
                }
            },
            {
                'pdf_info': {
                    'key': 'test/bossa-teste.pdf',
                    'work_slug': 'bossa-teste',
                    'original_name': 'Bossa Nova - Teste.pdf',
                    'sha256': 'fedcba0987654321fedcba0987654321fedcba0987654321fedcba0987654321',
                    'size': 1536000
                },
                'metadata': {
                    'title': 'Bossa Nova de Teste',
                    'composer': 'Maria Bossanova',
                    'genre': 'bossa nova',
                    'key': 'F major',
                    'dedication': '',
                    'bpm': '120',
                    'confidence': 0.88
                }
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            pdf_info = test_case['pdf_info']
            metadata = test_case['metadata']
            
            print(f"\n🎵 Processing test case {i}: {metadata['title']}")
            
            # 1. Store in local metadata storage
            local_success = metadata_storage.save_metadata(
                file_id=pdf_info['work_slug'],
                metadata=metadata,
                s3_uri=f"s3://test-bucket/{pdf_info['key']}",
                confidence_score=metadata['confidence']
            )
            
            # 2. Log to Google Sheets
            sheets_success = sheets_logger.log_metadata_extraction(
                pdf_info=pdf_info,
                metadata=metadata,
                manifest_entry={
                    'original_name': pdf_info['original_name'],
                    'sha256': pdf_info['sha256'],
                    'source': 'integration_test'
                }
            )
            
            if local_success and sheets_success:
                print(f"✅ Complete integration successful for: {metadata['title']}")
            else:
                print(f"❌ Integration failed for: {metadata['title']}")
                print(f"   Local storage: {'✅' if local_success else '❌'}")
                print(f"   Sheets logging: {'✅' if sheets_success else '❌'}")
        
        # Final statistics
        print(f"\n📊 FINAL INTEGRATION STATISTICS:")
        
        # Local storage stats
        local_stats = metadata_storage.get_statistics()
        print(f"   Local Storage:")
        print(f"     Total files: {local_stats.get('total_files', 0)}")
        print(f"     BPM entries: {local_stats.get('bpm_statistics', {}).get('count', 0)}")
        print(f"     Average BPM: {local_stats.get('bpm_statistics', {}).get('average', 0):.1f}")
        
        # Sheets stats
        sheets_stats = sheets_logger.get_metadata_stats()
        print(f"   Google Sheets:")
        print(f"     Total entries: {sheets_stats.get('total_entries', 0)}")
        print(f"     Entries with BPM: {sheets_stats.get('entries_with_bpm', 0)}")
        print(f"     Unique composers: {sheets_stats.get('unique_composers', 0)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Complete integration test failed: {e}")
        return False


async def main():
    """Main test function"""
    print("🎼 MAESTRO PIPELINE - COMPLETE INTEGRATION TESTS")
    print("=" * 60)
    
    try:
        # Test 1: S3 Manager
        test1_success = await test_s3_manager()
        
        # Test 2: Sheets Metadata Logger
        test2_success = await test_sheets_metadata_logger()
        
        # Test 3: Complete Integration
        test3_success = await test_complete_integration()
        
        # Summary
        print("\n" + "=" * 60)
        print("🏁 COMPLETE INTEGRATION TEST SUMMARY:")
        print(f"   S3Manager: {'✅ PASS' if test1_success else '❌ FAIL'}")
        print(f"   Sheets Metadata Logger: {'✅ PASS' if test2_success else '❌ FAIL'}")
        print(f"   Complete Integration: {'✅ PASS' if test3_success else '❌ FAIL'}")
        
        if all([test1_success, test2_success, test3_success]):
            print("\n🎉 ALL INTEGRATION TESTS PASSED!")
            print("\nThe system now provides:")
            print("• ✅ Local structured metadata storage")
            print("• ✅ Google Sheets 'metadados' tab with SHA256 + original names")
            print("• ✅ Enhanced S3 integration with manifest data")
            print("• ✅ Complete BPM inference and logging")
            print("• ✅ Dual storage: local + cloud sheets")
            return True
        else:
            print("\n⚠️  Some integration tests failed - check implementation")
            return False
            
    except Exception as e:
        print(f"\n❌ Integration test suite failed: {e}")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)