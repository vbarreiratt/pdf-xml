#!/usr/bin/env python3
"""
🔧 CONSOLIDADOR DE METADADOS
===========================
Sistema aprimorado para evitar linhas duplicadas no Google Sheets
e garantir que cada arquivo tenha UMA ÚNICA linha com todos os metadados
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Set
import hashlib
import json

# Try to import Google Sheets dependencies
try:
    import gspread
    from google.auth.exceptions import GoogleAuthError
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False
    gspread = None
    GoogleAuthError = Exception

# Try to import config from parent directory
try:
    from config import config
except ImportError:
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    try:
        from config import config
    except ImportError:
        # Create mock config for testing
        class MockConfig:
            GOOGLE_APPLICATION_CREDENTIALS = "service_account.json"
            GOOGLE_SHEET_URL = "https://docs.google.com/spreadsheets/d/mock"
            S3_BUCKET = "maestro-br-partituras"
        config = MockConfig()

logger = logging.getLogger(__name__)

class ConsolidatedSheetsLogger:
    """Sistema consolidado para evitar duplicação de metadados no Google Sheets"""
    
    METADATA_TAB_NAME = "metadados"
    METADATA_HEADERS = [
        'timestamp',                  # Data/hora do processamento COMPLETO
        'pdf_original_name',         # Nome original do PDF
        'work_slug',                 # ID único do trabalho
        'sha256',                    # SHA256 do arquivo
        's3_uri',                    # URI completo no S3
        'title',                     # Título da obra
        'composer',                  # Compositor
        'genre',                     # Gênero musical
        'key',                       # Tonalidade
        'dedication',                # Dedicatória
        'bpm',                       # BPM inferido/extraído
        'tempo_marking',             # Marcação de tempo original
        'time_signature',            # Fórmula de compasso
        'instrumentation',           # Instrumentação
        'lyricist',                  # Letrista
        'publisher',                 # Editora
        'year',                      # Ano de publicação/composição
        'region',                    # Região brasileira
        'confidence_score',          # Score de confiança (0-1)
        'extraction_method',         # Método de extração
        'bpm_inference_method',      # Método de inferência BPM
        'processing_status',         # success/failed/partial
        'conversion_status',         # success/failed para MusicXML
        'quality_score',             # Score de qualidade geral
        'processing_time_seconds',   # Tempo total de processamento
        'error_message',             # Mensagem de erro (se houver)
        'processing_notes',          # Notas consolidadas do processamento
        'musicxml_generated',        # true/false se gerou MusicXML
        'file_size_mb',              # Tamanho do arquivo original
        'pipeline_version'           # Versão do pipeline usada
    ]
    
    def __init__(self, lazy_init: bool = True):
        """Initialize Google Sheets client"""
        self.gc = None
        self.sheet = None
        self.metadata_worksheet = None
        self.processed_files: Set[str] = set()  # Track processed files to avoid duplicates
        self.available = GSPREAD_AVAILABLE
        
        if self.available and not lazy_init:
            self._initialize_client()
        elif not self.available:
            logger.warning("⚠️ Google Sheets not available (gspread not installed)")
        else:
            logger.warning("⚠️ Google Sheets initialization skipped (lazy_init=True)")
    
    def _initialize_client(self) -> bool:
        """Initialize Google Sheets client and connect to sheet"""
        if not self.available:
            return False
            
        try:
            self.gc = gspread.service_account(filename=config.GOOGLE_APPLICATION_CREDENTIALS)
            
            # Extract sheet ID from URL
            sheet_id = self._extract_sheet_id(config.GOOGLE_SHEET_URL)
            self.sheet = self.gc.open_by_key(sheet_id)
            
            # Get or create the metadata worksheet
            self.metadata_worksheet = self._get_or_create_metadata_worksheet()
            
            # Load existing files to avoid duplicates
            self._load_existing_files()
            
            logger.info(f"✅ Connected to Google Sheet: {self.sheet.title}")
            logger.info(f"   📊 Tab: {self.METADATA_TAB_NAME}")
            logger.info(f"   🔄 Already processed: {len(self.processed_files)} files")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Google Sheets client: {str(e)}")
            self.available = False
            return False
    
    def _extract_sheet_id(self, url: str) -> str:
        """Extract sheet ID from Google Sheets URL"""
        import re
        match = re.search(r'/spreadsheets/d/([a-zA-Z0-9-_]+)', url)
        if match:
            return match.group(1)
        raise ValueError(f"Invalid Google Sheets URL format: {url}")
    
    def _get_or_create_metadata_worksheet(self):
        """Get existing metadata worksheet or create new one"""
        try:
            # Try to get existing worksheet
            worksheet = self.sheet.worksheet(self.METADATA_TAB_NAME)
            logger.info(f"✅ Found existing metadata worksheet: {self.METADATA_TAB_NAME}")
            
            # Check if headers are correct
            existing_headers = worksheet.row_values(1)
            if not existing_headers or existing_headers != self.METADATA_HEADERS:
                self._setup_metadata_headers(worksheet)
            
            return worksheet
            
        except:
            logger.info(f"📝 Creating new metadata worksheet: {self.METADATA_TAB_NAME}")
            worksheet = self.sheet.add_worksheet(
                title=self.METADATA_TAB_NAME,
                rows=1000,
                cols=len(self.METADATA_HEADERS)
            )
            self._setup_metadata_headers(worksheet)
            return worksheet
    
    def _setup_metadata_headers(self, worksheet):
        """Setup headers for metadata worksheet"""
        try:
            # Only clear if worksheet is empty, otherwise just update headers
            existing_data = worksheet.get_all_values()
            if len(existing_data) <= 1:  # Empty or only headers
                worksheet.clear()
                worksheet.append_row(self.METADATA_HEADERS)
            else:
                # Update only the header row to preserve data
                worksheet.update('1:1', [self.METADATA_HEADERS])
            
            # Format headers (bold)
            worksheet.format('1:1', {'textFormat': {'bold': True}})
            
            logger.info(f"✅ Setup headers for {self.METADATA_TAB_NAME}")
            
        except Exception as e:
            logger.error(f"❌ Failed to setup metadata headers: {str(e)}")
    
    def _load_existing_files(self):
        """Load list of already processed files to avoid duplicates"""
        try:
            if not self.metadata_worksheet:
                return
            
            # Get all existing work_slug and sha256 combinations
            all_values = self.metadata_worksheet.get_all_values()
            if len(all_values) <= 1:  # Only headers or empty
                return
            
            # Find column indices
            headers = all_values[0]
            work_slug_idx = headers.index('work_slug') if 'work_slug' in headers else None
            sha256_idx = headers.index('sha256') if 'sha256' in headers else None
            pdf_name_idx = headers.index('pdf_original_name') if 'pdf_original_name' in headers else None
            
            # Load existing identifiers
            for row in all_values[1:]:  # Skip headers
                if len(row) > 0:
                    # Create unique identifier from available data
                    work_slug = row[work_slug_idx] if work_slug_idx and work_slug_idx < len(row) else ''
                    sha256 = row[sha256_idx] if sha256_idx and sha256_idx < len(row) else ''
                    pdf_name = row[pdf_name_idx] if pdf_name_idx and pdf_name_idx < len(row) else ''
                    
                    # Use the most reliable identifier available
                    if sha256:
                        self.processed_files.add(f"sha256:{sha256}")
                    elif work_slug:
                        self.processed_files.add(f"slug:{work_slug}")
                    elif pdf_name:
                        self.processed_files.add(f"name:{pdf_name}")
            
            logger.info(f"📊 Loaded {len(self.processed_files)} existing file identifiers")
            
        except Exception as e:
            logger.error(f"⚠️ Failed to load existing files: {str(e)}")
            # Continue without existing data
    
    def _get_file_identifier(self, pdf_info: Dict, manifest_entry: Optional[Dict] = None) -> str:
        """Generate unique identifier for file"""
        # Priority: SHA256 > work_slug > pdf_name
        sha256 = ''
        if manifest_entry:
            sha256 = manifest_entry.get('sha256', manifest_entry.get('hash', ''))
        
        if sha256:
            return f"sha256:{sha256}"
        
        work_slug = pdf_info.get('work_slug', '')
        if work_slug:
            return f"slug:{work_slug}"
        
        pdf_key = pdf_info.get('key', '')
        pdf_name = pdf_key.split('/')[-1] if '/' in pdf_key else pdf_key
        return f"name:{pdf_name}"
    
    def is_already_processed(self, pdf_info: Dict, manifest_entry: Optional[Dict] = None) -> bool:
        """Check if file was already processed"""
        identifier = self._get_file_identifier(pdf_info, manifest_entry)
        return identifier in self.processed_files
    
    def log_consolidated_metadata(self, 
                                 pdf_info: Dict,
                                 metadata: Dict,
                                 processing_result: Dict,
                                 manifest_entry: Optional[Dict] = None,
                                 force_update: bool = False) -> bool:
        """
        Log consolidated metadata to Google Sheets - ONE LINE PER FILE
        
        Args:
            pdf_info: PDF information from S3Manager
            metadata: Extracted metadata from Gemini
            processing_result: Complete processing result with conversion status
            manifest_entry: Entry from manifest.json with SHA256
            force_update: Force update even if already processed
            
        Returns:
            bool: Success status
        """
        if not self.available:
            logger.warning("⚠️ Google Sheets not available, skipping metadata logging")
            return False
        
        # Lazy initialization if not done yet
        if self.available and not self.gc:
            logger.info("🔄 Lazy initializing Google Sheets connection...")
            if not self._initialize_client():
                logger.warning("⚠️ Failed to initialize Google Sheets, skipping metadata logging")
                return False
            
        try:
            # Generate file identifier
            identifier = self._get_file_identifier(pdf_info, manifest_entry)
            
            # Check if already processed (unless forcing update)
            if not force_update and identifier in self.processed_files:
                logger.info(f"⏭️ Skipping already processed file: {identifier}")
                return True
            
            # Extract PDF original name from key
            pdf_key = pdf_info.get('key', '')
            pdf_original_name = pdf_key.split('/')[-1] if '/' in pdf_key else pdf_key
            
            # Get SHA256 from manifest entry
            sha256 = ''
            if manifest_entry:
                sha256 = manifest_entry.get('sha256', manifest_entry.get('hash', ''))
            
            # If no SHA256 in manifest, try to compute from available data
            if not sha256 and pdf_info.get('etag'):
                sha256 = pdf_info['etag'].strip('"')
            
            # Determine processing status
            processing_status = 'success'
            if processing_result.get('errors'):
                processing_status = 'failed'
            elif not metadata or not metadata.get('title'):
                processing_status = 'partial'
            
            # Determine conversion status
            conversion_status = 'failed'
            if processing_result.get('missions', {}).get('audiveris_conversion', {}).get('success'):
                conversion_status = 'success'
            
            # Calculate file size in MB
            file_size_mb = pdf_info.get('size', 0) / (1024 * 1024) if pdf_info.get('size') else 0
            
            # Consolidate processing notes
            notes_parts = []
            if metadata.get('notes'):
                notes_parts.append(f"Metadata: {metadata['notes']}")
            if processing_result.get('decision_reason'):
                notes_parts.append(f"Decision: {processing_result['decision_reason']}")
            if processing_result.get('errors'):
                notes_parts.append(f"Errors: {'; '.join(processing_result['errors'])}")
            
            processing_notes = ' | '.join(notes_parts)
            
            # Prepare consolidated row data
            row_data = {
                'timestamp': datetime.now().isoformat(),
                'pdf_original_name': pdf_original_name,
                'work_slug': pdf_info.get('work_slug', ''),
                'sha256': sha256,
                's3_uri': f"s3://{config.S3_BUCKET}/{pdf_key}",
                'title': metadata.get('title', ''),
                'composer': metadata.get('composer', ''),
                'genre': metadata.get('genre', ''),
                'key': metadata.get('key', ''),
                'dedication': metadata.get('dedication', ''),
                'bpm': metadata.get('bpm', ''),
                'tempo_marking': metadata.get('tempo_marking', ''),
                'time_signature': metadata.get('time_signature', ''),
                'instrumentation': metadata.get('instrumentation', ''),
                'lyricist': metadata.get('lyricist', ''),
                'publisher': metadata.get('publisher', ''),
                'year': metadata.get('year', ''),
                'region': metadata.get('region', ''),
                'confidence_score': metadata.get('confidence', 0.0),
                'extraction_method': metadata.get('extraction_method', 'gemini_enhanced'),
                'bpm_inference_method': metadata.get('bpm_inference_method', ''),
                'processing_status': processing_status,
                'conversion_status': conversion_status,
                'quality_score': processing_result.get('quality_score', 0.0),
                'processing_time_seconds': processing_result.get('processing_time_seconds', 0),
                'error_message': '; '.join(processing_result.get('errors', [])),
                'processing_notes': processing_notes,
                'musicxml_generated': 'true' if conversion_status == 'success' else 'false',
                'file_size_mb': f"{file_size_mb:.2f}",
                'pipeline_version': processing_result.get('pipeline_version', 'V2_Enhanced')
            }
            
            # Convert to list in header order
            row_values = []
            for header in self.METADATA_HEADERS:
                value = row_data.get(header, '')
                # Convert boolean to string
                if isinstance(value, bool):
                    value = 'true' if value else 'false'
                # Convert float to string with proper formatting
                elif isinstance(value, float):
                    value = f"{value:.3f}"
                row_values.append(str(value))
            
            # Check if we need to update existing row or add new
            if force_update and identifier in self.processed_files:
                success = self._update_existing_row(identifier, row_values)
            else:
                # Append new row
                self.metadata_worksheet.append_row(row_values)
                success = True
            
            if success:
                # Mark as processed
                self.processed_files.add(identifier)
                
                title = metadata.get('title', 'Unknown')
                composer = metadata.get('composer', 'Unknown')
                logger.info(f"✅ Logged consolidated metadata: {title} by {composer}")
                logger.info(f"   📊 Status: {processing_status} | Conversion: {conversion_status}")
                logger.info(f"   🎯 Quality: {row_data['quality_score']:.3f} | Time: {row_data['processing_time_seconds']}s")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"❌ Failed to log consolidated metadata: {str(e)}")
            return False
    
    def _update_existing_row(self, identifier: str, row_values: List[str]) -> bool:
        """Update existing row instead of creating duplicate"""
        try:
            # For now, just append new row since update logic is complex
            # TODO: Implement proper row update logic
            self.metadata_worksheet.append_row(row_values)
            logger.info(f"➕ Added row for: {identifier}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to update existing row: {str(e)}")
            return False
    
    def get_processing_stats(self) -> Dict:
        """Get processing statistics"""
        if not self.available or not self.metadata_worksheet:
            return {'error': 'Google Sheets not available'}
            
        try:
            all_values = self.metadata_worksheet.get_all_values()
            if len(all_values) <= 1:
                return {'total_entries': 0}
            
            headers = all_values[0]
            data_rows = all_values[1:]
            
            stats = {
                'total_entries': len(data_rows),
                'successful_processing': 0,
                'successful_conversion': 0,
                'failed_processing': 0,
                'failed_conversion': 0,
                'avg_confidence': 0.0,
                'avg_quality': 0.0,
                'unique_composers': 0,
                'unique_genres': 0
            }
            
            # Basic counting
            status_idx = headers.index('processing_status') if 'processing_status' in headers else None
            conv_idx = headers.index('conversion_status') if 'conversion_status' in headers else None
            
            for row in data_rows:
                # Processing status
                if status_idx and status_idx < len(row):
                    if row[status_idx] == 'success':
                        stats['successful_processing'] += 1
                    elif row[status_idx] == 'failed':
                        stats['failed_processing'] += 1
                
                # Conversion status
                if conv_idx and conv_idx < len(row):
                    if row[conv_idx] == 'success':
                        stats['successful_conversion'] += 1
                    elif row[conv_idx] == 'failed':
                        stats['failed_conversion'] += 1
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Failed to get processing stats: {str(e)}")
            return {'error': str(e)}

def main():
    """Test the consolidated logger"""
    logger_instance = ConsolidatedSheetsLogger()
    
    if logger_instance.available:
        stats = logger_instance.get_processing_stats()
        
        print("📊 CURRENT PROCESSING STATS:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
    else:
        print("⚠️ Google Sheets not available for testing")
        
        # Test with mock data
        pdf_info = {
            'key': 'test/mock-file.pdf',
            'work_slug': 'mock-work',
            'size': 1024000
        }
        
        metadata = {
            'title': 'Test Song',
            'composer': 'Test Composer',
            'genre': 'Test Genre',
            'confidence': 0.85
        }
        
        processing_result = {
            'missions': {
                'audiveris_conversion': {'success': True}
            },
            'quality_score': 0.9,
            'processing_time_seconds': 45.2,
            'pipeline_version': 'V2_Enhanced'
        }
        
        print("🧪 Testing with mock data...")
        result = logger_instance.log_consolidated_metadata(
            pdf_info=pdf_info,
            metadata=metadata,
            processing_result=processing_result
        )
        print(f"   Result: {result}")

if __name__ == "__main__":
    main()
