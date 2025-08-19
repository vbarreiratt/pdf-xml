#!/usr/bin/env python3
"""
PDF Splitter - Separação automática de capa vs páginas musicais
MISSÃO 2: Componente dedicado conforme Prompt V2

CRÍTICO: Gemini processa capa, Audiveris processa só páginas musicais
"""

import fitz  # PyMuPDF
from pathlib import Path
from typing import Tuple, Optional, Dict, List
import logging
import tempfile
import shutil

class PDFSplitter:
    """
    Separador automático de PDFs de partituras brasileiras
    Separa capa (página 1) das páginas musicais (páginas 2+)
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def split_cover_and_music(self, pdf_path: Path, output_dir: Optional[Path] = None) -> Dict:
        """
        Split PDF into cover page and musical pages
        
        Args:
            pdf_path: Path to input PDF
            output_dir: Directory for output files (defaults to temp)
            
        Returns:
            Dict with paths to cover and musical pages PDFs
        """
        try:
            if output_dir is None:
                output_dir = Path(tempfile.mkdtemp(prefix="pdf_split_"))
            
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Open PDF document
            doc = fitz.open(str(pdf_path))
            
            if doc.page_count < 1:
                return {
                    'success': False,
                    'error': 'PDF has no pages',
                    'page_count': 0
                }
            
            # Generate output filenames
            base_name = pdf_path.stem
            cover_path = output_dir / f"{base_name}_cover.pdf"
            music_path = output_dir / f"{base_name}_music.pdf"
            
            # Extract cover page (page 1)
            cover_success = self._extract_cover_page(doc, cover_path)
            
            # Extract musical pages (pages 2+)
            music_success, music_pages = self._extract_musical_pages(doc, music_path)
            
            doc.close()
            
            result = {
                'success': cover_success and music_success,
                'page_count': doc.page_count,
                'cover_path': str(cover_path) if cover_success else None,
                'music_path': str(music_path) if music_success else None,
                'cover_pages': 1 if cover_success else 0,
                'music_pages': music_pages,
                'output_dir': str(output_dir)
            }
            
            if result['success']:
                self.logger.info(f"✅ PDF split: {doc.page_count} pages → cover: {result['cover_pages']}, music: {result['music_pages']}")
            else:
                self.logger.error(f"❌ PDF split failed")
            
            return result
            
        except Exception as e:
            self.logger.error(f"PDF split error: {e}")
            return {
                'success': False,
                'error': str(e),
                'page_count': 0
            }
    
    def _extract_cover_page(self, doc: fitz.Document, cover_path: Path) -> bool:
        """Extract page 1 (cover) to separate PDF"""
        try:
            # Create new document for cover
            cover_doc = fitz.open()
            
            # Insert page 1 (index 0)
            cover_doc.insert_pdf(doc, from_page=0, to_page=0)
            
            # Save cover PDF
            cover_doc.save(str(cover_path))
            cover_doc.close()
            
            self.logger.debug(f"Extracted cover page to: {cover_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error extracting cover page: {e}")
            return False
    
    def _extract_musical_pages(self, doc: fitz.Document, music_path: Path) -> Tuple[bool, int]:
        """Extract pages 2+ (musical notation) to separate PDF"""
        try:
            if doc.page_count < 2:
                # Only cover page, no musical content
                self.logger.warning("PDF has only cover page, no musical content to extract")
                return False, 0
            
            # Create new document for musical pages
            music_doc = fitz.open()
            
            # Insert pages 2+ (indices 1+)
            music_doc.insert_pdf(doc, from_page=1, to_page=doc.page_count-1)
            
            # Save musical pages PDF
            music_doc.save(str(music_path))
            music_pages_count = music_doc.page_count
            music_doc.close()
            
            self.logger.debug(f"Extracted {music_pages_count} musical pages to: {music_path}")
            return True, music_pages_count
            
        except Exception as e:
            self.logger.error(f"Error extracting musical pages: {e}")
            return False, 0
    
    def analyze_page_content(self, pdf_path: Path) -> Dict:
        """
        Analyze content of each page to understand structure
        Helps classify cover vs musical content
        """
        try:
            doc = fitz.open(str(pdf_path))
            pages_analysis = []
            
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                analysis = self._analyze_single_page(page, page_num + 1)
                pages_analysis.append(analysis)
            
            doc.close()
            
            # Overall assessment
            cover_indicators = pages_analysis[0] if pages_analysis else {}
            musical_indicators = pages_analysis[1:] if len(pages_analysis) > 1 else []
            
            return {
                'success': True,
                'total_pages': len(pages_analysis),
                'pages_analysis': pages_analysis,
                'cover_analysis': cover_indicators,
                'musical_analysis': musical_indicators,
                'split_recommended': len(pages_analysis) > 1
            }
            
        except Exception as e:
            self.logger.error(f"Page analysis error: {e}")
            return {
                'success': False,
                'error': str(e),
                'total_pages': 0
            }
    
    def _analyze_single_page(self, page: fitz.Page, page_number: int) -> Dict:
        """Analyze content of a single page"""
        try:
            # Extract text content
            text_dict = page.get_text("dict")
            text_content = page.get_text()
            
            # Count text elements
            text_blocks = text_dict.get("blocks", [])
            text_block_count = len([b for b in text_blocks if "lines" in b])
            
            # Count images
            images = page.get_images()
            image_count = len(images)
            
            # Analyze text content for indicators
            text_lower = text_content.lower()
            
            # Cover page indicators
            cover_indicators = {
                'has_title_words': any(word in text_lower for word in ['título', 'title', 'obra']),
                'has_composer_words': any(word in text_lower for word in ['compositor', 'composer', 'música de', 'by']),
                'has_publisher_words': any(word in text_lower for word in ['editora', 'publisher', 'edition', 'copyright']),
                'has_dedication': any(word in text_lower for word in ['dedicado', 'dedicated', 'para', 'to']),
                'has_metadata_layout': text_block_count > 0 and image_count < 3
            }
            
            # Musical notation indicators  
            musical_indicators = {
                'has_staff_lines': image_count > 0,  # Staff lines often appear as images
                'has_musical_symbols': any(symbol in text_content for symbol in ['♩', '♪', '♫', '♬', '𝄞', '𝄢', '𝄡']),
                'has_tempo_markings': any(tempo in text_lower for tempo in ['allegro', 'andante', 'adagio', 'presto', 'moderato']),
                'has_dynamic_markings': any(dyn in text_lower for dyn in ['forte', 'piano', 'ff', 'pp', 'mf', 'mp']),
                'high_image_content': image_count > text_block_count,
                'sparse_text': len(text_content.strip()) < 200  # Musical pages have less readable text
            }
            
            # Brazilian music specific indicators
            brazilian_indicators = {
                'has_portuguese': any(word in text_lower for word in ['música', 'brasileira', 'samba', 'choro', 'bossa nova']),
                'has_chord_symbols': any(chord in text_content for chord in ['Am', 'C7', 'Dm', 'G7', 'F', 'Em']),
                'has_lyrics': any(word in text_lower for word in ['letra', 'lyrics', 'verso', 'refrão'])
            }
            
            # Classification
            cover_score = sum(cover_indicators.values())
            musical_score = sum(musical_indicators.values())
            
            if page_number == 1:
                page_type = 'cover' if cover_score >= musical_score else 'unknown'
            else:
                page_type = 'musical' if musical_score > cover_score else 'mixed'
            
            return {
                'page_number': page_number,
                'page_type': page_type,
                'text_blocks': text_block_count,
                'image_count': image_count,
                'text_length': len(text_content),
                'cover_indicators': cover_indicators,
                'musical_indicators': musical_indicators,
                'brazilian_indicators': brazilian_indicators,
                'cover_score': cover_score,
                'musical_score': musical_score,
                'text_preview': text_content[:200].strip() if text_content else ''
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing page {page_number}: {e}")
            return {
                'page_number': page_number,
                'page_type': 'error',
                'error': str(e)
            }
    
    def validate_split_result(self, split_result: Dict) -> Dict:
        """
        Validate that the split was successful and files are usable
        """
        try:
            if not split_result.get('success'):
                return {
                    'valid': False,
                    'error': 'Split was not successful'
                }
            
            cover_path = split_result.get('cover_path')
            music_path = split_result.get('music_path')
            
            validation = {
                'valid': True,
                'cover_valid': False,
                'music_valid': False,
                'issues': []
            }
            
            # Validate cover file
            if cover_path and Path(cover_path).exists():
                try:
                    cover_doc = fitz.open(cover_path)
                    if cover_doc.page_count == 1:
                        validation['cover_valid'] = True
                    else:
                        validation['issues'].append(f"Cover should have 1 page, has {cover_doc.page_count}")
                    cover_doc.close()
                except Exception as e:
                    validation['issues'].append(f"Cover file invalid: {e}")
            else:
                validation['issues'].append("Cover file missing or inaccessible")
            
            # Validate music file
            if music_path and Path(music_path).exists():
                try:
                    music_doc = fitz.open(music_path)
                    if music_doc.page_count > 0:
                        validation['music_valid'] = True
                    else:
                        validation['issues'].append("Music file has no pages")
                    music_doc.close()
                except Exception as e:
                    validation['issues'].append(f"Music file invalid: {e}")
            else:
                # Music file might not exist if PDF only has cover
                if split_result.get('music_pages', 0) > 0:
                    validation['issues'].append("Music file missing or inaccessible")
                else:
                    validation['music_valid'] = True  # No music content expected
            
            # Overall validation
            validation['valid'] = validation['cover_valid'] and validation['music_valid']
            
            return validation
            
        except Exception as e:
            return {
                'valid': False,
                'error': f"Validation error: {e}"
            }
    
    def cleanup_split_files(self, split_result: Dict) -> bool:
        """Clean up temporary split files"""
        try:
            files_to_clean = []
            
            if split_result.get('cover_path'):
                files_to_clean.append(Path(split_result['cover_path']))
            
            if split_result.get('music_path'):
                files_to_clean.append(Path(split_result['music_path']))
            
            for file_path in files_to_clean:
                if file_path.exists():
                    file_path.unlink()
                    self.logger.debug(f"Cleaned up: {file_path}")
            
            # Clean up output directory if it's empty
            output_dir = split_result.get('output_dir')
            if output_dir:
                output_path = Path(output_dir)
                if output_path.exists() and not any(output_path.iterdir()):
                    output_path.rmdir()
                    self.logger.debug(f"Cleaned up directory: {output_path}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Cleanup error: {e}")
            return False


# Convenience functions
def split_pdf_cover_music(pdf_path: Path, output_dir: Optional[Path] = None) -> Dict:
    """Convenience function for PDF splitting"""
    splitter = PDFSplitter()
    return splitter.split_cover_and_music(pdf_path, output_dir)


def analyze_pdf_structure(pdf_path: Path) -> Dict:
    """Convenience function for PDF analysis"""
    splitter = PDFSplitter()
    return splitter.analyze_page_content(pdf_path)
