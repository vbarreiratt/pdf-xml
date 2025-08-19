#!/usr/bin/env python3
"""
Enhanced S3Manager with manifest integration for SHA256 and original names
"""

import boto3
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from botocore.exceptions import ClientError, NoCredentialsError

# Try to import config from parent directory
try:
    from config import config
except ImportError:
    import sys
    sys.path.append(str(Path(__file__).parent.parent))
    from config import config

logger = logging.getLogger(__name__)

class S3Manager:
    """Enhanced S3 manager with manifest integration for metadata logging"""
    
    def __init__(self):
        """Initialize S3 client with configured profile"""
        try:
            self.session = boto3.Session(profile_name=config.AWS_PROFILE)
            self.s3 = self.session.client('s3')
            self.bucket = config.S3_BUCKET
            
            # Load manifest on initialization
            self.manifest = self.load_manifest()
            self.manifest_lookup = self._build_manifest_lookup()
            
            logger.info(f"S3Manager initialized with {len(self.manifest_lookup)} manifest entries")
        except NoCredentialsError:
            logger.error("AWS credentials not found. Check AWS_PROFILE configuration.")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {str(e)}")
            raise
    
    @property
    def bucket_name(self) -> str:
        """Get the S3 bucket name"""
        return self.bucket
    
    def _build_manifest_lookup(self) -> Dict[str, Dict]:
        """Build lookup table from manifest for quick access by S3 key, filename, or partial path"""
        lookup = {}
        
        for entry in self.manifest.get('files', []):
            work_slug = entry.get('work_slug', '')
            original_name = entry.get('original_name', '')
            s3_key = entry.get('s3_key', '')
            
            # PRIORITY 1: Index by exact S3 key (most important for matching)
            if s3_key:
                lookup[s3_key] = entry
                sha256_val = entry.get('sha256', 'MISSING')
                sha256_preview = str(sha256_val)[:8] if sha256_val and str(sha256_val) != 'nan' else 'MISSING'
                logger.debug(f"Indexed by S3 key: {s3_key} -> SHA256: {sha256_preview}")
            
            # PRIORITY 2: Index by work_slug
            if work_slug:
                lookup[work_slug] = entry
            
            # PRIORITY 3: Index by original filename variations
            if original_name:
                name_without_ext = Path(original_name).stem
                lookup[name_without_ext] = entry
                lookup[original_name] = entry  # Also full filename
            
            # PRIORITY 4: Index by S3 key stem (fallback)
            if s3_key:
                s3_stem = Path(s3_key).stem
                lookup[s3_stem] = entry
        
        logger.info(f"Built manifest lookup with {len(lookup)} index entries for {len(self.manifest.get('files', []))} files")
        return lookup
    
    def test_connection(self) -> bool:
        """Test S3 connection and bucket access"""
        try:
            self.s3.head_bucket(Bucket=self.bucket)
            logger.info(f"Successfully connected to S3 bucket: {self.bucket}")
            return True
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                logger.error(f"Bucket {self.bucket} not found")
            elif error_code == '403':
                logger.error(f"Access denied to bucket {self.bucket}")
            else:
                logger.error(f"Error accessing bucket: {str(e)}")
            return False
    
    def load_manifest(self) -> Dict:
        """Load and parse manifest CSV from S3"""
        try:
            # Try the CSV manifest first
            manifest_key = "manifests/files_manifest_2025-08-18.csv"
            logger.info(f"Attempting to load CSV manifest from: {manifest_key}")
            response = self.s3.get_object(Bucket=self.bucket, Key=manifest_key)
            
            import pandas as pd
            import io
            
            # Parse CSV content
            csv_content = response['Body'].read().decode('utf-8')
            logger.info(f"CSV content loaded, size: {len(csv_content)} characters")
            df = pd.read_csv(io.StringIO(csv_content))
            logger.info(f"CSV parsed successfully, {len(df)} rows")
            
            # Convert DataFrame to manifest format
            files = []
            for _, row in df.iterrows():
                # Map CSV columns to manifest format
                s3_uri = row.get('s3_uri', '')
                sha256_hash = row.get('sha256', '')
                
                # Handle NaN values in SHA256
                if pd.isna(sha256_hash) or str(sha256_hash) == 'nan':
                    sha256_hash = ''
                
                entry = {
                    'work_slug': row.get('work_slug', ''),
                    'original_name': s3_uri.split('/')[-1] if s3_uri else '',  # Extract filename from s3_uri
                    's3_key': s3_uri.replace('s3://maestro-br-partituras/', '') if s3_uri else '',  # Convert s3_uri to key
                    'sha256': str(sha256_hash) if sha256_hash else '',
                    'upload_date': row.get('download_dt_br', ''),
                    'source': row.get('source', 'csv_manifest'),
                    'size': row.get('bytes', 0),
                    'last_modified': row.get('download_dt_br', '')
                }
                files.append(entry)
            
            manifest_data = {"files": files, "metadata": {"source": "csv_manifest", "loaded_from": manifest_key}}
            logger.info(f"Loaded CSV manifest with {len(files)} entries from {manifest_key}")
            return manifest_data
            
        except ClientError as e:
            logger.error(f"Failed to load CSV manifest: {str(e)}")
            if e.response['Error']['Code'] == 'NoSuchKey':
                logger.warning(f"CSV manifest not found at {manifest_key}")
                # Fallback to JSON manifest
                try:
                    manifest_key = "manifest.json"
                    logger.info(f"Falling back to JSON manifest: {manifest_key}")
                    response = self.s3.get_object(Bucket=self.bucket, Key=manifest_key)
                    manifest_data = json.loads(response['Body'].read().decode('utf-8'))
                    logger.info(f"Loaded JSON manifest with {len(manifest_data.get('files', []))} entries")
                    return manifest_data
                except ClientError:
                    logger.warning("Neither CSV nor JSON manifest found, creating empty manifest")
                    return {"files": [], "metadata": {}}
            else:
                logger.error(f"Failed to load manifest: {str(e)}")
                raise
        except Exception as e:
            logger.error(f"Unexpected error loading CSV manifest: {str(e)}")
            # Try JSON fallback
            try:
                manifest_key = "manifest.json"
                logger.info(f"Falling back to JSON manifest: {manifest_key}")
                response = self.s3.get_object(Bucket=self.bucket, Key=manifest_key)
                manifest_data = json.loads(response['Body'].read().decode('utf-8'))
                logger.info(f"Loaded JSON manifest with {len(manifest_data.get('files', []))} entries")
                return manifest_data
            except:
                logger.warning("All manifest loading methods failed, creating empty manifest")
                return {"files": [], "metadata": {}}
    
    def get_manifest_entry(self, identifier: str) -> Optional[Dict]:
        """
        Get manifest entry by S3 key, work_slug, original name, or partial path
        
        Args:
            identifier: S3 key, work_slug, original filename, or partial path
            
        Returns:
            Dict with manifest entry or None if not found
        """
        # PRIORITY 1: Try exact S3 key match first (most reliable)
        exact_entry = self.manifest_lookup.get(identifier)
        if exact_entry:
            logger.debug(f"Found manifest entry by exact key: {identifier}")
            return exact_entry
        
        # PRIORITY 2: Try filename without path
        filename = Path(identifier).name
        filename_entry = self.manifest_lookup.get(filename)
        if filename_entry:
            logger.debug(f"Found manifest entry by filename: {filename}")
            return filename_entry
        
        # PRIORITY 3: Try stem (filename without extension)  
        stem = Path(identifier).stem
        stem_entry = self.manifest_lookup.get(stem)
        if stem_entry:
            logger.debug(f"Found manifest entry by stem: {stem}")
            return stem_entry
        
        # Log the failed lookup for debugging
        logger.warning(f"No manifest entry found for identifier: {identifier}")
        logger.debug(f"Tried: exact='{identifier}', filename='{filename}', stem='{stem}'")
        return None
    
    def list_files(self, prefix: str = '', file_type: str = None) -> List[str]:
        """List files from manifest with optional prefix and type filtering"""
        try:
            files = []
            
            for entry in self.manifest.get('files', []):
                s3_key = entry.get('s3_key', '')
                original_name = entry.get('original_name', '')
                
                # Apply prefix filter
                if prefix and not s3_key.startswith(prefix):
                    continue
                
                # Apply file type filter
                if file_type:
                    if not (s3_key.lower().endswith(f'.{file_type.lower()}') or 
                           original_name.lower().endswith(f'.{file_type.lower()}')):
                        continue
                
                # Return the filename (original_name if available, otherwise s3_key)
                filename = original_name if original_name else s3_key
                if filename:
                    files.append(filename)
            
            return files
            
        except Exception as e:
            logger.error(f"Failed to list files: {str(e)}")
            return []
    
    def list_pdfs_with_manifest(self, prefix: str = None, limit: int = None) -> List[Dict]:
        """List PDF files with enhanced information from manifest"""
        try:
            prefix = prefix or config.S3_PREFIX_PDFs
            paginator = self.s3.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket, Prefix=prefix)
            
            pdf_files = []
            for page in pages:
                if 'Contents' in page:
                    for obj in page['Contents']:
                        if obj['Key'].lower().endswith('.pdf'):
                            # Basic S3 info
                            pdf_info = {
                                'key': obj['Key'],
                                'size': obj['Size'],
                                'last_modified': obj['LastModified'],
                                'work_slug': Path(obj['Key']).stem,
                                'etag': obj.get('ETag', '')
                            }
                            
                            # Enhance with manifest data
                            manifest_entry = self.get_manifest_entry(obj['Key'])
                            if not manifest_entry:
                                # Try with work_slug
                                manifest_entry = self.get_manifest_entry(pdf_info['work_slug'])
                            
                            if manifest_entry:
                                pdf_info.update({
                                    'original_name': manifest_entry.get('original_name', ''),
                                    'sha256': manifest_entry.get('sha256', manifest_entry.get('hash', '')),
                                    'upload_date': manifest_entry.get('upload_date', ''),
                                    'source': manifest_entry.get('source', ''),
                                    'manifest_entry': manifest_entry  # Full entry for reference
                                })
                            else:
                                # No manifest entry found
                                pdf_info.update({
                                    'original_name': Path(obj['Key']).name,
                                    'sha256': '',
                                    'upload_date': '',
                                    'source': 'unknown',
                                    'manifest_entry': None
                                })
                                logger.warning(f"No manifest entry found for: {obj['Key']}")
                            
                            pdf_files.append(pdf_info)
                            
                            if limit and len(pdf_files) >= limit:
                                break
                if limit and len(pdf_files) >= limit:
                    break
            
            logger.info(f"Found {len(pdf_files)} PDF files with manifest data")
            return pdf_files
        except Exception as e:
            logger.error(f"Failed to list PDFs with manifest: {str(e)}")
            return []
    
    def get_test_flight_pdfs_with_manifest(self, count: int = 200) -> List[Dict]:
        """Get first N PDFs for test flight processing with manifest data"""
        all_pdfs = self.list_pdfs_with_manifest()
        
        if not all_pdfs:
            logger.warning("No PDFs found in bucket")
            return []
        
        test_pdfs = all_pdfs[:count]
        logger.info(f"Selected {len(test_pdfs)} PDFs for test flight with manifest data")
        
        # Log manifest coverage
        with_manifest = sum(1 for pdf in test_pdfs if pdf.get('sha256'))
        logger.info(f"Manifest coverage: {with_manifest}/{len(test_pdfs)} PDFs have SHA256")
        
        return test_pdfs
    
    def download_file(self, s3_key: str, local_path: str) -> bool:
        """Generic method to download any file from S3"""
        try:
            Path(local_path).parent.mkdir(parents=True, exist_ok=True)
            self.s3.download_file(self.bucket, s3_key, local_path)
            logger.debug(f"Downloaded {s3_key} to {local_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to download {s3_key}: {str(e)}")
            return False
    
    def get_s3_uri(self, key: str) -> str:
        """Generate S3 URI for given key"""
        return f"s3://{self.bucket}/{key}"
    
    def save_manifest(self, manifest_data: Dict) -> bool:
        """Save updated manifest.json to S3"""
        try:
            manifest_json = json.dumps(manifest_data, indent=2, ensure_ascii=False)
            self.s3.put_object(
                Bucket=self.bucket,
                Key="manifest.json",
                Body=manifest_json.encode('utf-8'),
                ContentType='application/json'
            )
            logger.info("Manifest saved successfully")
            
            # Update internal manifest and lookup
            self.manifest = manifest_data
            self.manifest_lookup = self._build_manifest_lookup()
            
            return True
        except Exception as e:
            logger.error(f"Failed to save manifest: {str(e)}")
            return False
    
    def update_manifest_entry(self, work_slug: str, updates: Dict) -> bool:
        """Update specific entry in manifest"""
        try:
            # Find and update entry
            for file_entry in self.manifest.get('files', []):
                if file_entry.get('work_slug') == work_slug:
                    file_entry.update(updates)
                    break
            else:
                # Create new entry if not found
                new_entry = {'work_slug': work_slug}
                new_entry.update(updates)
                self.manifest.setdefault('files', []).append(new_entry)
            
            return self.save_manifest(self.manifest)
        except Exception as e:
            logger.error(f"Failed to update manifest entry for {work_slug}: {str(e)}")
            return False
    
    def get_manifest_statistics(self) -> Dict:
        """Get statistics about the manifest"""
        try:
            files = self.manifest.get('files', [])
            
            stats = {
                'total_files': len(files),
                'files_with_sha256': sum(1 for f in files if f.get('sha256') or f.get('hash')),
                'files_with_original_name': sum(1 for f in files if f.get('original_name')),
                'unique_sources': len(set(f.get('source', 'unknown') for f in files)),
                'sources': list(set(f.get('source', 'unknown') for f in files))
            }
            
            if stats['total_files'] > 0:
                stats['sha256_coverage'] = stats['files_with_sha256'] / stats['total_files']
                stats['name_coverage'] = stats['files_with_original_name'] / stats['total_files']
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get manifest statistics: {str(e)}")
            return {}
    
    def upload_musicxml(self, local_path: Path, work_slug: str) -> Optional[str]:
        """Upload MusicXML file to S3 and return S3 URI"""
        try:
            s3_key = f"{config.S3_PREFIX_MUSICXML}{work_slug}.musicxml"
            extra_args = {'ContentType': 'application/vnd.recordare.musicxml+xml'}
            
            self.s3.upload_file(
                str(local_path),
                self.bucket,
                s3_key,
                ExtraArgs=extra_args
            )
            
            s3_uri = f"s3://{self.bucket}/{s3_key}"
            logger.info(f"Uploaded MusicXML to {s3_uri}")
            return s3_uri
        except Exception as e:
            logger.error(f"Failed to upload MusicXML for {work_slug}: {str(e)}")
            return None
    
    def save_musicxml_locally(self, musicxml_content: str, work_slug: str) -> Optional[str]:
        """Save MusicXML content to local output directory"""
        try:
            output_path = config.OUTPUT_DIR / f"{work_slug}.musicxml"
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(musicxml_content)
            
            logger.info(f"Saved MusicXML locally: {output_path}")
            return str(output_path)
        except Exception as e:
            logger.error(f"Failed to save MusicXML locally for {work_slug}: {str(e)}")
            return None