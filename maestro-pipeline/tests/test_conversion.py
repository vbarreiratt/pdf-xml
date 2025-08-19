#!/usr/bin/env python3
"""
Test Conversion - End-to-End PDF to MusicXML Conversion Test
MISSÃO CRÍTICA: Teste obrigatório conforme Prompt V2

Este teste é CRÍTICO e obrigatório antes da produção.
Testa conversão completa: PDF → separação páginas → Audiveris → validação
"""

import asyncio
import sys
from pathlib import Path
import tempfile
import shutil
import logging

# Add src to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

try:
    from audiveris_wrapper import AudiverisWrapper
    from musicxml_validator import MusicXMLValidator
    from s3_manager import S3Manager
    from gemini_analyzer import GeminiAnalyzer
    import config
except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("🔧 Trying alternative import path...")
    from src.audiveris_wrapper import AudiverisWrapper
    from src.musicxml_validator import MusicXMLValidator
    from src.s3_manager import S3Manager
    from src.gemini_analyzer import GeminiAnalyzer
    import src.config as config

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ConversionTester:
    """
    End-to-end conversion tester
    Tests complete pipeline: PDF → MusicXML
    """
    
    def __init__(self):
        self.audiveris_wrapper = AudiverisWrapper()
        self.validator = MusicXMLValidator()
        self.s3_manager = S3Manager()
        self.gemini_analyzer = GeminiAnalyzer()
        self.temp_dir = None
    
    async def test_single_conversion(self, pdf_source: str) -> dict:
        """
        Test single PDF conversion end-to-end
        
        Args:
            pdf_source: Can be local file path or S3 key
        """
        print(f"\n🧪 TESTING SINGLE CONVERSION")
        print(f"📄 Source: {pdf_source}")
        print("=" * 60)
        
        # Create temporary directory
        self.temp_dir = Path(tempfile.mkdtemp(prefix="conversion_test_"))
        
        try:
            # Step 1: Get PDF (local or download from S3)
            pdf_path = await self._get_pdf_file(pdf_source)
            if pdf_path is None:
                return {'success': False, 'error': 'Could not get PDF file'}
            
            print(f"✅ PDF ready: {pdf_path}")
            
            # Step 2: Test metadata extraction (cover page)
            print("\n📋 Testing metadata extraction from cover...")
            metadata_result = await self._test_metadata_extraction(pdf_path)
            
            # Step 3: Test PDF page separation  
            print("\n📄 Testing page separation (cover vs musical pages)...")
            separation_result = await self._test_page_separation(pdf_path)
            
            # Step 4: Test Audiveris conversion
            print("\n🎼 Testing Audiveris conversion (musical pages only)...")
            conversion_result = await self._test_audiveris_conversion(pdf_path)
            
            # Step 5: Test MusicXML validation
            print("\n✅ Testing MusicXML validation...")
            validation_result = await self._test_musicxml_validation(conversion_result.get('output_path'))
            
            # Generate summary
            summary = self._generate_test_summary(
                pdf_source, metadata_result, separation_result, 
                conversion_result, validation_result
            )
            
            return summary
            
        except Exception as e:
            logger.error(f"Test failed with exception: {e}")
            return {
                'success': False,
                'error': f'Test exception: {str(e)}',
                'pdf_source': pdf_source
            }
        
        finally:
            # Cleanup temp directory
            if self.temp_dir and self.temp_dir.exists():
                try:
                    shutil.rmtree(self.temp_dir)
                    print(f"\n🧹 Cleaned up: {self.temp_dir}")
                except Exception as e:
                    print(f"⚠️ Could not cleanup {self.temp_dir}: {e}")
    
    async def _get_pdf_file(self, pdf_source: str) -> Path:
        """Get PDF file (local or download from S3)"""
        pdf_path = Path(pdf_source)
        
        if pdf_path.exists():
            # Local file - copy to temp directory
            temp_pdf = self.temp_dir / pdf_path.name
            shutil.copy2(pdf_path, temp_pdf)
            return temp_pdf
        
        else:
            # Assume it's an S3 key - download it
            try:
                pdf_info = {'key': pdf_source}
                temp_pdf = self.temp_dir / f"test_{Path(pdf_source).name}"
                
                success = await self.s3_manager.download_file(pdf_info, temp_pdf)
                if success:
                    return temp_pdf
                else:
                    logger.error(f"Failed to download {pdf_source} from S3")
                    return None
                    
            except Exception as e:
                logger.error(f"Error downloading from S3: {e}")
                return None
    
    async def _test_metadata_extraction(self, pdf_path: Path) -> dict:
        """Test metadata extraction from cover page"""
        try:
            # This tests ONLY the cover page (page 1)
            metadata = await self.gemini_analyzer.extract_metadata_from_pdf(str(pdf_path))
            
            success = metadata.get('success', False)
            if success:
                print(f"   ✅ Extracted: {metadata.get('title', 'Unknown')} by {metadata.get('composer', 'Unknown')}")
                print(f"   📊 Confidence: {metadata.get('confidence', 0):.2f}")
                if metadata.get('bpm'):
                    print(f"   🎵 BPM: {metadata.get('bpm')} ({metadata.get('bpm_method', 'unknown method')})")
                
                return {
                    'success': True,
                    'metadata': metadata,
                    'title': metadata.get('title'),
                    'composer': metadata.get('composer'),
                    'confidence': metadata.get('confidence', 0)
                }
            else:
                print(f"   ❌ Metadata extraction failed: {metadata.get('error', 'Unknown error')}")
                return {
                    'success': False,
                    'error': metadata.get('error', 'Unknown error')
                }
                
        except Exception as e:
            print(f"   ❌ Metadata extraction exception: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _test_page_separation(self, pdf_path: Path) -> dict:
        """Test separation of cover vs musical pages"""
        try:
            # Test the filtering method
            filtered_pdf = await self.audiveris_wrapper.filter_musical_pages(pdf_path)
            
            if filtered_pdf and filtered_pdf.exists():
                # Check page counts
                import fitz
                
                original_doc = fitz.open(str(pdf_path))
                filtered_doc = fitz.open(str(filtered_pdf))
                
                original_pages = original_doc.page_count
                filtered_pages = filtered_doc.page_count
                
                original_doc.close()
                filtered_doc.close()
                
                expected_filtered = max(0, original_pages - 1)  # Should remove 1 page (cover)
                
                if filtered_pages == expected_filtered:
                    print(f"   ✅ Separation successful: {original_pages} → {filtered_pages} pages")
                    return {
                        'success': True,
                        'original_pages': original_pages,
                        'filtered_pages': filtered_pages,
                        'cover_removed': True
                    }
                else:
                    print(f"   ⚠️ Unexpected page count: {original_pages} → {filtered_pages} (expected {expected_filtered})")
                    return {
                        'success': False,
                        'error': f'Page count mismatch: expected {expected_filtered}, got {filtered_pages}',
                        'original_pages': original_pages,
                        'filtered_pages': filtered_pages
                    }
            else:
                print(f"   ❌ Page separation failed: No filtered PDF created")
                return {'success': False, 'error': 'No filtered PDF created'}
                
        except Exception as e:
            print(f"   ❌ Page separation exception: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _test_audiveris_conversion(self, pdf_path: Path) -> dict:
        """Test Audiveris conversion of musical pages"""
        try:
            # Generate output path
            output_path = self.temp_dir / f"{pdf_path.stem}.mxl"
            
            # Run conversion
            result = await self.audiveris_wrapper.convert_pdf_to_musicxml(
                pdf_path, output_path
            )
            
            if result['success']:
                file_size = result.get('file_size', 0)
                pdf_type = result.get('pdf_type', 'unknown')
                
                print(f"   ✅ Conversion successful: {file_size:,} bytes")
                print(f"   📄 PDF Type: {pdf_type}")
                print(f"   📁 Output: {output_path}")
                
                return {
                    'success': True,
                    'output_path': str(output_path),
                    'file_size': file_size,
                    'pdf_type': pdf_type,
                    'profile_used': result.get('profile_used')
                }
            else:
                error = result.get('error', 'Unknown conversion error')
                print(f"   ❌ Conversion failed: {error}")
                return {
                    'success': False,
                    'error': error,
                    'pdf_type': result.get('pdf_type', 'unknown')
                }
                
        except Exception as e:
            print(f"   ❌ Conversion exception: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _test_musicxml_validation(self, musicxml_path: str) -> dict:
        """Test MusicXML validation and quality assessment"""
        if not musicxml_path or not Path(musicxml_path).exists():
            print(f"   ❌ No MusicXML file to validate")
            return {'success': False, 'error': 'No MusicXML file found'}
        
        try:
            result = self.validator.validate_musicxml(musicxml_path)
            
            if result['success']:
                score = result['score']
                assessment = result['assessment']
                metrics = result['metrics']
                
                print(f"   ✅ Validation successful")
                print(f"   📊 Quality Score: {score:.3f}")
                print(f"   📋 Assessment: {assessment}")
                print(f"   🎵 Notes: {metrics['notes_count']}, Measures: {metrics['measures_count']}")
                print(f"   🎼 Parts: {metrics['parts_count']}, File Size: {metrics['file_size']:,} bytes")
                
                # Check validation results
                validation_results = result.get('validation_results', {})
                failed_checks = [name for name, check in validation_results.items() if not check['passed']]
                if failed_checks:
                    print(f"   ⚠️ Failed checks: {', '.join(failed_checks)}")
                
                return {
                    'success': True,
                    'score': score,
                    'assessment': assessment,
                    'metrics': metrics,
                    'failed_checks': failed_checks
                }
            else:
                error = result.get('error', 'Unknown validation error')
                print(f"   ❌ Validation failed: {error}")
                return {'success': False, 'error': error}
                
        except Exception as e:
            print(f"   ❌ Validation exception: {e}")
            return {'success': False, 'error': str(e)}
    
    def _generate_test_summary(self, pdf_source: str, metadata_result: dict, 
                              separation_result: dict, conversion_result: dict, 
                              validation_result: dict) -> dict:
        """Generate comprehensive test summary"""
        
        # Calculate overall success
        steps_passed = sum([
            metadata_result.get('success', False),
            separation_result.get('success', False), 
            conversion_result.get('success', False),
            validation_result.get('success', False)
        ])
        
        overall_success = steps_passed >= 3  # At least 3/4 steps must pass
        
        summary = {
            'pdf_source': pdf_source,
            'overall_success': overall_success,
            'steps_passed': steps_passed,
            'total_steps': 4,
            'results': {
                'metadata_extraction': metadata_result,
                'page_separation': separation_result,
                'audiveris_conversion': conversion_result,
                'musicxml_validation': validation_result
            }
        }
        
        # Print summary
        print(f"\n📊 CONVERSION TEST SUMMARY")
        print("=" * 60)
        print(f"📄 Source: {pdf_source}")
        print(f"🎯 Overall Success: {'✅ PASS' if overall_success else '❌ FAIL'}")
        print(f"📈 Steps Passed: {steps_passed}/4")
        
        if overall_success:
            # Show key results
            if conversion_result.get('success'):
                print(f"📁 MusicXML Generated: {conversion_result['file_size']:,} bytes")
            if validation_result.get('success'):
                print(f"📊 Quality Score: {validation_result['score']:.3f}")
                print(f"📋 Assessment: {validation_result['assessment']}")
        else:
            # Show what failed
            failed_steps = []
            if not metadata_result.get('success'): failed_steps.append('Metadata')
            if not separation_result.get('success'): failed_steps.append('Separation')
            if not conversion_result.get('success'): failed_steps.append('Conversion')
            if not validation_result.get('success'): failed_steps.append('Validation')
            
            print(f"❌ Failed Steps: {', '.join(failed_steps)}")
        
        return summary

    async def test_batch_sample(self, sample_count: int = 3) -> dict:
        """Test a small batch of files from S3"""
        print(f"\n🔬 TESTING BATCH CONVERSION ({sample_count} files)")
        print("=" * 60)
        
        try:
            # Get sample files from S3
            pdf_list = await self.s3_manager.list_pdfs(limit=sample_count * 2)  # Get extra in case some fail
            
            if len(pdf_list) < sample_count:
                print(f"⚠️ Only found {len(pdf_list)} PDFs in S3, testing available files")
                sample_count = len(pdf_list)
            
            sample_files = pdf_list[:sample_count]
            results = []
            
            for i, pdf_info in enumerate(sample_files, 1):
                print(f"\n📄 Testing {i}/{sample_count}: {pdf_info['key']}")
                
                result = await self.test_single_conversion(pdf_info['key'])
                result['index'] = i
                results.append(result)
                
                # Brief result
                status = "✅ PASS" if result.get('overall_success') else "❌ FAIL"
                print(f"   Result: {status}")
            
            # Calculate batch statistics
            successful = sum(1 for r in results if r.get('overall_success'))
            success_rate = successful / sample_count if sample_count > 0 else 0
            
            print(f"\n📊 BATCH TEST SUMMARY")
            print("=" * 60)
            print(f"📁 Files Tested: {sample_count}")
            print(f"✅ Successful: {successful}")
            print(f"❌ Failed: {sample_count - successful}")
            print(f"📈 Success Rate: {success_rate:.1%}")
            
            if success_rate >= 0.75:
                print(f"🎉 BATCH TEST PASSED (≥75% success rate)")
                batch_success = True
            else:
                print(f"💥 BATCH TEST FAILED (<75% success rate)")
                batch_success = False
            
            return {
                'batch_success': batch_success,
                'files_tested': sample_count,
                'successful_conversions': successful,
                'failed_conversions': sample_count - successful,
                'success_rate': success_rate,
                'results': results
            }
            
        except Exception as e:
            logger.error(f"Batch test failed: {e}")
            return {
                'batch_success': False,
                'error': str(e),
                'files_tested': 0,
                'successful_conversions': 0,
                'failed_conversions': 0,
                'success_rate': 0.0,
                'results': []
            }


async def main():
    """Main test function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='End-to-End Conversion Test')
    parser.add_argument('--file', type=str, help='Test specific PDF file (local or S3 key)')
    parser.add_argument('--batch', type=int, default=3, help='Test batch of N files from S3')
    parser.add_argument('--sample-only', action='store_true', help='Only test sample files, not full batch')
    
    args = parser.parse_args()
    
    tester = ConversionTester()
    
    try:
        if args.file:
            # Test single file
            result = await tester.test_single_conversion(args.file)
            
            if result.get('overall_success'):
                print(f"\n🎉 SINGLE FILE TEST PASSED!")
                sys.exit(0)
            else:
                print(f"\n💥 SINGLE FILE TEST FAILED!")
                sys.exit(1)
                
        else:
            # Test batch
            batch_result = await tester.test_batch_sample(args.batch)
            
            if batch_result.get('batch_success'):
                print(f"\n🎉 BATCH TEST PASSED!")
                print(f"✅ Ready for production pipeline")
                sys.exit(0)
            else:
                print(f"\n💥 BATCH TEST FAILED!")
                print(f"❌ Fix issues before running production pipeline")
                sys.exit(1)
    
    except KeyboardInterrupt:
        print(f"\n⏹️ Test interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n💥 Test failed with exception: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # Setup basic logging
    print("🧪 MAESTRO PIPELINE - CONVERSION TESTER")
    print("=" * 60)
    print("CRITICAL TEST: End-to-end PDF → MusicXML conversion")
    print("This test MUST pass before production deployment")
    print("=" * 60)
    
    asyncio.run(main())
