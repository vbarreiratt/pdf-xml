#!/usr/bin/env python3
"""
Metadata Storage for Maestro Pipeline
Structured storage for Gemini-extracted metadata with BPM inference
"""

import json
import os
from datetime import datetime
from typing import Dict, Any, Optional, List
import pandas as pd
from pathlib import Path
import logging

# Try to import config from parent directory
try:
    from config import config
except ImportError:
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from config import config

logger = logging.getLogger(__name__)

class MetadataStorage:
    """Manages structured storage of Gemini-extracted metadata"""
    
    REQUIRED_FIELDS = ['title', 'composer', 'genre', 'key', 'dedication', 'bpm']
    
    def __init__(self, storage_dir: Optional[str] = None):
        """
        Initialize metadata storage
        
        Args:
            storage_dir: Directory for metadata storage (default: config.DATA_DIR/metadata)
        """
        self.storage_dir = Path(storage_dir) if storage_dir else config.DATA_DIR / "metadata"
        self.json_file = self.storage_dir / "extracted_metadata.json"
        self.csv_file = self.storage_dir / "metadata_database.csv"
        
        # Create directory if it doesn't exist
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize storage files
        self._initialize_storage()
        
        logger.info(f"MetadataStorage initialized: {self.storage_dir}")
    
    def _initialize_storage(self):
        """Initialize storage files if they don't exist"""
        try:
            # Initialize JSON file
            if not self.json_file.exists():
                with open(self.json_file, 'w', encoding='utf-8') as f:
                    json.dump({}, f, ensure_ascii=False, indent=2)
                logger.info(f"Created JSON metadata file: {self.json_file}")
            
            # Initialize CSV file with headers
            if not self.csv_file.exists():
                df = pd.DataFrame(columns=[
                    'file_id', 'timestamp', 'title', 'composer', 'genre', 
                    'key', 'dedication', 'bpm', 'confidence_score',
                    's3_uri', 'sha256', 'extraction_success', 'processing_notes',
                    'gemini_raw_response'
                ])
                df.to_csv(self.csv_file, index=False, encoding='utf-8')
                logger.info(f"Created CSV metadata file: {self.csv_file}")
                
        except Exception as e:
            logger.error(f"Error initializing storage: {e}")
            raise
    
    def save_metadata(self, file_id: str, metadata: Dict[str, Any], 
                     s3_uri: str, sha256: str = None, confidence_score: float = None,
                     gemini_raw_response: str = None) -> bool:
        """
        Save Gemini-extracted metadata with structured format
        
        Args:
            file_id: Unique file identifier (work_slug)
            metadata: Dictionary with extracted metadata
            s3_uri: S3 URI of the original file
            sha256: SHA256 hash of the file from manifest
            confidence_score: Confidence score of extraction (0.0-1.0)
            gemini_raw_response: Raw response from Gemini for debugging
            
        Returns:
            bool: True if saved successfully
        """
        try:
            timestamp = datetime.now().isoformat()
            
            # Structure metadata with required fields
            structured_metadata = {
                'file_id': file_id,
                'timestamp': timestamp,
                'title': self._clean_text(metadata.get('title', '')),
                'composer': self._clean_text(metadata.get('composer', '')),
                'genre': self._clean_text(metadata.get('genre', '')),
                'key': self._clean_text(metadata.get('key', '')),
                'dedication': self._clean_text(metadata.get('dedication', '')),
                'bpm': self._parse_bpm(metadata.get('bpm', '')),
                'confidence_score': confidence_score or 0.0,
                's3_uri': s3_uri,
                'sha256': sha256 or '',
                'extraction_success': self._is_extraction_successful(metadata),
                'processing_notes': metadata.get('notes', ''),
                'gemini_raw_response': gemini_raw_response or '',
                'raw_metadata': metadata  # Keep original for reference
            }
            
            # Save to both JSON and CSV
            self._save_to_json(file_id, structured_metadata)
            self._save_to_csv(structured_metadata)
            
            logger.info(f"✅ Metadata saved for {file_id}: {structured_metadata['title']} by {structured_metadata['composer']}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving metadata for {file_id}: {e}")
            return False
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text fields"""
        if not text or text == 'N/A':
            return ''
        return str(text).strip()
    
    def _parse_bpm(self, bpm_value: Any) -> Optional[int]:
        """Parse BPM value to integer"""
        if not bpm_value or bpm_value == 'N/A':
            return None
        
        try:
            # Handle various BPM formats
            bpm_str = str(bpm_value).strip()
            
            # Extract number from strings like "120 BPM", "Andante (72)", etc.
            import re
            numbers = re.findall(r'\d+', bpm_str)
            if numbers:
                bpm = int(numbers[0])
                # Validate reasonable BPM range
                if 40 <= bpm <= 200:
                    return bpm
            
            return None
            
        except (ValueError, TypeError):
            return None
    
    def _is_extraction_successful(self, metadata: Dict[str, Any]) -> bool:
        """Determine if metadata extraction was successful"""
        # Consider successful if we have at least title OR composer
        title = metadata.get('title', '').strip()
        composer = metadata.get('composer', '').strip()
        
        return bool(title and title != 'N/A') or bool(composer and composer != 'N/A')
    
    def _save_to_json(self, file_id: str, metadata: Dict[str, Any]):
        """Save metadata to JSON file (complete history)"""
        try:
            # Load existing data
            with open(self.json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Add new metadata
            data[file_id] = metadata
            
            # Save back to file
            with open(self.json_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.error(f"Error saving to JSON: {e}")
            raise
    
    def _save_to_csv(self, metadata: Dict[str, Any]):
        """Append metadata to CSV database"""
        try:
            # Prepare CSV row (exclude raw_metadata for CSV)
            csv_row = {k: v for k, v in metadata.items() if k != 'raw_metadata'}
            
            # Convert to DataFrame
            df = pd.DataFrame([csv_row])
            
            # Append to existing CSV
            df.to_csv(self.csv_file, mode='a', header=False, index=False, encoding='utf-8')
            
        except Exception as e:
            logger.error(f"Error saving to CSV: {e}")
            raise
    
    def get_metadata(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve metadata for a specific file"""
        try:
            with open(self.json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data.get(file_id)
        except Exception as e:
            logger.error(f"Error retrieving metadata for {file_id}: {e}")
            return None
    
    def search_by_composer(self, composer: str) -> pd.DataFrame:
        """Search all works by a composer"""
        try:
            df = pd.read_csv(self.csv_file, encoding='utf-8')
            return df[df['composer'].str.contains(composer, case=False, na=False)]
        except Exception as e:
            logger.error(f"Error searching by composer: {e}")
            return pd.DataFrame()
    
    def search_by_genre(self, genre: str) -> pd.DataFrame:
        """Search all works by genre"""
        try:
            df = pd.read_csv(self.csv_file, encoding='utf-8')
            return df[df['genre'].str.contains(genre, case=False, na=False)]
        except Exception as e:
            logger.error(f"Error searching by genre: {e}")
            return pd.DataFrame()
    
    def search_by_key(self, key: str) -> pd.DataFrame:
        """Search all works by musical key"""
        try:
            df = pd.read_csv(self.csv_file, encoding='utf-8')
            return df[df['key'].str.contains(key, case=False, na=False)]
        except Exception as e:
            logger.error(f"Error searching by key: {e}")
            return pd.DataFrame()
    
    def search_by_bpm_range(self, min_bpm: int, max_bpm: int) -> pd.DataFrame:
        """Search works within BPM range"""
        try:
            df = pd.read_csv(self.csv_file, encoding='utf-8')
            df['bpm'] = pd.to_numeric(df['bpm'], errors='coerce')
            return df[(df['bpm'] >= min_bpm) & (df['bpm'] <= max_bpm)]
        except Exception as e:
            logger.error(f"Error searching by BPM range: {e}")
            return pd.DataFrame()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics of the metadata collection"""
        try:
            df = pd.read_csv(self.csv_file, encoding='utf-8')
            
            if len(df) == 0:
                return {'total_files': 0, 'message': 'No metadata found'}
            
            # Convert BPM to numeric for statistics
            df['bpm'] = pd.to_numeric(df['bpm'], errors='coerce')
            
            stats = {
                'total_files': len(df),
                'successful_extractions': int(df['extraction_success'].sum()),
                'success_rate': float(df['extraction_success'].mean()),
                'unique_composers': int(df['composer'].nunique()),
                'unique_genres': int(df['genre'].nunique()),
                'unique_keys': int(df['key'].nunique()),
                'most_common_composer': df['composer'].mode().iloc[0] if len(df) > 0 else None,
                'most_common_genre': df['genre'].mode().iloc[0] if len(df) > 0 else None,
                'most_common_key': df['key'].mode().iloc[0] if len(df) > 0 else None,
                'average_confidence': float(df['confidence_score'].mean()),
                'bpm_statistics': {
                    'count': int(df['bpm'].notna().sum()),
                    'average': float(df['bpm'].mean()) if df['bpm'].notna().any() else None,
                    'min': float(df['bpm'].min()) if df['bpm'].notna().any() else None,
                    'max': float(df['bpm'].max()) if df['bpm'].notna().any() else None,
                    'median': float(df['bpm'].median()) if df['bpm'].notna().any() else None
                }
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error calculating statistics: {e}")
            return {'error': str(e)}
    
    def export_to_excel(self, output_path: Optional[str] = None) -> bool:
        """Export all metadata to Excel file"""
        try:
            if not output_path:
                output_path = self.storage_dir / "metadata_export.xlsx"
            
            df = pd.read_csv(self.csv_file, encoding='utf-8')
            
            # Create Excel writer with multiple sheets
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # Main data sheet
                df.to_excel(writer, sheet_name='Metadata', index=False)
                
                # Statistics sheet
                stats = self.get_statistics()
                stats_df = pd.DataFrame([stats])
                stats_df.to_excel(writer, sheet_name='Statistics', index=False)
                
                # Composers summary
                composer_summary = df.groupby('composer').size().reset_index(name='count')
                composer_summary = composer_summary.sort_values('count', ascending=False)
                composer_summary.to_excel(writer, sheet_name='Composers', index=False)
                
                # Genres summary
                genre_summary = df.groupby('genre').size().reset_index(name='count')
                genre_summary = genre_summary.sort_values('count', ascending=False)
                genre_summary.to_excel(writer, sheet_name='Genres', index=False)
            
            logger.info(f"✅ Metadata exported to: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error exporting to Excel: {e}")
            return False
    
    def get_all_metadata(self) -> pd.DataFrame:
        """Get all metadata as DataFrame"""
        try:
            return pd.read_csv(self.csv_file, encoding='utf-8')
        except Exception as e:
            logger.error(f"Error loading all metadata: {e}")
            return pd.DataFrame()
    
    def backup_metadata(self, backup_path: Optional[str] = None) -> bool:
        """Create backup of metadata files"""
        try:
            if not backup_path:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_path = self.storage_dir / f"backup_{timestamp}"
            
            backup_dir = Path(backup_path)
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy JSON and CSV files
            import shutil
            shutil.copy2(self.json_file, backup_dir / "extracted_metadata.json")
            shutil.copy2(self.csv_file, backup_dir / "metadata_database.csv")
            
            logger.info(f"✅ Metadata backup created: {backup_dir}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error creating backup: {e}")
            return False