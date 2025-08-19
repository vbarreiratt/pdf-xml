#!/usr/bin/env python3
"""
MusicXML Validator - Comprehensive Quality Assessment
MISSÃO 4: Validação automática de qualidade conforme Prompt V2
"""

import xml.etree.ElementTree as ET
from xml.etree.ElementTree import ParseError
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Union
import logging
import json
from dataclasses import dataclass

try:
    from . import config
    config_instance = config.config
except ImportError:
    import config
    config_instance = config.config

@dataclass
class ValidationRule:
    """Configuration for validation thresholds"""
    name: str
    min_threshold: float
    max_threshold: float
    weight: float
    description: str

class MusicXMLValidator:
    """
    Comprehensive MusicXML validator with quality assessment
    Includes all features required by Prompt V2 MISSÃO 4
    """
    
    def __init__(self, rules_file: Optional[Path] = None):
        self.logger = logging.getLogger(__name__)
        self.validation_rules = self._load_validation_rules(rules_file)
    
    def _load_validation_rules(self, rules_file: Optional[Path] = None) -> Dict[str, ValidationRule]:
        """Load validation rules from JSON file or use defaults"""
        
        # Default validation rules (can be overridden by validation_rules.json)
        default_rules = {
            'min_notes': ValidationRule(
                name='min_notes',
                min_threshold=10.0,
                max_threshold=float('inf'),
                weight=0.2,
                description='Minimum number of notes for valid score'
            ),
            'min_measures': ValidationRule(
                name='min_measures',
                min_threshold=4.0,
                max_threshold=float('inf'),
                weight=0.15,
                description='Minimum number of measures'
            ),
            'min_parts': ValidationRule(
                name='min_parts',
                min_threshold=1.0,
                max_threshold=float('inf'),
                weight=0.1,
                description='Minimum number of parts/voices'
            ),
            'rhythmic_balance': ValidationRule(
                name='rhythmic_balance',
                min_threshold=0.7,
                max_threshold=1.0,
                weight=0.25,
                description='Rhythmic balance per measure (beat completion)'
            ),
            'instrumental_range': ValidationRule(
                name='instrumental_range',
                min_threshold=0.8,
                max_threshold=1.0,
                weight=0.15,
                description='Notes within reasonable instrumental ranges'
            ),
            'structural_integrity': ValidationRule(
                name='structural_integrity',
                min_threshold=0.8,
                max_threshold=1.0,
                weight=0.15,
                description='Structural elements (key, time signatures, etc.)'
            )
        }
        
        # Try to load custom rules if file exists
        if rules_file and rules_file.exists():
            try:
                with open(rules_file, 'r', encoding='utf-8') as f:
                    custom_rules_data = json.load(f)
                
                # Convert to ValidationRule objects
                for rule_name, rule_data in custom_rules_data.items():
                    if rule_name in default_rules:
                        default_rules[rule_name] = ValidationRule(**rule_data)
                
                self.logger.info(f"✅ Loaded custom validation rules from {rules_file}")
                
            except Exception as e:
                self.logger.warning(f"Could not load custom rules: {e}, using defaults")
        
        return default_rules
    
    def validate_musicxml(self, musicxml_path: Union[str, Path]) -> Dict:
        """
        Comprehensive MusicXML validation with quality scoring
        Returns detailed metrics and quality assessment
        """
        file_path = Path(musicxml_path)
        
        if not file_path.exists():
            return {
                'success': False,
                'score': 0.0,
                'error': 'File not found',
                'metrics': {'xml_valid': False}
            }
        
        try:
            # Parse MusicXML (handle both .xml and .mxl formats)
            root = self._parse_musicxml_file(file_path)
            
            if root is None:
                return {
                    'success': False,
                    'score': 0.0,
                    'error': 'Could not parse MusicXML file',
                    'metrics': {'xml_valid': False}
                }
            
            # Extract comprehensive metrics
            metrics = self._extract_musicxml_metrics(root, file_path)
            
            # Perform detailed validations
            validation_results = self._perform_detailed_validations(root, metrics)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(metrics, validation_results)
            
            # Generate assessment
            assessment = self._generate_quality_assessment(quality_score, validation_results)
            
            return {
                'success': True,
                'score': quality_score,
                'assessment': assessment,
                'metrics': metrics,
                'validation_results': validation_results,
                'file_size': file_path.stat().st_size,
                'validation_time': None  # Can be added with timing
            }
            
        except Exception as e:
            self.logger.error(f"Validation error for {file_path}: {e}")
            return {
                'success': False,
                'score': 0.0,
                'error': str(e),
                'metrics': {'xml_valid': False}
            }
    
    def calculate_quality_score(self, metrics: Dict, validation_results: Dict) -> float:
        """
        Public method to calculate quality score
        Wrapper for _calculate_quality_score for external use
        """
        return self._calculate_quality_score(metrics, validation_results)
    
    def _parse_musicxml_file(self, file_path: Path) -> Optional[ET.Element]:
        """Parse MusicXML file (both .xml and .mxl formats)"""
        try:
            if file_path.suffix.lower() == '.mxl':
                # Compressed MusicXML
                with zipfile.ZipFile(file_path, 'r') as zip_file:
                    xml_files = [f for f in zip_file.namelist() if f.endswith('.xml')]
                    if not xml_files:
                        self.logger.error("No XML file found in MXL archive")
                        return None
                    
                    # Use the first XML file (main score)
                    main_xml = xml_files[0]
                    xml_content = zip_file.read(main_xml)
                    return ET.fromstring(xml_content)
            
            else:
                # Regular XML file
                tree = ET.parse(file_path)
                return tree.getroot()
                
        except (zipfile.BadZipFile, ParseError, ET.ParseError) as e:
            self.logger.error(f"Parse error: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected parse error: {e}")
            return None
    
    def _extract_musicxml_metrics(self, root: ET.Element, file_path: Path) -> Dict:
        """Extract comprehensive metrics from parsed MusicXML"""
        metrics = {
            # Basic file info
            'xml_valid': True,
            'file_size': file_path.stat().st_size,
            'musicxml_version': root.get('version'),
            
            # Structure metrics
            'parts_count': 0,
            'measures_count': 0,
            'notes_count': 0,
            'rests_count': 0,
            'chords_count': 0,
            
            # Musical content
            'time_signatures': [],
            'key_signatures': [],
            'tempo_markings': [],
            'dynamics': [],
            'clefs': [],
            
            # Advanced features
            'has_lyrics': False,
            'has_articulations': False,
            'has_ornaments': False,
            'has_slurs': False,
            'has_ties': False,
            
            # Range analysis
            'pitch_range': {'min': None, 'max': None},
            'octave_distribution': {},
            
            # Rhythmic analysis
            'note_durations': [],
            'time_signature_changes': 0,
            'measure_beat_totals': [],  # For rhythmic balance checking
            
            # Complexity indicators
            'voice_count': 0,
            'staff_count': 0,
            'instrument_count': 0,
            'complexity_score': 0.0
        }
        
        # Validate MusicXML structure
        if root.tag not in ['score-partwise', 'score-timewise']:
            metrics['xml_valid'] = False
            return metrics
        
        # Count parts
        parts_list = root.findall('.//part-list/score-part')
        metrics['parts_count'] = len(parts_list)
        metrics['instrument_count'] = len(parts_list)
        
        # Analyze each part
        part_elements = root.findall('.//part')
        
        for part in part_elements:
            measures = part.findall('.//measure')
            metrics['measures_count'] += len(measures)
            
            for measure in measures:
                measure_beats = 0
                current_time_sig = None
                
                # Analyze measure content
                for element in measure:
                    if element.tag == 'note':
                        self._analyze_note_element(element, metrics)
                        
                        # Calculate beat duration for rhythmic balance
                        duration_elem = element.find('duration')
                        if duration_elem is not None:
                            try:
                                duration = int(duration_elem.text)
                                measure_beats += duration
                            except (ValueError, TypeError):
                                pass
                    
                    elif element.tag == 'attributes':
                        # Time signatures, key signatures, clefs
                        self._analyze_attributes(element, metrics)
                        
                        # Get current time signature for beat calculation
                        time_elem = element.find('time')
                        if time_elem is not None:
                            beats_elem = time_elem.find('beats')
                            beat_type_elem = time_elem.find('beat-type')
                            if beats_elem is not None and beat_type_elem is not None:
                                try:
                                    beats = int(beats_elem.text)
                                    beat_type = int(beat_type_elem.text)
                                    current_time_sig = (beats, beat_type)
                                except (ValueError, TypeError):
                                    pass
                    
                    elif element.tag == 'direction':
                        self._analyze_direction_element(element, metrics)
                
                # Store measure beat total for rhythmic balance analysis
                metrics['measure_beat_totals'].append({
                    'beats': measure_beats,
                    'time_signature': current_time_sig
                })
        
        # Calculate derived metrics
        metrics['complexity_score'] = self._calculate_complexity_score(metrics)
        
        return metrics
    
    def _analyze_note_element(self, note: ET.Element, metrics: Dict):
        """Analyze individual note element"""
        # Check if it's a rest
        if note.find('rest') is not None:
            metrics['rests_count'] += 1
        else:
            metrics['notes_count'] += 1
            
            # Check for chord note
            if note.find('chord') is not None:
                metrics['chords_count'] += 1
            
            # Pitch analysis
            pitch_elem = note.find('pitch')
            if pitch_elem is not None:
                self._analyze_pitch(pitch_elem, metrics)
            
            # Check for lyrics
            if note.find('lyric') is not None:
                metrics['has_lyrics'] = True
            
            # Check for articulations
            if note.find('.//articulations') is not None:
                metrics['has_articulations'] = True
            
            # Check for ornaments
            if note.find('.//ornaments') is not None:
                metrics['has_ornaments'] = True
            
            # Check for ties
            if note.find('tie') is not None:
                metrics['has_ties'] = True
            
            # Duration analysis
            duration_elem = note.find('duration')
            if duration_elem is not None:
                try:
                    duration = int(duration_elem.text)
                    metrics['note_durations'].append(duration)
                except (ValueError, TypeError):
                    pass
    
    def _analyze_pitch(self, pitch_elem: ET.Element, metrics: Dict):
        """Analyze pitch information for range analysis"""
        try:
            step = pitch_elem.find('step').text
            octave = int(pitch_elem.find('octave').text)
            
            # Calculate MIDI note number for range analysis
            step_values = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
            midi_note = (octave + 1) * 12 + step_values.get(step, 0)
            
            # Update pitch range
            if metrics['pitch_range']['min'] is None or midi_note < metrics['pitch_range']['min']:
                metrics['pitch_range']['min'] = midi_note
            if metrics['pitch_range']['max'] is None or midi_note > metrics['pitch_range']['max']:
                metrics['pitch_range']['max'] = midi_note
            
            # Update octave distribution
            if octave not in metrics['octave_distribution']:
                metrics['octave_distribution'][octave] = 0
            metrics['octave_distribution'][octave] += 1
            
        except (AttributeError, ValueError, TypeError):
            pass
    
    def _analyze_attributes(self, attributes: ET.Element, metrics: Dict):
        """Analyze attributes element (time sigs, key sigs, clefs)"""
        # Time signatures
        time_elem = attributes.find('time')
        if time_elem is not None:
            beats = time_elem.find('beats')
            beat_type = time_elem.find('beat-type')
            if beats is not None and beat_type is not None:
                time_sig = f"{beats.text}/{beat_type.text}"
                if time_sig not in metrics['time_signatures']:
                    metrics['time_signatures'].append(time_sig)
                    metrics['time_signature_changes'] += 1
        
        # Key signatures
        key_elem = attributes.find('key')
        if key_elem is not None:
            fifths = key_elem.find('fifths')
            if fifths is not None:
                key_sig = fifths.text
                if key_sig not in metrics['key_signatures']:
                    metrics['key_signatures'].append(key_sig)
        
        # Clefs
        clef_elem = attributes.find('clef')
        if clef_elem is not None:
            sign = clef_elem.find('sign')
            if sign is not None:
                clef = sign.text
                if clef not in metrics['clefs']:
                    metrics['clefs'].append(clef)
    
    def _analyze_direction_element(self, direction: ET.Element, metrics: Dict):
        """Analyze direction elements (tempo, dynamics)"""
        # Tempo markings
        metronome = direction.find('.//metronome')
        if metronome is not None:
            beat_unit = metronome.find('beat-unit')
            per_minute = metronome.find('per-minute')
            if beat_unit is not None and per_minute is not None:
                tempo = f"{beat_unit.text}={per_minute.text}"
                if tempo not in metrics['tempo_markings']:
                    metrics['tempo_markings'].append(tempo)
        
        # Dynamic markings
        dynamics = direction.findall('.//dynamics/*')
        for dyn in dynamics:
            if dyn.tag not in metrics['dynamics']:
                metrics['dynamics'].append(dyn.tag)
    
    def _calculate_complexity_score(self, metrics: Dict) -> float:
        """Calculate musical complexity score"""
        factors = {
            'notes_density': min(1.0, metrics['notes_count'] / 100),
            'harmonic_complexity': min(1.0, metrics['chords_count'] / 50),
            'rhythmic_variety': min(1.0, len(set(metrics['note_durations'])) * 0.1),
            'tonal_complexity': min(1.0, len(metrics['key_signatures']) * 0.3),
            'expression_marks': min(1.0, (
                len(metrics['dynamics']) * 0.1 +
                (0.2 if metrics['has_lyrics'] else 0) +
                (0.3 if metrics['has_articulations'] else 0) +
                (0.3 if metrics['has_ornaments'] else 0)
            )),
            'structural_variety': min(1.0, len(metrics['time_signatures']) * 0.2)
        }
        
        return sum(factors.values()) / len(factors)
    
    def _perform_detailed_validations(self, root: ET.Element, metrics: Dict) -> Dict:
        """Perform detailed validations using configured rules"""
        validations = {}
        
        # Basic structure validation
        validations['min_notes'] = {
            'value': metrics['notes_count'],
            'threshold': self.validation_rules['min_notes'].min_threshold,
            'passed': metrics['notes_count'] >= self.validation_rules['min_notes'].min_threshold,
            'score': min(1.0, metrics['notes_count'] / max(1, self.validation_rules['min_notes'].min_threshold))
        }
        
        validations['min_measures'] = {
            'value': metrics['measures_count'],
            'threshold': self.validation_rules['min_measures'].min_threshold,
            'passed': metrics['measures_count'] >= self.validation_rules['min_measures'].min_threshold,
            'score': min(1.0, metrics['measures_count'] / max(1, self.validation_rules['min_measures'].min_threshold))
        }
        
        validations['min_parts'] = {
            'value': metrics['parts_count'],
            'threshold': self.validation_rules['min_parts'].min_threshold,
            'passed': metrics['parts_count'] >= self.validation_rules['min_parts'].min_threshold,
            'score': min(1.0, metrics['parts_count'] / max(1, self.validation_rules['min_parts'].min_threshold))
        }
        
        # Rhythmic balance validation
        rhythmic_balance = self._validate_rhythmic_balance(metrics)
        validations['rhythmic_balance'] = {
            'value': rhythmic_balance,
            'threshold': self.validation_rules['rhythmic_balance'].min_threshold,
            'passed': rhythmic_balance >= self.validation_rules['rhythmic_balance'].min_threshold,
            'score': rhythmic_balance
        }
        
        # Instrumental range validation
        range_score = self._validate_instrumental_range(metrics)
        validations['instrumental_range'] = {
            'value': range_score,
            'threshold': self.validation_rules['instrumental_range'].min_threshold,
            'passed': range_score >= self.validation_rules['instrumental_range'].min_threshold,
            'score': range_score
        }
        
        # Structural integrity validation
        structural_score = self._validate_structural_integrity(metrics)
        validations['structural_integrity'] = {
            'value': structural_score,
            'threshold': self.validation_rules['structural_integrity'].min_threshold,
            'passed': structural_score >= self.validation_rules['structural_integrity'].min_threshold,
            'score': structural_score
        }
        
        return validations
    
    def _validate_rhythmic_balance(self, metrics: Dict) -> float:
        """
        Validate rhythmic balance per measure
        Checks if beats add up correctly according to time signature
        """
        if not metrics['measure_beat_totals']:
            return 0.0
        
        balanced_measures = 0
        total_measures = len(metrics['measure_beat_totals'])
        
        for measure_info in metrics['measure_beat_totals']:
            beats = measure_info['beats']
            time_sig = measure_info['time_signature']
            
            if time_sig is None:
                # Skip measures without time signature info
                continue
            
            try:
                expected_beats = time_sig[0] * (192 // time_sig[1])  # Assuming 192 divisions per quarter
                
                # Allow some tolerance for incomplete measures (e.g., pickup measures)
                if beats == 0:  # Empty measure
                    continue
                elif abs(beats - expected_beats) <= expected_beats * 0.1:  # 10% tolerance
                    balanced_measures += 1
                    
            except (TypeError, ZeroDivisionError):
                continue
        
        if total_measures == 0:
            return 0.0
        
        return balanced_measures / total_measures
    
    def _validate_instrumental_range(self, metrics: Dict) -> float:
        """
        Validate instrumental range (notes within reasonable ranges)
        """
        if metrics['pitch_range']['min'] is None or metrics['pitch_range']['max'] is None:
            return 0.5  # No pitch info available
        
        min_pitch = metrics['pitch_range']['min']
        max_pitch = metrics['pitch_range']['max']
        
        # Reasonable ranges for common instruments (MIDI note numbers)
        reasonable_ranges = {
            'piano': (21, 108),     # A0 to C8
            'voice': (36, 84),      # C2 to C6  
            'violin': (55, 103),    # G3 to G7
            'general': (24, 96)     # C1 to C7 (very permissive)
        }
        
        # Check against general range (most permissive)
        general_min, general_max = reasonable_ranges['general']
        
        range_score = 1.0
        
        # Penalize notes outside reasonable range
        if min_pitch < general_min:
            range_score -= (general_min - min_pitch) * 0.01
        if max_pitch > general_max:
            range_score -= (max_pitch - general_max) * 0.01
        
        return max(0.0, min(1.0, range_score))
    
    def _validate_structural_integrity(self, metrics: Dict) -> float:
        """
        Validate structural integrity (presence of key musical elements)
        """
        score = 0.0
        
        # Basic structural elements
        if metrics['time_signatures']:
            score += 0.3
        if metrics['key_signatures']:
            score += 0.2
        if metrics['clefs']:
            score += 0.2
        
        # Musical content richness
        if metrics['notes_count'] > 0:
            score += 0.2
        if metrics['chords_count'] > 0:
            score += 0.1
        
        return min(1.0, score)
    
    def _calculate_quality_score(self, metrics: Dict, validations: Dict) -> float:
        """Calculate overall quality score using weighted validation results"""
        total_score = 0.0
        total_weight = 0.0
        
        for rule_name, rule in self.validation_rules.items():
            if rule_name in validations:
                validation_result = validations[rule_name]
                total_score += validation_result['score'] * rule.weight
                total_weight += rule.weight
        
        if total_weight == 0:
            return 0.0
        
        return total_score / total_weight
    
    def _generate_quality_assessment(self, score: float, validations: Dict) -> str:
        """Generate human-readable quality assessment"""
        if score >= 0.9:
            level = "Excellent"
            desc = "High quality MusicXML with comprehensive musical content and structure"
        elif score >= 0.7:
            level = "Good"
            desc = "Well-structured MusicXML with adequate musical information"
        elif score >= 0.5:
            level = "Fair"
            desc = "Basic MusicXML structure with some musical content"
        elif score >= 0.3:
            level = "Poor"
            desc = "Minimal musical content with potential structural issues"
        else:
            level = "Very Poor"
            desc = "Severely limited or corrupted musical data"
        
        # Add specific issues
        failed_validations = [name for name, result in validations.items() if not result['passed']]
        if failed_validations:
            desc += f". Issues: {', '.join(failed_validations)}"
        
        return f"{level} - {desc}"
    
    def validate_batch(self, musicxml_files: List[Path]) -> Dict:
        """Validate a batch of MusicXML files"""
        results = []
        
        for file_path in musicxml_files:
            result = self.validate_musicxml(file_path)
            result['file'] = str(file_path)
            results.append(result)
        
        # Calculate batch statistics
        successful = [r for r in results if r['success']]
        if successful:
            avg_score = sum(r['score'] for r in successful) / len(successful)
            min_score = min(r['score'] for r in successful)
            max_score = max(r['score'] for r in successful)
        else:
            avg_score = min_score = max_score = 0.0
        
        return {
            'total_files': len(musicxml_files),
            'successful_validations': len(successful),
            'failed_validations': len(results) - len(successful),
            'success_rate': len(successful) / len(musicxml_files) if musicxml_files else 0.0,
            'average_score': avg_score,
            'min_score': min_score,
            'max_score': max_score,
            'results': results
        }


# Convenience functions
def validate_musicxml_file(file_path: Union[str, Path], rules_file: Optional[Path] = None) -> Dict:
    """Convenience function for single file validation"""
    validator = MusicXMLValidator(rules_file)
    return validator.validate_musicxml(file_path)


def validate_musicxml_batch(file_paths: List[Path], rules_file: Optional[Path] = None) -> Dict:
    """Convenience function for batch validation"""
    validator = MusicXMLValidator(rules_file)
    return validator.validate_batch(file_paths)
