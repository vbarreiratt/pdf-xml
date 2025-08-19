#!/usr/bin/env python3
"""
MAESTRO PIPELINE Main Pipeline Implementation
Brazilian Sheet Music Digitization Pipeline with Decision Engine and Batch Processing

MISSÃO 5 COMPLETA:
✅ Sistema de decisão automática (Aprovar/Retry/Revisar)
✅ Batch processing com controle de co            # Store in metadata database
            self.metadata_storage.store_metadata(
                file_path=pdf_info['key'],
                metadata=metadata.get('metadata', {}),
                s3_uri=s3_uri,
                sha256=manifest_entry.get('sha256', ''),
                confidence_score=metadata.get('confidence', 0.0)
            )
            
            # Log to CONSOLIDATED Google Sheets "metadados" tab - SINGLE LINE PER FILE
            # self.sheets_metadata_logger.log_metadata_extraction(
            #     pdf_info=pdf_info,
            #     metadata=metadata.get('metadata', {}),
            #     manifest_entry=manifest_entry
            # )
            
            # Cleanup temp file
            pdf_path.unlink()
            
            self.logger.info(f"✅ Metadata extracted and stored for {pdf_info['key']}")ma de retry para casos medianos
✅ Correção de bug crítico no SheetsLogger
"""

import argparse
import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import json
import fitz  # PyMuPDF for PDF page filtering

# Add parent directory to path for config import
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from config import config
from src.s3_manager import S3Manager
from src.sheets_metadata_logger import SheetsMetadataLogger
from src.consolidated_sheets_logger import ConsolidatedSheetsLogger
from src.gemini_analyzer import GeminiAnalyzer
from src.metadata_storage import MetadataStorage
from src.decision_engine import DecisionEngine, Decision
from src.batch_processor import BatchProcessor


