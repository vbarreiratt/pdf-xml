#!/usr/bin/env python3
"""
Google Sheets Metadata Logger
Specialized logger for metadata extraction results with PDF name and SHA256
"""

import gspread
import logging
from datetime import datetime
from typing import Dict, List, Optional
from google.auth.exceptions import GoogleAuthError
import hashlib
import json

# Try to import config from parent directory
try:
    from config import config
except ImportError:
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from config import config

logger = logging.getLogger(__name__)

class SheetsMetadataLogger:
    """Manages Google Sheets logging for both metadata extraction and conversion status"""
    
    METADATA_TAB_NAME = "metadados"
    METADATA_HEADERS = [
        'timestamp',           # Data/hora da extração
        'pdf_original_name',   # Nome original do PDF
        'work_slug',          # ID único do trabalho
        'sha256',             # SHA256 do arquivo (do manifest)
        's3_uri',             # URI completo no S3
        'title',              # Título da obra
        'composer',           # Compositor
        'genre',              # Gênero musical
        'key',                # Tonalidade
        'dedication',         # Dedicatória
        'bpm',                # BPM inferido/extraído
        'tempo_marking',      # Marcação de tempo original
        'time_signature',     # Fórmula de compasso
        'instrumentation',    # Instrumentação
        'lyricist',           # Letrista
        'publisher',          # Editora
        'year',               # Ano de publicação/composição
        'region',             # Região brasileira
                'confidence_score',   # Score de confiança (0-1)
        'extraction_method',  # Método de extração
        'bpm_inference_method',  # Método de inferência BPM
        'error_message',      # Mensagem de erro (se houver)
        'processing_notes'    # Notas adicionais
    ]
    
    # NOVA ABA: status_convert (conforme Prompt V2)
    CONVERSION_TAB_NAME = "status_convert"
    CONVERSION_HEADERS = [
        'timestamp',                    # Data/hora do processamento
        'file_id',                     # ID único do arquivo (work_slug)
        'composer',                    # Compositor extraído
        'title',                       # Título da obra
        's3_uri',                      # Localização original no S3
        'pdf_type',                    # vector/raster/hybrid (detectado)
        'conversion_status',           # success/failed/retry/review
        'quality_score',               # Score 0-1 da validação
        'processing_time_seconds',     # Tempo total de processamento
        'audiveris_warnings',          # Número de warnings do Audiveris
        'pages_processed',             # Quantas páginas musicais foram processadas
        'gemini_metadata_success',     # true/false extração metadados
        'musicxml_local_path',         # Caminho local do MusicXML gerado (não S3)
        'upload_to_s3',                # false (para test flight de validação)
        'error_message',               # Descrição do erro (se falhou)
        'retry_count',                 # Quantas tentativas foram feitas
        'human_review_needed',         # true/false precisa revisão manual
        'validation_details',          # Detalhes da validação MusicXML
        'pdf_original_name',           # Nome original do PDF
        'sha256',                      # SHA256 do arquivo
        'notes_count',                 # Número de notas detectadas
        'measures_count',              # Número de compassos
        'parts_count',                 # Número de partes/vozes
        'musicxml_file_size',          # Tamanho do arquivo MusicXML gerado
        'decision_reasoning'           # Raciocínio da decisão automática
    ]
    
    def __init__(self):
        """Initialize Google Sheets client for both metadata and conversion logging"""
        self.gc = None
        self.sheet = None
        self.metadata_worksheet = None
        self.conversion_worksheet = None
        self._initialize_client()
    
    def __init__(self):
        """Initialize Google Sheets client for metadata logging"""
        self.gc = None
        self.sheet = None
        self.metadata_worksheet = None
        self._initialize_client()
    
    def _initialize_client(self) -> bool:
        """Initialize Google Sheets client and connect to sheet"""
        try:
            self.gc = gspread.service_account(filename=config.GOOGLE_APPLICATION_CREDENTIALS)
            
            # Extract sheet ID from URL
            sheet_id = self._extract_sheet_id(config.GOOGLE_SHEET_URL)
            self.sheet = self.gc.open_by_key(sheet_id)
            
            # Get or create the metadata worksheet
            self.metadata_worksheet = self._get_or_create_metadata_worksheet()
            
            # Get or create the conversion status worksheet  
            self.conversion_worksheet = self._get_or_create_conversion_worksheet()
            
            logger.info(f"Successfully connected to Google Sheet: {self.sheet.title}")
            logger.info(f"  - Metadata tab: {self.METADATA_TAB_NAME}")
            logger.info(f"  - Conversion tab: {self.CONVERSION_TAB_NAME}")
            return True
            
        except GoogleAuthError as e:
            logger.error(f"Google authentication failed: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets client for metadata: {str(e)}")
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
            logger.info(f"Found existing metadata worksheet: {self.METADATA_TAB_NAME}")
            
            # Check if headers are correct
            existing_headers = worksheet.row_values(1)
            if not existing_headers or existing_headers != self.METADATA_HEADERS:
                self._setup_metadata_headers(worksheet)
            
            return worksheet
            
        except gspread.WorksheetNotFound:
            # Create new worksheet
            logger.info(f"Creating new metadata worksheet: {self.METADATA_TAB_NAME}")
            worksheet = self.sheet.add_worksheet(
                title=self.METADATA_TAB_NAME,
                rows=1000,
                cols=len(self.METADATA_HEADERS)
            )
            self._setup_metadata_headers(worksheet)
            return worksheet
    
    def _setup_metadata_headers(self, worksheet):
        """Setup headers in the metadata worksheet"""
        try:
            worksheet.clear()
            worksheet.append_row(self.METADATA_HEADERS)
            
            # Format headers (bold, freeze first row)
            worksheet.format('1:1', {'textFormat': {'bold': True}})
            worksheet.freeze(rows=1)
            
            # Set column widths for better readability
            worksheet.columns_auto_resize(0, len(self.METADATA_HEADERS))
            
            logger.info("Metadata headers setup completed")
        except Exception as e:
            logger.error(f"Failed to setup metadata headers: {str(e)}")
    
    def log_metadata_extraction(self, 
                               pdf_info: Dict, 
                               metadata: Dict, 
                               manifest_entry: Optional[Dict] = None) -> bool:
        """
        Log metadata extraction results to Google Sheets
        
        Args:
            pdf_info: PDF information from S3Manager
            metadata: Extracted metadata from Gemini
            manifest_entry: Entry from manifest.json with SHA256
            
        Returns:
            bool: Success status
        """
        try:
            # Extract PDF original name from key
            pdf_key = pdf_info.get('key', '')
            pdf_original_name = pdf_key.split('/')[-1] if '/' in pdf_key else pdf_key
            
            # Get SHA256 from manifest entry
            sha256 = ''
            if manifest_entry:
                sha256 = manifest_entry.get('sha256', manifest_entry.get('hash', ''))
            
            # If no SHA256 in manifest, try to compute from available data
            if not sha256 and pdf_info.get('etag'):
                # Use ETag as fallback (not perfect but better than nothing)
                sha256 = pdf_info['etag'].strip('"')
            
            # Prepare row data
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
                'gemini_raw_response': self._truncate_text(metadata.get('raw_response', ''), 500),
                'processing_notes': metadata.get('notes', '')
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
            
            # Append to worksheet
            self.metadata_worksheet.append_row(row_values)
            
            logger.info(f"✅ Logged metadata to Google Sheets: {metadata.get('title', 'Unknown')} by {metadata.get('composer', 'Unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to log metadata to Google Sheets: {str(e)}")
            return False
    
    def _truncate_text(self, text: str, max_length: int) -> str:
        """Truncate text to maximum length"""
        if not text:
            return ''
        text = str(text)
        if len(text) <= max_length:
            return text
        return text[:max_length-3] + '...'
    
    def get_metadata_stats(self) -> Dict:
        """Get statistics from the metadata worksheet"""
        try:
            if not self.metadata_worksheet:
                return {}
            
            # Get all data
            all_values = self.metadata_worksheet.get_all_values()
            if len(all_values) <= 1:  # Only headers
                return {'total_entries': 0}
            
            # Skip header row
            data_rows = all_values[1:]
            
            # Calculate basic stats
            stats = {
                'total_entries': len(data_rows),
                'unique_composers': len(set(row[6] for row in data_rows if row[6])),  # composer column
                'unique_genres': len(set(row[7] for row in data_rows if row[7])),     # genre column
                'unique_keys': len(set(row[8] for row in data_rows if row[8])),       # key column
                'entries_with_bpm': sum(1 for row in data_rows if row[10]),           # bpm column
                'entries_with_dedication': sum(1 for row in data_rows if row[9]),     # dedication column
                'latest_entry': data_rows[-1][0] if data_rows else None,             # timestamp of last entry
            }
            
            # Calculate average confidence
            confidences = []
            for row in data_rows:
                try:
                    if row[18]:  # confidence_score column
                        confidences.append(float(row[18]))
                except (ValueError, IndexError):
                    pass
            
            if confidences:
                stats['average_confidence'] = sum(confidences) / len(confidences)
                stats['min_confidence'] = min(confidences)
                stats['max_confidence'] = max(confidences)
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get metadata stats: {str(e)}")
            return {}
    
    def search_metadata(self, search_term: str, column: str = 'title') -> List[Dict]:
        """
        Search metadata in the worksheet
        
        Args:
            search_term: Term to search for
            column: Column to search in ('title', 'composer', 'genre', etc.)
            
        Returns:
            List of matching entries
        """
        try:
            if not self.metadata_worksheet:
                return []
            
            # Get column index
            if column not in self.METADATA_HEADERS:
                logger.error(f"Invalid column: {column}")
                return []
            
            col_index = self.METADATA_HEADERS.index(column)
            
            # Get all data
            all_values = self.metadata_worksheet.get_all_values()
            if len(all_values) <= 1:
                return []
            
            # Search for matches
            matches = []
            for row in all_values[1:]:  # Skip header
                if len(row) > col_index and search_term.lower() in row[col_index].lower():
                    # Convert row to dict
                    entry = {}
                    for i, header in enumerate(self.METADATA_HEADERS):
                        entry[header] = row[i] if i < len(row) else ''
                    matches.append(entry)
            
            return matches
            
        except Exception as e:
            logger.error(f"Failed to search metadata: {str(e)}")
            return []
    
    def test_connection(self) -> bool:
        """Test connection to Google Sheets metadata worksheet"""
        try:
            if not self.metadata_worksheet:
                return False
            
            # Try to read first row
            headers = self.metadata_worksheet.row_values(1)
            logger.info(f"Metadata sheet connection test successful. Headers: {len(headers)} columns")
            return True
            
        except Exception as e:
            logger.error(f"Metadata sheet connection test failed: {str(e)}")
            return False
    
    def backup_metadata_sheet(self, backup_name: str = None) -> bool:
        """Create a backup copy of the metadata worksheet"""
        try:
            if not backup_name:
                backup_name = f"metadados_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Duplicate the worksheet
            self.metadata_worksheet.duplicate(new_sheet_name=backup_name)
            logger.info(f"✅ Created backup of metadata sheet: {backup_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to backup metadata sheet: {str(e)}")
            return False
    
    def _get_or_create_conversion_worksheet(self):
        """Get existing conversion worksheet or create new one"""
        try:
            # Try to get existing worksheet
            worksheet = self.sheet.worksheet(self.CONVERSION_TAB_NAME)
            logger.info(f"Found existing conversion worksheet: {self.CONVERSION_TAB_NAME}")
            
            # Check if headers are correct
            existing_headers = worksheet.row_values(1)
            if not existing_headers or existing_headers != self.CONVERSION_HEADERS:
                self._setup_conversion_headers(worksheet)
            
            return worksheet
            
        except gspread.WorksheetNotFound:
            # Create new worksheet
            logger.info(f"Creating new conversion worksheet: {self.CONVERSION_TAB_NAME}")
            worksheet = self.sheet.add_worksheet(
                title=self.CONVERSION_TAB_NAME,
                rows=1000,
                cols=len(self.CONVERSION_HEADERS)
            )
            self._setup_conversion_headers(worksheet)
            return worksheet
            
        except Exception as e:
            logger.error(f"Failed to create conversion worksheet: {str(e)}")
            return None
    
    def _setup_conversion_headers(self, worksheet):
        """Setup headers in the conversion status worksheet"""
        try:
            worksheet.clear()
            worksheet.append_row(self.CONVERSION_HEADERS)
            
            # Format headers (bold, freeze first row)
            worksheet.format('1:1', {'textFormat': {'bold': True}})
            worksheet.freeze(rows=1)
            
            # Set column widths for better readability
            worksheet.columns_auto_resize(0, len(self.CONVERSION_HEADERS))
            
            logger.info("Conversion headers setup completed")
        except Exception as e:
            logger.error(f"Failed to setup conversion headers: {str(e)}")
    
    def log_conversion_status(self, conversion_result: Dict) -> bool:
        """
        Log conversion status to Google Sheets (aba status_convert)
        Conforme especificação do Prompt V2
        
        Args:
            conversion_result: Resultado completo da conversão com todos os dados
            
        Returns:
            bool: Success status
        """
        try:
            if not self.conversion_worksheet:
                logger.error("Conversion worksheet not available")
                return False
            
            # Preparar dados para logging conforme headers definidos
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Extrair dados do resultado
            pdf_info = conversion_result.get('pdf_info', {})
            metadata_result = conversion_result.get('metadata_result', {})
            audiveris_result = conversion_result.get('audiveris_result', {})
            validation_result = conversion_result.get('validation_result', {})
            decision_info = conversion_result.get('decision_info', {})
            timing_info = conversion_result.get('timing_info', {})
            
            # Construir linha de dados
            row_data = [
                timestamp,                                           # timestamp
                pdf_info.get('work_slug', ''),                     # file_id 
                metadata_result.get('composer', ''),               # composer
                metadata_result.get('title', ''),                  # title
                pdf_info.get('s3_uri', ''),                       # s3_uri
                audiveris_result.get('pdf_type', ''),             # pdf_type
                conversion_result.get('final_status', 'unknown'), # conversion_status
                validation_result.get('score', 0.0),              # quality_score
                timing_info.get('total_seconds', 0),              # processing_time_seconds
                audiveris_result.get('warnings_count', 0),        # audiveris_warnings
                audiveris_result.get('pages_processed', 0),       # pages_processed
                metadata_result.get('success', False),            # gemini_metadata_success
                audiveris_result.get('output_path', ''),          # musicxml_local_path
                conversion_result.get('upload_to_s3', False),     # upload_to_s3
                conversion_result.get('error_message', ''),       # error_message
                conversion_result.get('retry_count', 0),          # retry_count
                decision_info.get('human_review_needed', False),  # human_review_needed
                validation_result.get('assessment', ''),          # validation_details
                pdf_info.get('original_name', ''),               # pdf_original_name
                pdf_info.get('sha256', ''),                      # sha256
                validation_result.get('metrics', {}).get('notes_count', 0),     # notes_count
                validation_result.get('metrics', {}).get('measures_count', 0),  # measures_count
                validation_result.get('metrics', {}).get('parts_count', 0),     # parts_count
                validation_result.get('metrics', {}).get('file_size', 0),       # musicxml_file_size
                decision_info.get('reasoning', '')               # decision_reasoning
            ]
            
            # Converter valores booleanos para strings
            row_data = [str(item) if isinstance(item, bool) else item for item in row_data]
            
            # Adicionar linha à planilha
            self.conversion_worksheet.append_row(row_data)
            
            logger.info(f"✅ Logged conversion status: {conversion_result.get('final_status')} - {metadata_result.get('title', 'Unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to log conversion status: {str(e)}")
            return False