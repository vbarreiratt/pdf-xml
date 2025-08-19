#!/usr/bin/env python3
"""
Enhanced Gemini Analyzer for Brazilian Sheet Music Metadata Extraction
Includes BPM inference and structured metadata storage integration
"""

import asyncio
import base64
import logging
from pathlib import Path
from typing import Dict, Optional, List
import json
import re

try:
    import google.generativeai as genai
except ImportError:
    genai = None

from config import config


class GeminiAnalyzer:
    """Enhanced intelligent metadata extraction using Gemini 1.5 Flash with BPM inference"""
    
    def __init__(self):
        """Initialize Gemini analyzer"""
        self.logger = logging.getLogger('GeminiAnalyzer')
        
        if not genai:
            raise ImportError("google-generativeai not installed. Run: pip install google-generativeai")
        
        if not config.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        
        # Configure Gemini
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(config.GEMINI_MODEL)
        
        # BPM inference mapping for common tempo markings
        self.tempo_bpm_mapping = {
            'largo': 45, 'larghetto': 55, 'adagio': 65, 'andante': 75,
            'moderato': 95, 'allegretto': 110, 'allegro': 125, 'vivace': 145,
            'presto': 170, 'prestissimo': 190,
            'lento': 50, 'grave': 40, 'andantino': 85,
            # Brazilian specific tempos
            'samba': 100, 'bossa nova': 120, 'choro': 130, 'frevo': 140,
            'baião': 110, 'forró': 120, 'maxixe': 115, 'marchinha': 105
        }
        
        self.logger.info(f"🧠 Enhanced Gemini Analyzer initialized with BPM inference")
    
    async def extract_metadata(self, pdf_path: Path) -> Dict:
        """
        Extract comprehensive metadata from Brazilian sheet music PDF with BPM inference
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dict with extracted metadata including inferred BPM
        """
        self.logger.info(f"🎼 Analyzing PDF with BPM inference: {pdf_path.name}")
        
        try:
            # Convert PDF to images for analysis
            images = await self._pdf_to_images(pdf_path)
            
            if not images:
                return self._empty_metadata("Failed to extract images from PDF")
            
            # Analyze with Gemini
            metadata = await self._analyze_with_gemini(images, pdf_path.stem)
            
            # Enhance with BPM inference
            metadata = self._infer_bpm(metadata)
            
            self.logger.info(f"✅ Extracted metadata with BPM for: {metadata.get('title', 'Unknown')} (BPM: {metadata.get('bpm', 'N/A')})")
            return metadata
            
        except Exception as e:
            self.logger.error(f"❌ Enhanced metadata extraction failed: {e}")
            return self._empty_metadata(str(e))
    
    async def _pdf_to_images(self, pdf_path: Path, max_pages: int = 3) -> List[bytes]:
        """Convert PDF pages to images for Gemini analysis"""
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(pdf_path)
            images = []
            
            # Process first few pages (usually contain title, composer, etc.)
            pages_to_process = min(max_pages, len(doc))
            
            for page_num in range(pages_to_process):
                page = doc.load_page(page_num)
                
                # Convert to high-quality image
                mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.tobytes("png")
                images.append(img_data)
                
                self.logger.debug(f"Converted page {page_num + 1} to image ({len(img_data)} bytes)")
            
            doc.close()
            return images
            
        except ImportError:
            # Fallback: try with Pillow + pdf2image
            return await self._pdf_to_images_pillow(pdf_path, max_pages)
        except Exception as e:
            self.logger.error(f"PDF to image conversion failed: {e}")
            return []
    
    async def _pdf_to_images_pillow(self, pdf_path: Path, max_pages: int = 3) -> List[bytes]:
        """Fallback PDF to image conversion using pdf2image"""
        try:
            from pdf2image import convert_from_path
            from io import BytesIO
            
            # Convert PDF pages to PIL Images
            pages = convert_from_path(pdf_path, last_page=max_pages, dpi=200)
            images = []
            
            for i, page in enumerate(pages):
                # Convert PIL Image to bytes
                img_buffer = BytesIO()
                page.save(img_buffer, format='PNG')
                img_data = img_buffer.getvalue()
                images.append(img_data)
                
                self.logger.debug(f"Converted page {i + 1} to image ({len(img_data)} bytes)")
            
            return images
            
        except ImportError:
            self.logger.error("Neither PyMuPDF nor pdf2image available for PDF conversion")
            return []
        except Exception as e:
            self.logger.error(f"Pillow PDF conversion failed: {e}")
            return []
    
    async def _analyze_with_gemini(self, images: List[bytes], filename: str) -> Dict:
        """Analyze sheet music images with Gemini 1.5 Flash including BPM analysis"""
        try:
            # Prepare images for Gemini
            gemini_images = []
            for img_data in images:
                # Convert to base64 for Gemini
                img_b64 = base64.b64encode(img_data).decode()
                gemini_images.append({
                    'mime_type': 'image/png',
                    'data': img_b64
                })
            
            # Enhanced prompt with BPM inference
            prompt = self._build_enhanced_analysis_prompt(filename)
            
            # Prepare content for Gemini
            content = [prompt]
            content.extend(gemini_images)
            
            # Generate analysis
            response = await asyncio.to_thread(
                self.model.generate_content,
                content,
                generation_config={
                    'temperature': config.GEMINI_TEMPERATURE,
                    'max_output_tokens': config.GEMINI_MAX_TOKENS,
                }
            )
            
            # Parse response
            metadata = await self._parse_gemini_response(response.text, filename)
            return metadata
            
        except Exception as e:
            self.logger.error(f"Enhanced Gemini analysis failed: {e}")
            return self._empty_metadata(str(e))
    
    def _build_enhanced_analysis_prompt(self, filename: str) -> str:
        """Build enhanced analysis prompt with BPM inference instructions"""
        return f"""
Analyze this Brazilian sheet music PDF and extract comprehensive metadata with BPM inference.

CONTEXT: This is part of a Brazilian music digitization project. The filename is: {filename}

Please extract the following information and return it as a JSON object:

{{
    "title": "Complete title of the musical work",
    "composer": "Full composer name",
    "genre": "Musical genre (samba, choro, bossa nova, frevo, baião, forró, etc.)",
    "key": "Key signature (C major, A minor, F# major, etc.)",
    "dedication": "Dedication text if present",
    "bpm": "INFERRED BPM - see instructions below",
    "tempo_marking": "Exact tempo marking from score (Allegro, Andante, etc.)",
    "time_signature": "Time signature (4/4, 3/4, 2/4, etc.)",
    "instrumentation": "Instruments specified",
    "lyricist": "Lyricist name if different from composer",
    "publisher": "Publisher information",
    "year": "Publication or composition year if visible",
    "difficulty": "Estimated difficulty (beginner/intermediate/advanced)",
    "region": "Brazilian region if specified",
    "confidence": 0.85,
    "notes": "Any additional observations"
}}

BPM INFERENCE INSTRUCTIONS:
1. Look for explicit BPM markings (e.g., "♩ = 120", "120 BPM")
2. If no explicit BPM, infer from tempo markings:
   - Largo/Grave: 40-50 BPM
   - Adagio: 60-70 BPM  
   - Andante: 70-85 BPM
   - Moderato: 90-110 BPM
   - Allegro: 120-140 BPM
   - Presto: 160-180 BPM
3. For Brazilian genres, use typical BPM ranges:
   - Samba: 95-105 BPM
   - Bossa Nova: 110-130 BPM
   - Choro: 120-140 BPM
   - Frevo: 130-150 BPM
   - Baião/Forró: 100-120 BPM
   - Marchinha: 100-110 BPM
4. If no tempo indication, estimate from genre and musical style
5. Return numeric BPM value (e.g., 120) or "N/A" if impossible to determine

IMPORTANT:
- Focus on the 5 core fields: title, composer, genre, key, dedication, bpm
- Use empty string "" for missing information, not "Unknown" or "N/A"
- For BPM, use numeric value or "N/A"
- Brazilian music context is crucial for genre and BPM inference
- Pay attention to musical notation density and rhythmic patterns for BPM hints

Return ONLY the JSON object, no additional text.
"""
    
    async def _parse_gemini_response(self, response_text: str, filename: str) -> Dict:
        """Parse Gemini response into structured metadata"""
        try:
            # Clean response text
            response_text = response_text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.startswith('```'):
                response_text = response_text[3:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            # Parse JSON
            metadata = json.loads(response_text.strip())
            
            # Validate and clean metadata
            metadata = self._validate_metadata(metadata, filename)
            
            return metadata
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse Gemini JSON response: {e}")
            self.logger.debug(f"Raw response: {response_text[:500]}...")
            
            # Fallback: extract what we can from text
            return self._extract_fallback_metadata(response_text, filename)
        except Exception as e:
            self.logger.error(f"Metadata parsing error: {e}")
            return self._empty_metadata(str(e))
    
    def _validate_metadata(self, metadata: Dict, filename: str) -> Dict:
        """Validate and clean extracted metadata"""
        # Ensure core required fields exist
        core_fields = ['title', 'composer', 'genre', 'key', 'dedication', 'bpm']
        
        for field in core_fields:
            if field not in metadata:
                metadata[field] = ""
        
        # Clean up confidence
        if isinstance(metadata.get('confidence'), str):
            try:
                metadata['confidence'] = float(metadata['confidence'])
            except:
                metadata['confidence'] = 0.5
        
        # Ensure confidence is in valid range
        metadata['confidence'] = max(0.0, min(1.0, metadata.get('confidence', 0.5)))
        
        # Use filename as fallback for title if empty
        if not metadata.get('title'):
            title_fallback = filename.replace('_', ' ').replace('-', ' ').title()
            metadata['title'] = title_fallback
            metadata['confidence'] = max(0.1, metadata['confidence'] - 0.2)
        
        # Clean BPM field
        metadata['bpm'] = self._clean_bpm_value(metadata.get('bpm', ''))
        
        # Add processing metadata
        metadata['source_filename'] = filename
        metadata['extraction_method'] = 'gemini_enhanced_with_bpm'
        
        return metadata
    
    def _clean_bpm_value(self, bpm_value) -> str:
        """Clean and validate BPM value"""
        if not bpm_value or str(bpm_value).lower() in ['n/a', 'na', 'none', '']:
            return ""
        
        # Extract numeric value from string
        bpm_str = str(bpm_value).strip()
        numbers = re.findall(r'\d+', bpm_str)
        
        if numbers:
            bpm = int(numbers[0])
            # Validate reasonable BPM range
            if 30 <= bpm <= 220:
                return str(bpm)
        
        return ""
    
    def _infer_bpm(self, metadata: Dict) -> Dict:
        """Enhance metadata with BPM inference if not already present"""
        current_bpm = metadata.get('bpm', '')
        
        # If BPM already extracted and valid, keep it
        if current_bpm and current_bpm != "N/A":
            return metadata
        
        # Try to infer from tempo marking
        tempo_marking = metadata.get('tempo_marking', '').lower()
        if tempo_marking:
            for tempo, bpm in self.tempo_bpm_mapping.items():
                if tempo in tempo_marking:
                    metadata['bpm'] = str(bpm)
                    metadata['bpm_inference_method'] = f'tempo_marking_{tempo}'
                    self.logger.debug(f"Inferred BPM {bpm} from tempo marking: {tempo_marking}")
                    return metadata
        
        # Try to infer from genre
        genre = metadata.get('genre', '').lower()
        if genre:
            for genre_key, bpm in self.tempo_bpm_mapping.items():
                if genre_key in genre:
                    metadata['bpm'] = str(bpm)
                    metadata['bpm_inference_method'] = f'genre_{genre_key}'
                    self.logger.debug(f"Inferred BPM {bpm} from genre: {genre}")
                    return metadata
        
        # Default inference based on time signature and Brazilian music context
        time_sig = metadata.get('time_signature', '')
        if '2/4' in time_sig:
            metadata['bpm'] = '110'  # Common for Brazilian 2/4 pieces
            metadata['bmp_inference_method'] = 'time_signature_2_4'
        elif '3/4' in time_sig:
            metadata['bpm'] = '95'   # Common for Brazilian waltzes
            metadata['bpm_inference_method'] = 'time_signature_3_4'
        else:
            # Default for 4/4 or unknown
            metadata['bpm'] = '105'  # Conservative estimate for Brazilian music
            metadata['bpm_inference_method'] = 'default_brazilian'
        
        self.logger.debug(f"Used fallback BPM inference: {metadata['bpm']}")
        return metadata
    
    def _extract_fallback_metadata(self, response_text: str, filename: str) -> Dict:
        """Extract metadata from free-form text when JSON parsing fails"""
        metadata = self._empty_metadata("JSON parsing failed, using text analysis")
        
        # Try to find key information in text
        lines = response_text.lower().split('\n')
        
        for line in lines:
            if 'title' in line and ':' in line:
                metadata['title'] = line.split(':', 1)[1].strip().strip('"')
            elif 'composer' in line and ':' in line:
                metadata['composer'] = line.split(':', 1)[1].strip().strip('"')
            elif 'genre' in line and ':' in line:
                metadata['genre'] = line.split(':', 1)[1].strip().strip('"')
            elif 'key' in line and ':' in line:
                metadata['key'] = line.split(':', 1)[1].strip().strip('"')
            elif 'bpm' in line and ':' in line:
                bpm_text = line.split(':', 1)[1].strip().strip('"')
                metadata['bpm'] = self._clean_bpm_value(bpm_text)
        
        # Use filename as fallback title
        if not metadata['title']:
            metadata['title'] = filename.replace('_', ' ').replace('-', ' ').title()
        
        # Apply BPM inference
        metadata = self._infer_bpm(metadata)
        
        metadata['confidence'] = 0.3  # Lower confidence for fallback
        return metadata
    
    def _empty_metadata(self, error_message: str = "") -> Dict:
        """Return empty metadata structure with error information"""
        return {
            'title': "",
            'composer': "",
            'genre': "",
            'key': "",
            'dedication': "",
            'bpm': "",
            'tempo_marking': "",
            'time_signature': "",
            'instrumentation': "",
            'lyricist': "",
            'publisher': "",
            'year': "",
            'difficulty': "",
            'region': "",
            'confidence': 0.0,
            'extraction_method': "failed",
            'error': error_message,
            'notes': ""
        }