class MaestroPipeline:
    """Main pipeline orchestrator with decision engine and batch processing"""
    
    def __init__(self, test_flight: bool = False, no_s3_upload: bool = True, 
                 batch_size: int = None, max_concurrent: int = 3, export_metadata: bool = False):
        """
        Initialize enhanced pipeline
        
        Args:
            test_flight: If True, process only subset for validation
            no_s3_upload: If True, save XMLs locally instead of S3 (V2 default)
            batch_size: Batch size for processing (default from config)
            max_concurrent: Maximum concurrent processing (default 3)
            export_metadata: If True, export metadata to Excel at end
        """
        self.test_flight = test_flight
        self.no_s3_upload = no_s3_upload
        self.batch_size = batch_size or config.BATCH_SIZE
        self.max_concurrent = max_concurrent
        self.export_metadata = export_metadata
        self.start_time = datetime.now()
        
        # Initialize components
        self.s3_manager = S3Manager()
        self.sheets_metadata_logger = SheetsMetadataLogger()
        self.consolidated_sheets_logger = ConsolidatedSheetsLogger()
        self.gemini_analyzer = GeminiAnalyzer()
        self.metadata_storage = MetadataStorage()
        self.decision_engine = DecisionEngine()
        self.batch_processor = BatchProcessor(
            max_concurrent=max_concurrent,
            batch_size=self.batch_size
        )
        
        # Setup logging
        self._setup_logging()
        
        self.logger.info(f"🎼 MAESTRO PIPELINE V2 ENHANCED Started")
        self.logger.info(f"   Mode: {'TEST FLIGHT' if test_flight else 'PRODUCTION'}")
        self.logger.info(f"   Storage: {'LOCAL' if no_s3_upload else 'S3'}")
        self.logger.info(f"   Batch Size: {self.batch_size}")
        self.logger.info(f"   Max Concurrent: {max_concurrent}")
    
    def _setup_logging(self):
        """Setup comprehensive logging"""
        log_file = config.LOGS_DIR / f"maestro_pipeline_enhanced_{self.start_time.strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger('MaestroPipelineEnhanced')
    
    async def run_pipeline(self) -> Dict:
        """
        Main enhanced pipeline execution with batch processing and decision engine
        
        Returns:
            Dict with execution summary
        """
        self.logger.info("🚀 Starting enhanced pipeline execution...")
        
        try:
            # Get PDFs to process
            pdfs = await self._get_pdf_list()
            self.logger.info(f"📚 Found {len(pdfs)} PDFs to process")
            
            if not pdfs:
                self.logger.warning("No PDFs found to process")
                return {'error': 'No PDFs found'}
            
            # Process with batch processor and retry logic
            results = await self.batch_processor.process_with_retry(
                items=pdfs,
                processor_func=self._process_single_pdf_enhanced,
                decision_engine=self.decision_engine,
                max_retry_rounds=config.MAX_RETRIES,
                progress_callback=self._progress_callback
            )
            
            # Export metadata if requested
            if self.export_metadata:
                await self._export_metadata_summary()
            
            # Generate final summary
            final_summary = await self._generate_enhanced_summary(results)
            
            return {
                'summary': final_summary,
                'results': results,
                'pipeline_version': 'V2_Enhanced',
                'decision_engine_stats': self.decision_engine.get_decision_stats()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Enhanced pipeline error: {e}")
            raise
    
    async def _get_pdf_list(self) -> List[Dict]:
        """Get list of PDFs to process"""
        if self.test_flight:
            self.logger.info("🧪 TEST FLIGHT: Selecting subset of PDFs")
            return self.s3_manager.get_test_flight_pdfs_with_manifest(count=self.batch_size)
        else:
            self.logger.info("🏭 PRODUCTION: Processing all PDFs")
            return self.s3_manager.list_pdfs_with_manifest()
    
    async def _process_single_pdf_enhanced(self, pdf_info: Dict) -> Dict:
        """
        Enhanced single PDF processing with decision engine integration
        
        Args:
            pdf_info: Dict with PDF metadata from S3
            
        Returns:
            Dict with processing results and decision
        """
        pdf_key = pdf_info['key']
        processing_start = datetime.now()
        
        result = {
            'pdf_key': pdf_key,
            'pdf_size': pdf_info.get('size', 0),
            'pdf_info': pdf_info,  # Preserve original pdf_info with work_slug
            'start_time': processing_start.isoformat(),
            'status': 'processing',
            'missions': {},
            'errors': [],
            'metadata': {},
            'musicxml_path': None,
            'quality_score': None,
            'decision': None,
            'decision_reason': None,
            'retry_count': pdf_info.get('retry_count', 0)
        }
        
        try:
            self.logger.info(f"🎵 Processing PDF: {pdf_key}")
            
            # Get manifest entry for SHA256 and additional metadata
            manifest_entry = self.s3_manager.get_manifest_entry(pdf_key)
            result['manifest_entry'] = manifest_entry
            
            # MISSÃO 2: Extract metadata with Gemini
            self.logger.debug("🧠 MISSÃO 2: Extracting metadata with Gemini...")
            metadata_result = await self._mission_2_metadata_extraction(pdf_info)
            result['missions']['metadata_extraction'] = metadata_result
            result['metadata'] = metadata_result.get('metadata', {})
            
            if not metadata_result.get('success', False):
                result['status'] = 'failed'
                result['errors'].append('Metadata extraction failed')
                return await self._finalize_result_with_decision(result, processing_start)
            
            # MISSÃO 3: Convert PDF to MusicXML with Audiveris
            self.logger.debug("🎼 MISSÃO 3: Converting PDF to MusicXML...")
            conversion_result = await self._mission_3_audiveris_conversion(pdf_info, result['metadata'])
            result['missions']['audiveris_conversion'] = conversion_result
            
            if not conversion_result.get('success', False):
                result['status'] = 'failed'
                result['errors'].append('Audiveris conversion failed')
                return await self._finalize_result_with_decision(result, processing_start)
            
            result['musicxml_path'] = conversion_result.get('musicxml_path')
            
            # MISSÃO 4: Quality assessment
            self.logger.debug("📊 MISSÃO 4: Quality assessment...")
            quality_result = await self._mission_4_quality_assessment(result['musicxml_path'])
            result['missions']['quality_assessment'] = quality_result
            result['quality_score'] = quality_result.get('score', 0.0)
            result['quality_factors'] = quality_result.get('quality_factors', {})
            result['metrics'] = quality_result.get('metrics', {})
            
            # MISSÃO 5: Decision Engine - Automatic decision making
            self.logger.debug("🤖 MISSÃO 5: Making automatic decision...")
            decision, reason, decision_metadata = self.decision_engine.make_decision(
                result, result['retry_count']
            )
            
            result['decision'] = decision.value
            result['decision_reason'] = reason
            result['decision_metadata'] = decision_metadata
            
            # Set final status based on decision
            if decision == Decision.APPROVE:
                result['status'] = 'success'
                self.logger.info(f"✅ APPROVED: {pdf_key} - {reason}")
            elif decision == Decision.RETRY:
                result['status'] = 'retry'
                self.logger.info(f"🔄 RETRY: {pdf_key} - {reason}")
            elif decision == Decision.REVIEW:
                result['status'] = 'review'
                self.logger.info(f"👁️ REVIEW: {pdf_key} - {reason}")
            else:  # REJECT
                result['status'] = 'rejected'
                self.logger.info(f"❌ REJECTED: {pdf_key} - {reason}")
            
            return await self._finalize_result_with_decision(result, processing_start)
            
        except Exception as e:
            self.logger.error(f"❌ Error processing {pdf_key}: {e}")
            result['status'] = 'failed'
            result['errors'].append(str(e))
            return await self._finalize_result_with_decision(result, processing_start)
    
    async def _finalize_result_with_decision(self, result: Dict, processing_start: datetime) -> Dict:
        """Finalize result with timing and logging"""
        processing_end = datetime.now()
        processing_time = (processing_end - processing_start).total_seconds()
        
        result['end_time'] = processing_end.isoformat()
        result['processing_time_seconds'] = processing_time
        
        # Log to Google Sheets
        await self._log_to_sheets_enhanced(result)
        
        return result
    
    async def _mission_2_metadata_extraction(self, pdf_info: Dict) -> Dict:
        """MISSÃO 2: Extract metadata using Gemini 1.5 Flash and store locally + Google Sheets"""
        try:
            # Download PDF temporarily for analysis
            pdf_path = await self._download_pdf_temp(pdf_info)
            
            # Extract metadata with enhanced Gemini analyzer (includes BPM inference)
            metadata = await self.gemini_analyzer.extract_metadata(pdf_path)
            
            # Get manifest entry for SHA256 and original name
            manifest_entry = self.s3_manager.get_manifest_entry(pdf_info['key'])
            if not manifest_entry:
                self.logger.warning(f"Manifest entry not found for {pdf_info['key']}")
                manifest_entry = {'sha256': 'unknown', 'original_name': pdf_info['key']}
            
            # Store metadata locally (JSON + CSV + Excel)
            file_id = Path(pdf_info['key']).stem
            s3_uri = f"s3://{self.s3_manager.bucket}/{pdf_info['key']}"
            
            self.metadata_storage.save_metadata(
                file_id=file_id,
                metadata=metadata.get('metadata', {}),
                s3_uri=s3_uri,
                sha256=manifest_entry.get('sha256', ''),
                confidence_score=metadata.get('confidence', 0.0)
            )
            
            # Log to CONSOLIDATED Google Sheets "metadados" tab - SINGLE LINE PER FILE
            # Comentado para evitar duplicação - uso apenas no final do pipeline
            # self.sheets_metadata_logger.log_metadata_extraction(
            #     pdf_info=pdf_info,
            #     metadata=metadata.get('metadata', {}),
            #     manifest_entry=manifest_entry
            # )
            
            # Cleanup temp file
            pdf_path.unlink()
            
            self.logger.info(f"✅ Metadata extracted and stored for {pdf_info['key']}")
            self.logger.info(f"   Title: {metadata.get('metadata', {}).get('title', 'Unknown')}")
            self.logger.info(f"   Composer: {metadata.get('metadata', {}).get('composer', 'Unknown')}")
            self.logger.info(f"   Genre: {metadata.get('metadata', {}).get('genre', 'Unknown')}")
            self.logger.info(f"   BPM: {metadata.get('metadata', {}).get('bpm', 'Unknown')}")
            self.logger.info(f"   Confidence: {metadata.get('confidence', 0.0):.2f}")
            
            return {
                'success': True,
                'metadata': metadata,
                'confidence': metadata.get('confidence', 0.0)
            }
            
        except Exception as e:
            self.logger.error(f"Metadata extraction error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _mission_3_audiveris_conversion(self, pdf_info: Dict, metadata: Dict) -> Dict:
        """MISSÃO 3: Convert PDF to MusicXML using Audiveris"""
        try:
            # Download PDF for conversion
            pdf_path = await self._download_pdf_temp(pdf_info)
            
            # Generate output filename (Audiveris creates .mxl files)
            pdf_name = Path(pdf_info['key']).stem
            musicxml_filename = f"{pdf_name}.mxl"  # Audiveris creates .mxl files
            
            if self.no_s3_upload:
                # V2: Save locally
                musicxml_path = config.OUTPUT_DIR / musicxml_filename
            else:
                # V1: Prepare for S3 upload
                musicxml_path = config.TEMP_DIR / musicxml_filename
            
            # Run Audiveris conversion
            success = await self._run_audiveris(pdf_path, musicxml_path)
            
            # Cleanup temp PDF
            pdf_path.unlink()
            
            # Check for the actual file created by Audiveris
            # Audiveris may create multiple files, look for .mxl files in temp dir
            temp_dir = config.TEMP_DIR
            pdf_basename = pdf_path.stem
            
            # Look for generated files with this pattern
            possible_files = list(temp_dir.glob(f"{pdf_basename}_filtered.mxl")) + \
                           list(temp_dir.glob(f"{pdf_basename}.mxl")) + \
                           list(temp_dir.glob(f"{pdf_basename}_filtered.mvt*.mxl"))
            
            if possible_files:
                # Use the first (main) file found
                actual_musicxml_path = possible_files[0]
                
                # If we're saving to output directory, move the file
                if self.no_s3_upload and actual_musicxml_path.parent != config.OUTPUT_DIR:
                    final_path = config.OUTPUT_DIR / actual_musicxml_path.name
                    import shutil
                    shutil.move(str(actual_musicxml_path), str(final_path))
                    actual_musicxml_path = final_path
                
                return {
                    'success': True,
                    'musicxml_path': str(actual_musicxml_path),
                    'file_size': actual_musicxml_path.stat().st_size
                }
            else:
                return {
                    'success': False,
                    'error': 'Audiveris conversion failed - no output file found'
                }
                
        except Exception as e:
            self.logger.error(f"Audiveris conversion error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _mission_4_quality_assessment(self, musicxml_path: Optional[str]) -> Dict:
        """MISSÃO 4: Assess quality of converted MusicXML (reusing existing implementation)"""
        if not musicxml_path or not Path(musicxml_path).exists():
            return {'success': False, 'score': 0.0, 'error': 'No MusicXML file'}
        
        try:
            import xml.etree.ElementTree as ET
            from xml.etree.ElementTree import ParseError
            import zipfile
            
            # Handle both .xml and .mxl (compressed) formats
            file_path = Path(musicxml_path)
            
            if file_path.suffix.lower() == '.mxl':
                # Compressed MusicXML - extract and parse
                try:
                    with zipfile.ZipFile(musicxml_path, 'r') as zip_file:
                        # Look for main XML file in the archive
                        xml_files = [f for f in zip_file.namelist() if f.endswith('.xml')]
                        if not xml_files:
                            return {
                                'success': False,
                                'score': 0.0,
                                'error': 'No XML file found in MXL archive',
                                'metrics': {'xml_valid': False}
                            }
                        
                        # Use the first XML file (usually the main score)
                        main_xml = xml_files[0]
                        xml_content = zip_file.read(main_xml)
                        root = ET.fromstring(xml_content)
                        
                except zipfile.BadZipFile:
                    return {
                        'success': False,
                        'score': 0.0,
                        'error': 'Invalid MXL file (not a valid zip archive)',
                        'metrics': {'xml_valid': False}
                    }
                except Exception as e:
                    return {
                        'success': False,
                        'score': 0.0,
                        'error': f'Error reading MXL file: {e}',
                        'metrics': {'xml_valid': False}
                    }
            else:
                # Regular XML file - parse directly
                try:
                    tree = ET.parse(musicxml_path)
                    root = tree.getroot()
                except ParseError as e:
                    return {
                        'success': False, 
                        'score': 0.0, 
                        'error': f'Invalid XML: {e}',
                        'metrics': {'xml_valid': False}
                    }
            
            # Initialize metrics
            metrics = {
                'xml_valid': True,
                'file_size': Path(musicxml_path).stat().st_size,
                'musicxml_version': None,
                'parts_count': 0,
                'measures_count': 0,
                'notes_count': 0,
                'rests_count': 0,
                'chords_count': 0,
                'time_signatures': [],
                'key_signatures': [],
                'tempo_markings': [],
                'dynamics': [],
                'has_lyrics': False,
                'has_articulations': False,
                'has_ornaments': False,
                'systems_estimated': 0,
                'complexity_score': 0.0
            }
            
            # Check if it's MusicXML
            if root.tag not in ['score-partwise', 'score-timewise']:
                return {
                    'success': False,
                    'score': 0.0,
                    'error': 'Not a valid MusicXML file',
                    'metrics': metrics
                }
            
            # Extract MusicXML version
            version = root.get('version')
            if version:
                metrics['musicxml_version'] = version
            
            # Count parts
            parts = root.findall('.//part-list/score-part') or []
            metrics['parts_count'] = len(parts)
            
            # Analyze musical content
            part_elements = root.findall('.//part')
            
            for part in part_elements:
                # Count measures
                measures = part.findall('.//measure')
                metrics['measures_count'] += len(measures)
                
                for measure in measures:
                    # Count notes and rests
                    notes = measure.findall('.//note')
                    for note in notes:
                        if note.find('rest') is not None:
                            metrics['rests_count'] += 1
                        else:
                            metrics['notes_count'] += 1
                            
                        # Check for chord notes
                        if note.find('chord') is not None:
                            metrics['chords_count'] += 1
                            
                        # Check for lyrics
                        if note.find('lyric') is not None:
                            metrics['has_lyrics'] = True
                            
                        # Check for articulations
                        if note.find('.//articulations') is not None:
                            metrics['has_articulations'] = True
                            
                        # Check for ornaments
                        if note.find('.//ornaments') is not None:
                            metrics['has_ornaments'] = True
                    
                    # Extract time signatures
                    time_sigs = measure.findall('.//time')
                    for ts in time_sigs:
                        beats = ts.find('beats')
                        beat_type = ts.find('beat-type')
                        if beats is not None and beat_type is not None:
                            time_sig = f"{beats.text}/{beat_type.text}"
                            if time_sig not in metrics['time_signatures']:
                                metrics['time_signatures'].append(time_sig)
                    
                    # Extract key signatures
                    key_sigs = measure.findall('.//key')
                    for ks in key_sigs:
                        fifths = ks.find('fifths')
                        mode = ks.find('mode')
                        if fifths is not None:
                            key_info = f"{fifths.text} fifths"
                            if mode is not None:
                                key_info += f" ({mode.text})"
                            if key_info not in metrics['key_signatures']:
                                metrics['key_signatures'].append(key_info)
                    
                    # Extract tempo markings
                    directions = measure.findall('.//direction')
                    for direction in directions:
                        sound = direction.find('.//sound')
                        if sound is not None and sound.get('tempo'):
                            tempo = f"tempo={sound.get('tempo')}"
                            if tempo not in metrics['tempo_markings']:
                                metrics['tempo_markings'].append(tempo)
                        
                        # Check for dynamics
                        dynamics = direction.findall('.//dynamics/*')
                        for dyn in dynamics:
                            if dyn.tag not in metrics['dynamics']:
                                metrics['dynamics'].append(dyn.tag)
            
            # Estimate systems (rough approximation based on measures and parts)
            if metrics['parts_count'] > 0 and metrics['measures_count'] > 0:
                avg_measures_per_system = 4  # Common in sheet music
                metrics['systems_estimated'] = max(1, metrics['measures_count'] // avg_measures_per_system)
            
            # Calculate complexity score (0.0-1.0)
            complexity_factors = {
                'notes_density': min(1.0, metrics['notes_count'] / 100),  # More notes = more complex
                'harmonic_complexity': min(1.0, metrics['chords_count'] / 50),  # Chords add complexity
                'rhythmic_variety': min(1.0, len(metrics['time_signatures']) * 0.3),  # Multiple time sigs
                'tonal_complexity': min(1.0, len(metrics['key_signatures']) * 0.2),  # Key changes
                'expression_marks': 0.0
            }
            
            # Expression complexity
            expression_count = len(metrics['dynamics']) + \
                             (0.2 if metrics['has_lyrics'] else 0) + \
                             (0.3 if metrics['has_articulations'] else 0) + \
                             (0.3 if metrics['has_ornaments'] else 0)
            complexity_factors['expression_marks'] = min(1.0, expression_count * 0.1)
            
            metrics['complexity_score'] = sum(complexity_factors.values()) / len(complexity_factors)
            
            # Calculate overall quality score (0.0-1.0)
            quality_factors = {
                'structure_completeness': 0.0,
                'musical_content': 0.0,
                'metadata_richness': 0.0,
                'technical_quality': 0.0
            }
            
            # Structure completeness (parts, measures, notes)
            if metrics['parts_count'] > 0 and metrics['measures_count'] > 0 and metrics['notes_count'] > 0:
                quality_factors['structure_completeness'] = 1.0
            elif metrics['measures_count'] > 0 and metrics['notes_count'] > 0:
                quality_factors['structure_completeness'] = 0.7
            elif metrics['notes_count'] > 0:
                quality_factors['structure_completeness'] = 0.4
            
            # Musical content quality
            content_score = 0.0
            if metrics['notes_count'] > 10:  # Sufficient notes
                content_score += 0.4
            if metrics['time_signatures']:  # Has time signature
                content_score += 0.3
            if metrics['key_signatures']:  # Has key signature
                content_score += 0.3
            quality_factors['musical_content'] = min(1.0, content_score)
            
            # Metadata richness
            metadata_score = 0.0
            if metrics['tempo_markings']:
                metadata_score += 0.3
            if metrics['dynamics']:
                metadata_score += 0.3
            if metrics['has_lyrics']:
                metadata_score += 0.2
            if metrics['has_articulations']:
                metadata_score += 0.1
            if metrics['has_ornaments']:
                metadata_score += 0.1
            quality_factors['metadata_richness'] = min(1.0, metadata_score)
            
            # Technical quality (file size, XML validity)
            tech_score = 0.5  # Base score for valid XML
            if metrics['file_size'] > 1000:  # Minimum reasonable size
                tech_score += 0.3
            if metrics['musicxml_version']:  # Has version info
                tech_score += 0.2
            quality_factors['technical_quality'] = min(1.0, tech_score)
            
            # Final quality score (weighted average)
            weights = {
                'structure_completeness': 0.4,
                'musical_content': 0.3,
                'metadata_richness': 0.2,
                'technical_quality': 0.1
            }
            
            final_score = sum(quality_factors[factor] * weights[factor] 
                            for factor in quality_factors)
            
            return {
                'success': True,
                'score': round(final_score, 3),
                'file_size': metrics['file_size'],
                'metrics': metrics,
                'quality_factors': quality_factors,
                'assessment': self._get_quality_assessment(final_score)
            }
            
        except Exception as e:
            self.logger.error(f"Quality assessment error: {e}")
            return {
                'success': False,
                'score': 0.0,
                'error': str(e),
                'metrics': {'xml_valid': False}
            }
    
    def _get_quality_assessment(self, score: float) -> str:
        """Return human-readable quality assessment"""
        if score >= 0.9:
            return "Excellent - High quality MusicXML with rich musical content"
        elif score >= 0.7:
            return "Good - Well-structured MusicXML with adequate musical information"
        elif score >= 0.5:
            return "Fair - Basic MusicXML structure with some musical content"
        elif score >= 0.3:
            return "Poor - Minimal musical content, may have structural issues"
        else:
            return "Very Poor - Severely limited or corrupted musical data"
    
    async def _download_pdf_temp(self, pdf_info: Dict) -> Path:
        """Download PDF to temp directory for processing"""
        pdf_key = pdf_info['key']
        temp_path = config.TEMP_DIR / f"{Path(pdf_key).stem}_{datetime.now().timestamp()}.pdf"
        
        self.s3_manager.download_file(pdf_key, str(temp_path))
        return temp_path
    
    async def _run_audiveris(self, pdf_path: Path, output_path: Path) -> bool:
        """Run Audiveris conversion using the app executable"""
        import subprocess
        import asyncio
        
        try:
            # Create a filtered PDF with only pages 2+ (skip cover page)
            filtered_pdf_path = pdf_path.parent / f"{pdf_path.stem}_filtered.pdf"
            
            # Open original PDF and extract pages 2+
            original_doc = fitz.open(str(pdf_path))
            
            if original_doc.page_count < 2:
                self.logger.warning(f"⚠️ PDF has only {original_doc.page_count} page(s), processing as-is")
                filtered_pdf_path = pdf_path
            else:
                # Create new document with pages 2+ (index 1+)
                filtered_doc = fitz.open()
                for page_num in range(1, original_doc.page_count):  # Start from page 2 (index 1)
                    page = original_doc[page_num]
                    filtered_doc.insert_pdf(original_doc, from_page=page_num, to_page=page_num)
                
                # Save filtered PDF
                filtered_doc.save(str(filtered_pdf_path))
                filtered_doc.close()
                self.logger.debug(f"📄 Created filtered PDF with {original_doc.page_count - 1} pages (skipped cover)")
            
            original_doc.close()
            
            # Use a two-step approach: first process, then export
            # Step 1: Process the PDF (creates .omr file)
            cmd1 = [
                config.AUDIVERIS_EXECUTABLE,
                '-batch',
                str(filtered_pdf_path)
            ]
            
            self.logger.debug(f"Running Audiveris step 1: {' '.join(cmd1)}")
            
            process1 = await asyncio.create_subprocess_exec(
                *cmd1,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout1, stderr1 = await process1.communicate()
            
            if process1.returncode != 0:
                error_msg = stderr1.decode() if stderr1 else "No error message"
                self.logger.error(f"❌ Audiveris processing failed (code {process1.returncode}): {error_msg}")
                return False
            
            # Step 2: Export to MusicXML
            omr_path = filtered_pdf_path.parent / f"{filtered_pdf_path.stem}.omr"
            if omr_path.exists():
                cmd2 = [
                    config.AUDIVERIS_EXECUTABLE,
                    '-batch',
                    '-export',
                    str(omr_path)
                ]
                
                self.logger.debug(f"Running Audiveris step 2: {' '.join(cmd2)}")
                
                process2 = await asyncio.create_subprocess_exec(
                    *cmd2,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout2, stderr2 = await process2.communicate()
                
                # Cleanup filtered PDF if it was created
                if filtered_pdf_path != pdf_path and filtered_pdf_path.exists():
                    filtered_pdf_path.unlink()
                    self.logger.debug(f"🗑️ Cleaned up filtered PDF: {filtered_pdf_path}")
                
                if process2.returncode == 0:
                    self.logger.debug("✅ Audiveris conversion successful")
                    return True
                else:
                    error_msg = stderr2.decode() if stderr2 else "No error message"
                    stdout_msg = stdout2.decode() if stdout2 else "No output"
                    self.logger.error(f"❌ Audiveris export failed (code {process2.returncode}): {error_msg}")
                    self.logger.debug(f"Audiveris stdout: {stdout_msg}")
                    return False
            else:
                self.logger.error("❌ No .omr file created by Audiveris processing step")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Audiveris execution error: {e}")
            # Cleanup filtered PDF on error
            try:
                if 'filtered_pdf_path' in locals() and filtered_pdf_path != pdf_path and filtered_pdf_path.exists():
                    filtered_pdf_path.unlink()
            except:
                pass
            return False
    
    async def _log_to_sheets_enhanced(self, result: Dict):
        """Enhanced logging to Google Sheets with decision engine data"""
        try:
            # Prepare enhanced row data for V2 format
            row_data = {
                'timestamp': datetime.now().isoformat(),
                'pdf_filename': result['pdf_key'],
                'pdf_size_bytes': result['pdf_size'],
                'processing_status': result['status'],
                'metadata_title': result['metadata'].get('title', ''),
                'metadata_composer': result['metadata'].get('composer', ''),
                'metadata_year': result['metadata'].get('year', ''),
                'metadata_genre': result['metadata'].get('genre', ''),
                'metadata_key_signature': result['metadata'].get('key_signature', ''),
                'metadata_time_signature': result['metadata'].get('time_signature', ''),
                'metadata_tempo': result['metadata'].get('tempo', ''),
                'metadata_confidence': result['metadata'].get('confidence', 0.0),
                'audiveris_success': result['missions'].get('audiveris_conversion', {}).get('success', False),
                'musicxml_local_path': result.get('musicxml_path', ''),  # V2: local path
                'musicxml_size_bytes': result['missions'].get('audiveris_conversion', {}).get('file_size', 0),
                'quality_score': result.get('quality_score', 0.0) if result.get('quality_score') is not None else 0.0,
                'processing_errors': '; '.join(result.get('errors', [])),
                'pipeline_version': 'V2_Enhanced',
                'decision': result.get('decision', ''),
                'decision_reason': result.get('decision_reason', ''),
                'retry_count': result.get('retry_count', 0),
                'processing_time_seconds': result.get('processing_time_seconds', 0)
            }
            
            # Log metadata to CONSOLIDATED Google Sheets - SINGLE LINE PER FILE
            # Use original pdf_info which has work_slug and other metadata
            log_pdf_info = result.get('pdf_info', {'key': result['pdf_key'], 'size': result.get('pdf_size', 0)})
            
            # Create processing_result dictionary with complete pipeline information
            processing_result = {
                'missions': result.get('missions', {}),
                'quality_score': result.get('quality_score', 0.0),
                'processing_time_seconds': result.get('processing_time_seconds', 0),
                'decision_reason': result.get('decision_reason', ''),
                'errors': result.get('errors', []),
                'pipeline_version': 'V2_Enhanced_Consolidated'
            }
            
            # Use CONSOLIDATED logger to ensure single line per file
            self.consolidated_sheets_logger.log_consolidated_metadata(
                pdf_info=log_pdf_info,
                metadata=result['metadata'],
                processing_result=processing_result,
                manifest_entry=result.get('manifest_entry')
            )
            
            # Old system (commented out to prevent duplicates):
            # self.sheets_metadata_logger.log_metadata_extraction(
            #     pdf_info=pdf_info,
            #     metadata=result['metadata'],
            #     manifest_entry=result.get('manifest_entry')
            # )
            
        except Exception as e:
            self.logger.error(f"❌ Enhanced sheets logging error: {e}")
    
    async def _progress_callback(self, progress: Dict):
        """Progress callback for batch processing"""
        self.logger.info(
            f"📊 Progress: {progress['processed']}/{progress['total']} "
            f"({progress['percentage']:.1f}%) - "
            f"Active: {progress['active_tasks']}, "
            f"Pending: {progress['pending_tasks']}, "
            f"Elapsed: {progress['elapsed_time']:.1f}s"
        )
    
    async def _export_metadata_summary(self):
        """Export metadata summary to Excel and display statistics"""
        try:
            self.logger.info("📊 Exporting metadata summary...")
            
            # Get local metadata statistics
            local_stats = self.metadata_storage.get_statistics()
            
            # Get Google Sheets metadata statistics
            sheets_stats = self.sheets_metadata_logger.get_metadata_stats()
            
            # Export to Excel
            export_path = self.metadata_storage.export_to_excel()
            
            self.logger.info(f"✅ Metadata exported to: {export_path}")
            self.logger.info("📈 Metadata Statistics:")
            self.logger.info(f"   • Total Files: {local_stats.get('total_files', 0)}")
            self.logger.info(f"   • Unique Composers: {local_stats.get('unique_composers', 0)}")
            self.logger.info(f"   • Unique Genres: {local_stats.get('unique_genres', 0)}")
            self.logger.info(f"   • Average BPM: {local_stats.get('bpm_statistics', {}).get('average', 0):.1f}")
            self.logger.info(f"   • Average Confidence: {local_stats.get('average_confidence', 0):.2f}")
            self.logger.info(f"   • Google Sheets Entries: {sheets_stats.get('total_entries', 0)}")
            
            return {
                'local_stats': local_stats,
                'sheets_stats': sheets_stats,
                'export_path': str(export_path)
            }
            
        except Exception as e:
            self.logger.error(f"Failed to export metadata summary: {e}")
            return {'error': str(e)}
    
    async def _generate_enhanced_summary(self, results: Dict) -> str:
        """Generate enhanced execution summary with decision engine stats"""
        duration = datetime.now() - self.start_time
        stats = results.get('stats', {})
        
        # Analyze decisions
        decision_counts = {}
        for result in results.get('results', []):
            decision = result.get('decision', 'unknown')
            decision_counts[decision] = decision_counts.get(decision, 0) + 1
        
        summary = f"""
🎼 MAESTRO PIPELINE V2 ENHANCED - EXECUTION SUMMARY
{'='*60}
📅 Execution Time: {duration}
📊 Results:
   • Total PDFs: {stats.get('total_items', 0)}
   • Successful: {stats.get('successful', 0)}
   • Failed: {stats.get('failed', 0)}
   • Retry Rounds: {stats.get('retry_rounds', 0)}

🤖 Decision Engine Results:
   • Approved: {decision_counts.get('approve', 0)}
   • Retry: {decision_counts.get('retry', 0)}
   • Review Needed: {decision_counts.get('review', 0)}
   • Rejected: {decision_counts.get('reject', 0)}

⚡ Performance:
   • Batch Size: {self.batch_size}
   • Max Concurrent: {self.max_concurrent}
   • Items/Second: {stats.get('total_items', 0) / duration.total_seconds():.2f}

🎵 Metadata Collection:
   • Enhanced Gemini Analysis with BPM inference
   • Local Storage: JSON + CSV + Excel exports
   • Google Sheets: Real-time "metadados" tab logging
   • SHA256 tracking from AWS manifest

💾 Output Location: {config.OUTPUT_DIR}
📄 Log File: {config.LOGS_DIR}
📊 Google Sheets: Updated in real-time

{f'🧪 TEST FLIGHT MODE: Processing subset for validation' if self.test_flight else '🏭 PRODUCTION MODE: Full processing'}
{'='*60}
        """
        
        self.logger.info(summary)
        return summary.strip()


async def main():
    """Main entry point for enhanced pipeline"""
    parser = argparse.ArgumentParser(description='Maestro Pipeline V2 Enhanced - Brazilian Sheet Music Digitization')
    parser.add_argument('--test-flight', action='store_true', 
                       help='Run in test flight mode (process subset)')
    parser.add_argument('--production', action='store_true',
                       help='Run in production mode (process all PDFs)')
    parser.add_argument('--s3-upload', action='store_true',
                       help='Upload MusicXML to S3 (default: save locally)')
    parser.add_argument('--batch-size', type=int, default=None,
                       help='Batch size for processing (default from config)')
    parser.add_argument('--max-concurrent', type=int, default=3,
                       help='Maximum concurrent processing (default: 3)')
    parser.add_argument('--export-metadata', action='store_true',
                       help='Export metadata to Excel at end of processing')
    
    args = parser.parse_args()
    
    if not args.test_flight and not args.production:
        print("❌ Please specify either --test-flight or --production")
        sys.exit(1)
    
    # Initialize pipeline
    pipeline = MaestroPipeline(
        test_flight=args.test_flight,
        no_s3_upload=not args.s3_upload,  # Default is local storage
        batch_size=args.batch_size,
        max_concurrent=args.max_concurrent,
        export_metadata=args.export_metadata
    )
    
    try:
        results = await pipeline.run_pipeline()
        
        if results.get('stats', {}).get('successful', 0) > 0:
            print(f"\n🎉 Enhanced pipeline completed successfully!")
            print(f"📁 Check outputs in: {config.OUTPUT_DIR}")
        else:
            print(f"\n⚠️  Enhanced pipeline completed with issues")
            
    except Exception as e:
        print(f"\n❌ Enhanced pipeline failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())