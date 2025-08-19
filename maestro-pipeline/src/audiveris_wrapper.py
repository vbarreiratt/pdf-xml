#!/usr/bin/env python3
"""
Audiveris Wrapper - Interface modularizada para Audiveris 5.6.2+
MISSÃO 2: Wrapper modular conforme especificado no Prompt V2

CRÍTICO: Este módulo implementa separação de páginas e classificação de PDFs
seguindo exatamente as especificações do prompt original V2.
"""

import subprocess
import shutil
import os
import asyncio
from pathlib import Path
from typing import Optional, List, Dict, Union
import logging
import tempfile
import fitz  # PyMuPDF
try:
    from . import config
    config_instance = config.config
except ImportError:
    import config
    config_instance = config.config

class AudiverisWrapper:
    """
    Wrapper Python para Audiveris CLI
    Processa APENAS páginas musicais (sem capa)
    Parâmetros adaptativos por tipo de notação
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.audiveris_exe = self._find_audiveris_executable()
        self.conversion_profiles = self._load_conversion_profiles()
    
    def _find_audiveris_executable(self) -> str:
        """Find Audiveris executable"""
        # Try different possible locations
        possible_paths = [
            "/Applications/Audiveris.app/Contents/MacOS/Audiveris",
            "audiveris-latest.jar",
            "./audiveris-latest.jar",
            str(config_instance.PROJECT_ROOT / "audiveris-latest.jar")
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        raise FileNotFoundError("Audiveris executable not found. Please install Audiveris.")
    
    def _load_conversion_profiles(self) -> Dict:
        """Load conversion profiles for different PDF types"""
        # Default profiles - can be overridden by conversion_profiles.json
        return {
            'vector': {
                'description': 'High-quality vector PDFs (MuseScore, Sibelius export)',
                'quality': 'high',
                'timeout': 180,
                'options': ['-quality', 'high']
            },
            'raster': {
                'description': 'Scanned/raster PDFs (traditional sheet music scans)',
                'quality': 'medium',
                'timeout': 300,
                'options': ['-quality', 'medium', '-noise-filter', 'true']
            },
            'hybrid': {
                'description': 'Mixed vector/raster content',
                'quality': 'medium',
                'timeout': 240,
                'options': ['-quality', 'medium']
            },
            'default': {
                'description': 'Default fallback profile',
                'quality': 'medium',
                'timeout': 240,
                'options': ['-quality', 'medium']
            }
        }
    
    def classify_pdf_type(self, pdf_path: Path) -> str:
        """
        Classify PDF type (MuseScore/Sibelius/Scan) for adaptive parameters
        Analisa APENAS páginas musicais (2+)
        """
        try:
            doc = fitz.open(str(pdf_path))
            
            if doc.page_count < 2:
                self.logger.warning(f"PDF has only {doc.page_count} page(s)")
                return 'default'
            
            # Analyze pages 2+ (musical notation, skip cover)
            vector_pages = 0
            raster_pages = 0
            
            # Sample first few musical pages for classification
            pages_to_check = min(3, doc.page_count - 1)  # Skip page 1 (cover)
            
            for page_num in range(1, 1 + pages_to_check):  # Pages 2-4 (indices 1-3)
                page = doc.load_page(page_num)
                
                # Check for vector content (fonts, paths)
                text_dict = page.get_text("dict")
                has_fonts = len(text_dict.get("blocks", [])) > 0
                
                # Check for images (raster content)
                images = page.get_images()
                has_images = len(images) > 0
                
                if has_fonts and not has_images:
                    vector_pages += 1
                elif has_images and not has_fonts:
                    raster_pages += 1
                else:
                    # Mixed content
                    pass
            
            doc.close()
            
            # Classify based on analysis
            if vector_pages > raster_pages:
                return 'vector'
            elif raster_pages > vector_pages:
                return 'raster'
            else:
                return 'hybrid'
                
        except Exception as e:
            self.logger.error(f"Error classifying PDF type: {e}")
            return 'default'
    
    async def filter_musical_pages(self, pdf_path: Path) -> Path:
        """
        Create filtered PDF with ONLY musical pages (pages 2+)
        CRITICAL: Gemini processes cover, Audiveris processes only musical notation
        """
        try:
            original_doc = fitz.open(str(pdf_path))
            
            if original_doc.page_count < 2:
                self.logger.warning(f"PDF has only {original_doc.page_count} page(s), processing as-is")
                return pdf_path
            
            # Create filtered PDF with pages 2+ (index 1+)
            filtered_doc = fitz.open()
            
            for page_num in range(1, original_doc.page_count):  # Start from page 2 (index 1)
                page = original_doc.load_page(page_num)
                filtered_doc.insert_pdf(original_doc, from_page=page_num, to_page=page_num)
            
            # Save filtered PDF
            filtered_pdf_path = pdf_path.parent / f"{pdf_path.stem}_musical_pages.pdf"
            filtered_doc.save(str(filtered_pdf_path))
            
            original_doc.close()
            filtered_doc.close()
            
            self.logger.info(f"✅ Filtered PDF: {original_doc.page_count} pages → {original_doc.page_count - 1} musical pages")
            return filtered_pdf_path
            
        except Exception as e:
            self.logger.error(f"Error filtering musical pages: {e}")
            return pdf_path
    
    async def convert_pdf_to_musicxml(self, pdf_path: Path, output_path: Path, 
                                    pdf_type: Optional[str] = None) -> Dict:
        """
        Convert PDF to MusicXML using Audiveris CLI
        Processes ONLY musical pages (skips cover)
        """
        try:
            # Step 1: Filter to musical pages only
            filtered_pdf = await self.filter_musical_pages(pdf_path)
            
            # Step 2: Classify PDF type if not provided
            if pdf_type is None:
                pdf_type = self.classify_pdf_type(filtered_pdf)
            
            # Step 3: Get conversion profile
            profile = self.conversion_profiles.get(pdf_type, self.conversion_profiles['default'])
            
            self.logger.info(f"🎼 Converting with profile: {pdf_type} - {profile['description']}")
            
            # Step 4: Run Audiveris conversion
            success = await self._run_audiveris_cli(filtered_pdf, output_path, profile)
            
            # Step 5: Cleanup filtered PDF if different from original
            if filtered_pdf != pdf_path:
                try:
                    filtered_pdf.unlink()
                except Exception as e:
                    self.logger.warning(f"Could not clean up filtered PDF: {e}")
            
            if success:
                return {
                    'success': True,
                    'output_path': str(output_path),
                    'pdf_type': pdf_type,
                    'profile_used': profile['description'],
                    'file_size': output_path.stat().st_size if output_path.exists() else 0
                }
            else:
                return {
                    'success': False,
                    'error': 'Audiveris conversion failed',
                    'pdf_type': pdf_type
                }
                
        except Exception as e:
            self.logger.error(f"Conversion error: {e}")
            return {
                'success': False,
                'error': str(e),
                'pdf_type': pdf_type or 'unknown'
            }
    
    async def _run_audiveris_cli(self, pdf_path: Path, output_path: Path, profile: Dict) -> bool:
        """Execute Audiveris CLI with timeout and error handling"""
        try:
            # Prepare command
            if self.audiveris_exe.endswith('.jar'):
                # Java JAR execution
                env = os.environ.copy()
                env['PATH'] = f"/opt/homebrew/opt/openjdk@21/bin:{env.get('PATH', '')}"
                
                cmd = [
                    'java', '-jar', self.audiveris_exe,
                    '-batch',
                    '-output', str(output_path.parent),
                    str(pdf_path)
                ] + profile.get('options', [])
            else:
                # Native app execution
                cmd = [
                    self.audiveris_exe,
                    '-batch',
                    '-output', str(output_path.parent),
                    str(pdf_path)
                ] + profile.get('options', [])
            
            self.logger.info(f"🚀 Running: {' '.join(cmd[:5])}...")
            
            # Execute with timeout
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=os.environ.copy()
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=profile.get('timeout', 240)
                )
                
                if process.returncode == 0:
                    self.logger.info("✅ Audiveris conversion completed successfully")
                    
                    # Log any warnings from stderr
                    if stderr:
                        stderr_text = stderr.decode('utf-8', errors='ignore')
                        warning_lines = [line for line in stderr_text.split('\n') 
                                       if 'warning' in line.lower() or 'warn' in line.lower()]
                        if warning_lines:
                            self.logger.warning(f"Audiveris warnings: {len(warning_lines)} found")
                    
                    return True
                else:
                    error_msg = stderr.decode('utf-8', errors='ignore') if stderr else 'Unknown error'
                    self.logger.error(f"Audiveris failed (code {process.returncode}): {error_msg[:200]}")
                    return False
                    
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                self.logger.error(f"Audiveris timeout after {profile.get('timeout', 240)} seconds")
                return False
                
        except Exception as e:
            self.logger.error(f"Audiveris CLI execution error: {e}")
            return False
    
    def get_supported_profiles(self) -> List[str]:
        """Get list of supported conversion profiles"""
        return list(self.conversion_profiles.keys())
    
    def get_profile_info(self, profile_name: str) -> Optional[Dict]:
        """Get information about a specific profile"""
        return self.conversion_profiles.get(profile_name)


# Convenience functions for backward compatibility
async def convert_pdf_to_musicxml(pdf_path: Path, output_path: Path, 
                                pdf_type: Optional[str] = None) -> Dict:
    """Convenience function for PDF to MusicXML conversion"""
    wrapper = AudiverisWrapper()
    return await wrapper.convert_pdf_to_musicxml(pdf_path, output_path, pdf_type)


def classify_pdf_type(pdf_path: Path) -> str:
    """Convenience function for PDF type classification"""
    wrapper = AudiverisWrapper()
    return wrapper.classify_pdf_type(pdf_path)
