"""
Musical Feature Extractor for Maestro Pipeline
Comprehensive musical analysis and feature extraction from MusicXML files
"""

import os
import json
import hashlib
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from music21 import converter, analysis, stream, pitch, meter, key, interval, chord
from music21.analysis import discrete
import pickle
import time
import logging

# Import performance optimizer for caching
try:
    from .performance_optimizer import cached, get_performance_optimizer
except ImportError:
    # Fallback if performance optimizer not available
    def cached(timeout=None):
        def decorator(func):
            return func
        return decorator
    
    def get_performance_optimizer():
        return None

import config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MusicalFeatureExtractor:
    """Extract comprehensive musical features from MusicXML files"""
    
    def __init__(self, enable_caching: bool = True):
        """
        Initialize Musical Feature Extractor
        
        Args:
            enable_caching: Whether to enable result caching
        """
        self.enable_caching = enable_caching
        self.supported_formats = ['.xml', '.mxl', '.musicxml']
        
        # Feature extraction configuration
        self.config = {
            'max_chords_analyze': 100,        # Limit for chord progression analysis
            'interval_analysis_depth': 50,   # Max intervals to analyze
            'phrase_detection_threshold': 2.0, # Minimum phrase length in measures
            'harmony_window_size': 4,        # Chords to consider for progression analysis
            'rhythmic_complexity_bins': 16   # Resolution for rhythmic analysis
        }
        
        logger.info("MusicalFeatureExtractor initialized")
    
    @cached(timeout=3600)  # Cache for 1 hour
    def extract_all_features(self, musicxml_path: str) -> Dict[str, Any]:
        """
        Extract all musical features from MusicXML file
        
        Args:
            musicxml_path: Path to MusicXML file
            
        Returns:
            Dict containing all extracted features
        """
        try:
            if not os.path.exists(musicxml_path):
                raise FileNotFoundError(f"MusicXML file not found: {musicxml_path}")
            
            # Load the score
            score = converter.parse(musicxml_path)
            if score is None:
                raise ValueError(f"Failed to parse MusicXML file: {musicxml_path}")
            
            start_time = time.time()
            
            # Extract all feature categories
            features = {
                'metadata': self._extract_metadata(score, musicxml_path),
                'harmonic': self.extract_harmonic_features(score),
                'rhythmic': self.extract_rhythmic_features(score),
                'melodic': self.extract_melodic_features(score),
                'structural': self.extract_structural_features(score),
                'extraction_info': {
                    'extraction_time': 0.0,  # Will be updated below
                    'file_path': musicxml_path,
                    'extractor_version': '1.0.0'
                }
            }
            
            # Update extraction time
            extraction_time = time.time() - start_time
            features['extraction_info']['extraction_time'] = round(extraction_time, 3)
            
            logger.info(f"Feature extraction completed for {os.path.basename(musicxml_path)} "
                       f"in {extraction_time:.3f}s")
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting features from {musicxml_path}: {e}")
            return {
                'error': str(e),
                'file_path': musicxml_path,
                'extraction_failed': True
            }
    
    def _extract_metadata(self, score: stream.Score, file_path: str) -> Dict[str, Any]:
        """Extract basic metadata from score"""
        try:
            metadata = {
                'title': None,
                'composer': None,
                'key_signature': None,
                'time_signature': None,
                'tempo': None,
                'duration_seconds': None,
                'num_parts': 0,
                'num_measures': 0,
                'file_size_bytes': os.path.getsize(file_path) if os.path.exists(file_path) else 0
            }
            
            # Basic metadata
            if score.metadata:
                metadata['title'] = score.metadata.title
                metadata['composer'] = score.metadata.composer
            
            # Musical elements
            key_sig = score.analyze('key')
            if key_sig:
                metadata['key_signature'] = str(key_sig)
            
            time_sigs = score.flat.getElementsByClass(meter.TimeSignature)
            if time_sigs:
                metadata['time_signature'] = str(time_sigs[0])
            
            # Tempo
            tempos = score.flat.getElementsByClass('TempoIndication')
            if tempos:
                metadata['tempo'] = float(tempos[0].number) if hasattr(tempos[0], 'number') else None
            
            # Structure
            metadata['num_parts'] = len(score.parts)
            if score.parts:
                measures = score.parts[0].getElementsByClass('Measure')
                metadata['num_measures'] = len(measures)
            
            # Duration
            metadata['duration_seconds'] = float(score.duration.quarterLength) if score.duration else None
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
            return {'error': str(e)}
    
    def extract_harmonic_features(self, score: stream.Score) -> Dict[str, Any]:
        """
        Extract harmonic features including key, chords, progressions
        
        Args:
            score: music21 Score object
            
        Returns:
            Dict with harmonic analysis results
        """
        try:
            features = {
                'key_signature': None,
                'key_confidence': 0.0,
                'modulations': [],
                'chord_progressions': [],
                'harmonic_rhythm': 0.0,
                'cadence_points': [],
                'tonal_stability': 0.0,
                'chord_types': {},
                'harmonic_complexity': 0.0
            }
            
            # Key analysis
            try:
                key_analysis = score.analyze('key')
                if key_analysis:
                    features['key_signature'] = str(key_analysis)
                    features['key_confidence'] = float(key_analysis.correlationCoefficient)
                    
                    # Detect modulations by analyzing key in segments
                    modulations = []
                    if len(score.parts) > 0:
                        measures = score.parts[0].getElementsByClass('Measure')
                        if len(measures) > 8:  # Only analyze if enough measures
                            segment_size = max(4, len(measures) // 4)
                            for i in range(0, len(measures), segment_size):
                                segment = measures[i:i+segment_size]
                                segment_stream = stream.Stream()
                                for measure in segment:
                                    segment_stream.append(measure)
                                
                                segment_key = segment_stream.analyze('key')
                                if segment_key and str(segment_key) != features['key_signature']:
                                    modulations.append({
                                        'measure': i + 1,
                                        'key': str(segment_key),
                                        'confidence': float(segment_key.correlationCoefficient)
                                    })
                    
                    features['modulations'] = modulations
                    
            except Exception as e:
                logger.warning(f"Key analysis failed: {e}")
            
            # Chord analysis
            try:
                # Extract chords from the score
                chords_found = []
                chord_types = {}
                
                # Analyze harmonic content
                for part in score.parts:
                    for element in part.flat.notesAndRests:
                        if hasattr(element, 'isChord') and element.isChord:
                            try:
                                chord_symbol = chord.Chord(element.pitches)
                                chord_name = chord_symbol.commonName
                                
                                chords_found.append({
                                    'name': chord_name,
                                    'root': str(chord_symbol.root()),
                                    'bass': str(chord_symbol.bass()),
                                    'offset': float(element.offset)
                                })
                                
                                # Count chord types
                                chord_type = chord_symbol.chordKind
                                chord_types[chord_type] = chord_types.get(chord_type, 0) + 1
                                
                            except Exception:
                                continue  # Skip problematic chords
                
                features['chord_types'] = chord_types
                
                # Analyze chord progressions (limit to avoid performance issues)
                if len(chords_found) > 1:
                    progressions = []
                    window_size = min(self.config['harmony_window_size'], len(chords_found))
                    
                    for i in range(len(chords_found) - window_size + 1):
                        if i >= self.config['max_chords_analyze']:
                            break
                            
                        progression = [c['name'] for c in chords_found[i:i+window_size]]
                        progressions.append(' -> '.join(progression))
                    
                    features['chord_progressions'] = progressions[:20]  # Limit output
                
                # Calculate harmonic rhythm (average time between chord changes)
                if len(chords_found) > 1:
                    chord_durations = []
                    for i in range(len(chords_found) - 1):
                        duration = chords_found[i+1]['offset'] - chords_found[i]['offset']
                        if duration > 0:
                            chord_durations.append(duration)
                    
                    if chord_durations:
                        features['harmonic_rhythm'] = float(np.mean(chord_durations))
                
                # Harmonic complexity (based on chord diversity)
                if chord_types:
                    total_chords = sum(chord_types.values())
                    entropy = -sum((count/total_chords) * np.log2(count/total_chords) 
                                 for count in chord_types.values() if count > 0)
                    features['harmonic_complexity'] = float(entropy)
                
            except Exception as e:
                logger.warning(f"Chord analysis failed: {e}")
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting harmonic features: {e}")
            return {'error': str(e)}
    
    def extract_rhythmic_features(self, score: stream.Score) -> Dict[str, Any]:
        """
        Extract rhythmic features including patterns, complexity, syncopation
        
        Args:
            score: music21 Score object
            
        Returns:
            Dict with rhythmic analysis results
        """
        try:
            features = {
                'time_signature': None,
                'time_signature_changes': [],
                'note_duration_distribution': {},
                'syncopation_score': 0.0,
                'rhythmic_entropy': 0.0,
                'meter_strength': 0.0,
                'rhythmic_patterns': [],
                'beat_strength_profile': []
            }
            
            # Time signature analysis
            time_sigs = score.flat.getElementsByClass(meter.TimeSignature)
            if time_sigs:
                features['time_signature'] = str(time_sigs[0])
                
                # Detect time signature changes
                changes = []
                for ts in time_sigs:
                    changes.append({
                        'measure': ts.measureNumber if hasattr(ts, 'measureNumber') else 0,
                        'signature': str(ts),
                        'offset': float(ts.offset)
                    })
                features['time_signature_changes'] = changes
            
            # Note duration analysis
            durations = []
            duration_names = []
            
            for part in score.parts:
                for note in part.flat.notesAndRests:
                    if hasattr(note, 'duration') and note.duration.quarterLength > 0:
                        duration_ql = float(note.duration.quarterLength)
                        durations.append(duration_ql)
                        
                        # Classify duration types
                        if duration_ql >= 4.0:
                            duration_names.append('whole')
                        elif duration_ql >= 2.0:
                            duration_names.append('half')
                        elif duration_ql >= 1.0:
                            duration_names.append('quarter')
                        elif duration_ql >= 0.5:
                            duration_names.append('eighth')
                        elif duration_ql >= 0.25:
                            duration_names.append('sixteenth')
                        else:
                            duration_names.append('other')
            
            # Duration distribution
            if duration_names:
                total_notes = len(duration_names)
                duration_dist = {}
                for duration_type in ['whole', 'half', 'quarter', 'eighth', 'sixteenth', 'other']:
                    count = duration_names.count(duration_type)
                    duration_dist[duration_type] = round(count / total_notes, 3) if total_notes > 0 else 0
                features['note_duration_distribution'] = duration_dist
                
                # Calculate rhythmic entropy
                entropy = -sum(p * np.log2(p) for p in duration_dist.values() if p > 0)
                features['rhythmic_entropy'] = float(entropy)
            
            # Syncopation analysis (simplified)
            if durations and time_sigs:
                try:
                    # Look for off-beat emphasis patterns
                    syncopation_events = 0
                    total_events = 0
                    
                    for part in score.parts:
                        measures = part.getElementsByClass('Measure')
                        for measure in measures[:20]:  # Limit analysis to first 20 measures
                            try:
                                # Analyze beat positions
                                notes_in_measure = measure.notesAndRests
                                for note in notes_in_measure:
                                    total_events += 1
                                    # Simple syncopation detection: notes starting on weak beats
                                    beat_pos = note.beat if hasattr(note, 'beat') else 1
                                    if isinstance(beat_pos, (int, float)):
                                        # Simplified: consider beats 2.5, 3.5, 4.5 as syncopated in 4/4
                                        if abs(beat_pos % 1 - 0.5) < 0.1:  # Near half beats
                                            syncopation_events += 1
                            except Exception:
                                continue
                    
                    if total_events > 0:
                        features['syncopation_score'] = round(syncopation_events / total_events, 3)
                        
                except Exception as e:
                    logger.warning(f"Syncopation analysis failed: {e}")
            
            # Meter strength analysis
            try:
                if score.parts:
                    # Analyze beat strength patterns
                    beat_strengths = []
                    for part in score.parts[:1]:  # Analyze first part only
                        measures = part.getElementsByClass('Measure')
                        for measure in measures[:10]:  # Limit to first 10 measures
                            try:
                                beat_analysis = measure.beatStrength
                                if hasattr(beat_analysis, 'values'):
                                    beat_strengths.extend(beat_analysis.values())
                            except Exception:
                                continue
                    
                    if beat_strengths:
                        features['meter_strength'] = float(np.mean(beat_strengths))
                        features['beat_strength_profile'] = [float(x) for x in beat_strengths[:16]]
                        
            except Exception as e:
                logger.warning(f"Meter strength analysis failed: {e}")
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting rhythmic features: {e}")
            return {'error': str(e)}
    
    def extract_melodic_features(self, score: stream.Score) -> Dict[str, Any]:
        """
        Extract melodic features including range, intervals, contour
        
        Args:
            score: music21 Score object
            
        Returns:
            Dict with melodic analysis results
        """
        try:
            features = {
                'pitch_range': {},
                'interval_distribution': {},
                'contour_complexity': 0.0,
                'phrase_structure': [],
                'melodic_direction': {},
                'average_pitch': None,
                'pitch_class_distribution': {},
                'leap_analysis': {},
                'melodic_intervals': []
            }
            
            # Collect all pitches from melody lines
            pitches = []
            pitch_classes = []
            intervals_semitones = []
            
            # Focus on the top voice/melody line
            melody_part = None
            if score.parts:
                # Assume first part is melody, or find highest part
                melody_part = score.parts[0]
                
                # Try to find the part with the highest average pitch
                highest_avg = 0
                for part in score.parts:
                    part_pitches = [n.pitch.midi for n in part.flat.notes if hasattr(n.pitch, 'midi')]
                    if part_pitches:
                        avg_pitch = np.mean(part_pitches)
                        if avg_pitch > highest_avg:
                            highest_avg = avg_pitch
                            melody_part = part
            
            if melody_part:
                # Extract pitches and intervals
                prev_pitch = None
                for note in melody_part.flat.notes:
                    if hasattr(note, 'pitch') and hasattr(note.pitch, 'midi'):
                        current_pitch = note.pitch.midi
                        pitches.append(current_pitch)
                        pitch_classes.append(note.pitch.pitchClass)
                        
                        # Calculate intervals
                        if prev_pitch is not None:
                            interval_semitones = current_pitch - prev_pitch
                            intervals_semitones.append(interval_semitones)
                            
                            # Limit interval analysis
                            if len(intervals_semitones) >= self.config['interval_analysis_depth']:
                                break
                        
                        prev_pitch = current_pitch
            
            # Pitch range analysis
            if pitches:
                features['pitch_range'] = {
                    'lowest_midi': int(min(pitches)),
                    'highest_midi': int(max(pitches)),
                    'range_semitones': int(max(pitches) - min(pitches)),
                    'average_midi': round(float(np.mean(pitches)), 1)
                }
                features['average_pitch'] = pitch.Pitch(midi=int(np.mean(pitches))).nameWithOctave
            
            # Pitch class distribution
            if pitch_classes:
                total_notes = len(pitch_classes)
                pc_dist = {}
                for pc in range(12):
                    count = pitch_classes.count(pc)
                    pc_dist[str(pc)] = round(count / total_notes, 3) if total_notes > 0 else 0
                features['pitch_class_distribution'] = pc_dist
            
            # Interval analysis
            if intervals_semitones:
                # Classify intervals
                interval_types = {
                    'unison': 0,
                    'minor_second': 0,
                    'major_second': 0,
                    'minor_third': 0,
                    'major_third': 0,
                    'perfect_fourth': 0,
                    'tritone': 0,
                    'perfect_fifth': 0,
                    'minor_sixth': 0,
                    'major_sixth': 0,
                    'minor_seventh': 0,
                    'major_seventh': 0,
                    'octave': 0,
                    'larger': 0
                }
                
                direction_count = {'ascending': 0, 'descending': 0, 'unison': 0}
                leap_count = {'steps': 0, 'leaps': 0, 'large_leaps': 0}
                
                for interval_st in intervals_semitones:
                    abs_interval = abs(interval_st)
                    
                    # Direction
                    if interval_st > 0:
                        direction_count['ascending'] += 1
                    elif interval_st < 0:
                        direction_count['descending'] += 1
                    else:
                        direction_count['unison'] += 1
                    
                    # Leap analysis
                    if abs_interval <= 2:
                        leap_count['steps'] += 1
                    elif abs_interval <= 4:
                        leap_count['leaps'] += 1
                    else:
                        leap_count['large_leaps'] += 1
                    
                    # Interval classification
                    if abs_interval == 0:
                        interval_types['unison'] += 1
                    elif abs_interval == 1:
                        interval_types['minor_second'] += 1
                    elif abs_interval == 2:
                        interval_types['major_second'] += 1
                    elif abs_interval == 3:
                        interval_types['minor_third'] += 1
                    elif abs_interval == 4:
                        interval_types['major_third'] += 1
                    elif abs_interval == 5:
                        interval_types['perfect_fourth'] += 1
                    elif abs_interval == 6:
                        interval_types['tritone'] += 1
                    elif abs_interval == 7:
                        interval_types['perfect_fifth'] += 1
                    elif abs_interval == 8:
                        interval_types['minor_sixth'] += 1
                    elif abs_interval == 9:
                        interval_types['major_sixth'] += 1
                    elif abs_interval == 10:
                        interval_types['minor_seventh'] += 1
                    elif abs_interval == 11:
                        interval_types['major_seventh'] += 1
                    elif abs_interval == 12:
                        interval_types['octave'] += 1
                    else:
                        interval_types['larger'] += 1
                
                # Normalize to percentages
                total_intervals = len(intervals_semitones)
                for key in interval_types:
                    interval_types[key] = round(interval_types[key] / total_intervals, 3)
                
                for key in direction_count:
                    direction_count[key] = round(direction_count[key] / total_intervals, 3)
                
                for key in leap_count:
                    leap_count[key] = round(leap_count[key] / total_intervals, 3)
                
                features['interval_distribution'] = interval_types
                features['melodic_direction'] = direction_count
                features['leap_analysis'] = leap_count
                
                # Contour complexity (based on direction changes)
                direction_changes = 0
                prev_direction = None
                for interval_st in intervals_semitones:
                    current_direction = 'up' if interval_st > 0 else 'down' if interval_st < 0 else 'same'
                    if prev_direction and current_direction != prev_direction and current_direction != 'same':
                        direction_changes += 1
                    prev_direction = current_direction
                
                if total_intervals > 0:
                    features['contour_complexity'] = round(direction_changes / total_intervals, 3)
                
                # Store raw intervals (limited)
                features['melodic_intervals'] = intervals_semitones[:20]  # First 20 intervals
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting melodic features: {e}")
            return {'error': str(e)}
    
    def extract_structural_features(self, score: stream.Score) -> Dict[str, Any]:
        """
        Extract structural features including form, sections, dynamics
        
        Args:
            score: music21 Score object
            
        Returns:
            Dict with structural analysis results
        """
        try:
            features = {
                'form_analysis': None,
                'num_sections': 0,
                'section_lengths': [],
                'repetition_analysis': {},
                'dynamic_markings': [],
                'tempo_markings': [],
                'articulation_marks': [],
                'phrase_lengths': [],
                'structural_complexity': 0.0
            }
            
            # Analyze sections and repeats
            sections = []
            if score.parts:
                # Look for structural markers
                for part in score.parts:
                    # Find repeat signs, section markers, etc.
                    for element in part.flat:
                        if hasattr(element, 'classes') and any(cls in str(element.classes) for cls in ['Repeat', 'Section', 'Barline']):
                            sections.append({
                                'type': str(type(element).__name__),
                                'offset': float(element.offset),
                                'measure': getattr(element, 'measureNumber', 0)
                            })
            
            features['num_sections'] = len(sections)
            if sections:
                features['section_lengths'] = [s['offset'] for s in sections]
            
            # Dynamic analysis
            dynamics = []
            for part in score.parts:
                for element in part.flat:
                    if hasattr(element, 'classes') and 'Dynamic' in str(element.classes):
                        dynamics.append({
                            'marking': str(element),
                            'offset': float(element.offset),
                            'measure': getattr(element, 'measureNumber', 0)
                        })
            
            features['dynamic_markings'] = dynamics[:20]  # Limit output
            
            # Tempo analysis
            tempos = []
            for element in score.flat.getElementsByClass('TempoIndication'):
                tempos.append({
                    'marking': str(element),
                    'bpm': getattr(element, 'number', None),
                    'offset': float(element.offset)
                })
            
            features['tempo_markings'] = tempos
            
            # Phrase analysis (simplified)
            try:
                if score.parts:
                    measures = score.parts[0].getElementsByClass('Measure')
                    phrase_lengths = []
                    
                    # Simple phrase detection based on rests and measure groupings
                    current_phrase_length = 0
                    for measure in measures[:20]:  # Limit analysis
                        current_phrase_length += 1
                        
                        # Look for phrase boundaries (rests, breaths, etc.)
                        has_rest = any(element.isRest for element in measure.notesAndRests)
                        
                        # End phrase on rests or every 4-8 measures
                        if has_rest or current_phrase_length >= 8:
                            if current_phrase_length >= self.config['phrase_detection_threshold']:
                                phrase_lengths.append(current_phrase_length)
                            current_phrase_length = 0
                    
                    if current_phrase_length > 0:
                        phrase_lengths.append(current_phrase_length)
                    
                    features['phrase_lengths'] = phrase_lengths
                    
            except Exception as e:
                logger.warning(f"Phrase analysis failed: {e}")
            
            # Repetition analysis
            try:
                if score.parts and len(score.parts[0].getElementsByClass('Measure')) > 4:
                    measures = score.parts[0].getElementsByClass('Measure')
                    
                    # Simple repetition detection
                    measure_patterns = []
                    for measure in measures[:16]:  # Analyze first 16 measures
                        # Create a simple pattern based on note durations and pitches
                        pattern = []
                        for note in measure.notesAndRests:
                            if hasattr(note, 'pitch') and hasattr(note.pitch, 'midi'):
                                pattern.append(f"{note.pitch.midi}_{note.duration.quarterLength}")
                            elif note.isRest:
                                pattern.append(f"rest_{note.duration.quarterLength}")
                        measure_patterns.append('|'.join(pattern))
                    
                    # Count repeated patterns
                    pattern_counts = {}
                    for pattern in measure_patterns:
                        pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
                    
                    repeated_patterns = {k: v for k, v in pattern_counts.items() if v > 1}
                    total_measures = len(measure_patterns)
                    repeated_measures = sum(count for count in repeated_patterns.values())
                    
                    features['repetition_analysis'] = {
                        'total_patterns': len(pattern_counts),
                        'repeated_patterns': len(repeated_patterns),
                        'repetition_ratio': round(repeated_measures / total_measures, 3) if total_measures > 0 else 0
                    }
                    
            except Exception as e:
                logger.warning(f"Repetition analysis failed: {e}")
            
            # Structural complexity score
            complexity_factors = [
                len(dynamics) / 10,  # Dynamic variety
                len(tempos) / 5,     # Tempo changes
                len(sections) / 8,   # Sectional structure
                features['repetition_analysis'].get('repeated_patterns', 0) / 5  # Pattern complexity
            ]
            
            features['structural_complexity'] = round(sum(complexity_factors) / len(complexity_factors), 3)
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting structural features: {e}")
            return {'error': str(e)}
    
    def extract_features_batch(self, musicxml_paths: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Extract features from multiple MusicXML files
        
        Args:
            musicxml_paths: List of paths to MusicXML files
            
        Returns:
            Dict mapping file paths to extracted features
        """
        results = {}
        
        # Use performance optimizer for batch sizing
        optimizer = get_performance_optimizer()
        if optimizer:
            batch_size = optimizer.optimize_batch_size('feature_extraction')
        else:
            batch_size = 5
        
        logger.info(f"Processing {len(musicxml_paths)} files in batches of {batch_size}")
        
        for i in range(0, len(musicxml_paths), batch_size):
            batch = musicxml_paths[i:i+batch_size]
            
            for file_path in batch:
                try:
                    results[file_path] = self.extract_all_features(file_path)
                except Exception as e:
                    logger.error(f"Failed to process {file_path}: {e}")
                    results[file_path] = {'error': str(e), 'file_path': file_path}
            
            # Brief pause between batches to prevent system overload
            if i + batch_size < len(musicxml_paths):
                time.sleep(0.1)
        
        return results
    
    def save_features_to_file(self, features: Dict[str, Any], output_path: str):
        """Save extracted features to JSON file"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(features, f, indent=2, ensure_ascii=False)
            logger.info(f"Features saved to {output_path}")
        except Exception as e:
            logger.error(f"Error saving features to {output_path}: {e}")
    
    def load_features_from_file(self, input_path: str) -> Dict[str, Any]:
        """Load previously extracted features from JSON file"""
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                features = json.load(f)
            logger.info(f"Features loaded from {input_path}")
            return features
        except Exception as e:
            logger.error(f"Error loading features from {input_path}: {e}")
            return {}

# Convenience function for easy access
def extract_musical_features(musicxml_path: str, enable_caching: bool = True) -> Dict[str, Any]:
    """
    Convenience function to extract features from a single MusicXML file
    
    Args:
        musicxml_path: Path to MusicXML file
        enable_caching: Whether to enable result caching
        
    Returns:
        Dict containing extracted musical features
    """
    extractor = MusicalFeatureExtractor(enable_caching=enable_caching)
    return extractor.extract_all_features(musicxml_path)

if __name__ == "__main__":
    # Test the feature extractor
    import sys
    
    if len(sys.argv) > 1:
        test_file = sys.argv[1]
        if os.path.exists(test_file):
            print(f"Testing feature extraction on: {test_file}")
            
            extractor = MusicalFeatureExtractor()
            features = extractor.extract_all_features(test_file)
            
            print("\nExtracted Features:")
            for category, data in features.items():
                print(f"\n{category.upper()}:")
                if isinstance(data, dict):
                    for key, value in data.items():
                        print(f"  {key}: {value}")
                else:
                    print(f"  {data}")
        else:
            print(f"File not found: {test_file}")
    else:
        print("Usage: python feature_extractor.py <musicxml_file>")
        print("No test file provided - feature extractor ready for use")
