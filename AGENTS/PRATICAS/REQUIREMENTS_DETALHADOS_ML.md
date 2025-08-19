# ANALISADOR - REQUIREMENTS MISSÃO 6 ML FEATURES
**Data**: 19 de Agosto de 2025 | **Fase**: Análise Detalhada de Requirements

## 🔍 ANÁLISE TÉCNICA COMPLETA - 5 MÓDULOS ML

### **SUMMARY EXECUTIVO**
**CERTAINTY**: **87%** (high confidence nos requirements)  
**HUMAN_NEEDED**: **no** (specifications claras)  
**PRIORIZAÇÃO**: Feature Extractor → Performance Optimizer → Emotion Mapper → Style Learner → NL Interface

---

## 📊 ANÁLISE MÓDULO POR MÓDULO

### **MÓDULO 1: Feature Extractor** 🎵
**ARQUIVO**: `src/feature_extractor.py`
**PRIORIDADE**: **1 (CRÍTICA)** - Base para outros módulos

#### **Requirements Detalhados**:

##### **Functional Requirements**:
```python
class MusicalFeatureExtractor:
    """Extract comprehensive musical features from MusicXML files"""
    
    # CORE METHODS REQUIRED:
    def extract_harmonic_features(self, musicxml_path) -> Dict:
        """
        - Key signature detection and modulations
        - Chord progression analysis (Roman numeral analysis)
        - Harmonic rhythm patterns
        - Cadence point identification
        - Tonal center stability metrics
        """
    
    def extract_rhythmic_features(self, musicxml_path) -> Dict:
        """
        - Time signature analysis and changes
        - Note duration distribution (quarter, eighth, etc.)
        - Syncopation complexity score
        - Rhythmic pattern entropy
        - Meter strength analysis
        """
    
    def extract_melodic_features(self, musicxml_path) -> Dict:
        """
        - Pitch range analysis (highest, lowest, average)
        - Interval distribution (steps, leaps, direction)
        - Melodic contour patterns
        - Phrase structure detection
        - Melodic complexity metrics
        """
    
    def extract_structural_features(self, musicxml_path) -> Dict:
        """
        - Form analysis (ABBA, verse-chorus, etc.)
        - Section boundaries detection
        - Repetition analysis
        - Dynamic markings distribution
        - Tempo marking analysis
        """
```

##### **Technical Specifications**:
```python
# DEPENDENCIES
music21>=9.1.0           # Already installed - harmonic analysis
librosa>=0.10.0          # NEW - advanced feature extraction
numpy>=1.24.0            # Numerical computations
scipy>=1.11.0            # Signal processing

# INPUT/OUTPUT
INPUT: MusicXML file path (string)
OUTPUT: Dict with standardized feature schema
PERFORMANCE: <500ms per average song
MEMORY: <100MB per extraction

# FEATURE SCHEMA
{
    "harmonic": {
        "key_signature": "C major",
        "modulations": ["G major", "F major"],
        "chord_progressions": ["I-V-vi-IV"],
        "harmonic_rhythm": 2.3,  # beats per chord
        "cadence_strength": 0.85
    },
    "rhythmic": {
        "time_signature": "4/4",
        "note_duration_dist": {"quarter": 0.4, "eighth": 0.3},
        "syncopation_score": 0.6,
        "rhythmic_entropy": 2.1
    },
    "melodic": {
        "pitch_range": {"min": "C4", "max": "G6", "avg": "E5"},
        "interval_distribution": {"step": 0.6, "leap": 0.4},
        "contour_complexity": 0.7
    },
    "structural": {
        "form": "ABBA",
        "sections": 4,
        "repetition_ratio": 0.3,
        "dynamic_range": ["pp", "ff"]
    }
}
```

##### **Integration Requirements**:
- ✅ **Pipeline Integration**: Seamless with existing MusicXML validation
- ✅ **Caching**: Store extracted features to avoid recomputation
- ✅ **Error Handling**: Graceful degradation for malformed MusicXML
- ✅ **Configuration**: Configurable feature extraction parameters

**COMPLEXIDADE**: 7/10 | **RISK**: 5/10 | **VALUE**: 9/10

---

### **MÓDULO 2: Performance Optimizer** ⚡
**ARQUIVO**: `src/performance_optimizer.py`  
**PRIORIDADE**: **2 (ALTA)** - Low risk, high impact

#### **Requirements Detalhados**:

##### **Functional Requirements**:
```python
class PerformanceOptimizer:
    """Adaptive performance optimization for pipeline operations"""
    
    # CORE METHODS:
    def profile_system_resources(self) -> Dict:
        """
        - CPU core count and usage patterns
        - Available memory and usage trends
        - Disk I/O performance metrics
        - Network bandwidth (for cloud operations)
        """
    
    def optimize_batch_size(self, operation_type: str) -> int:
        """
        - Dynamic batch sizing based on resource availability
        - Historical performance analysis
        - Memory usage prediction
        - Optimal concurrency calculation
        """
    
    def enable_intelligent_caching(self) -> None:
        """
        - LRU cache for feature extraction results
        - Compressed storage of intermediate results
        - Cache invalidation strategies
        - Memory-disk cache balancing
        """
    
    def monitor_performance_metrics(self) -> Dict:
        """
        - Real-time performance tracking
        - Bottleneck identification
        - Resource utilization trends
        - Predictive scaling recommendations
        """
```

##### **Technical Specifications**:
```python
# DEPENDENCIES (MINIMAL)
psutil>=5.9.0            # System resource monitoring
cachetools>=5.3.0        # Intelligent caching
pickle>=protocol-5       # Fast serialization
threading                # Built-in concurrency

# PERFORMANCE TARGETS
MONITORING_OVERHEAD: <2% CPU usage
CACHE_HIT_RATIO: >80% for repeated operations
MEMORY_EFFICIENCY: 30% reduction in peak usage
BATCH_OPTIMIZATION: 40% throughput improvement

# CONFIGURATION
cache_size_mb: 500       # Maximum cache size
profiling_interval: 30   # Seconds between profiles
batch_size_limits: {"pdf_processing": 5, "feature_extraction": 10}
```

##### **Integration Requirements**:
- ✅ **Orthogonal Design**: No breaking changes to existing pipeline
- ✅ **Optional Enhancement**: Pipeline works with/without optimizer
- ✅ **Real-time Adaptation**: Dynamic parameter adjustment
- ✅ **Monitoring Dashboard**: Performance metrics visibility

**COMPLEXIDADE**: 5/10 | **RISK**: 3/10 | **VALUE**: 8/10

---

### **MÓDULO 3: Emotion Mapper** 💭
**ARQUIVO**: `src/emotion_mapper.py`
**PRIORIDADE**: **3 (MÉDIA)** - Depends on Feature Extractor

#### **Requirements Detalhados**:

##### **Functional Requirements**:
```python
class EmotionMapper:
    """Map musical features to emotional parameters"""
    
    # CORE METHODS:
    def map_bpm_to_energy(self, bpm: float) -> float:
        """
        - Tempo → arousal/energy mapping
        - Adaptive scaling for different genres
        - Cultural context consideration
        """
    
    def map_key_to_valence(self, key_signature: str) -> float:
        """
        - Major/minor → positive/negative valence
        - Circle of fifths emotional associations
        - Cultural and historical context
        """
    
    def map_dynamics_to_intensity(self, dynamic_range: List) -> float:
        """
        - Dynamic markings → emotional intensity
        - Crescendo/diminuendo patterns
        - Contrast and stability analysis
        """
    
    def calculate_emotional_profile(self, features: Dict) -> Dict:
        """
        - Comprehensive emotional fingerprint
        - Multi-dimensional emotion space
        - Confidence scoring for predictions
        """
```

##### **Technical Specifications**:
```python
# DEPENDENCIES
scipy>=1.11.0            # Statistical functions
scikit-learn>=1.3.0      # ML algorithms for mapping
pandas>=2.0.0            # Data manipulation

# EMOTION MODEL
DIMENSIONS: ["valence", "arousal", "dominance"]
SCALE: [-1.0, 1.0] for each dimension
CONFIDENCE: [0.0, 1.0] reliability score

# MAPPING ALGORITHMS
BPM_MAPPING: Sigmoid curve with genre adjustments
KEY_MAPPING: Circle of fifths + cultural data
DYNAMICS_MAPPING: Range and pattern analysis

# OUTPUT SCHEMA
{
    "emotional_profile": {
        "valence": 0.7,      # -1 (negative) to 1 (positive)
        "arousal": 0.4,      # -1 (calm) to 1 (exciting)
        "dominance": 0.2,    # -1 (submissive) to 1 (dominant)
        "confidence": 0.85   # How reliable is this mapping
    },
    "contributors": {
        "bpm_weight": 0.4,
        "key_weight": 0.3,
        "dynamics_weight": 0.3
    }
}
```

**COMPLEXIDADE**: 6/10 | **RISK**: 4/10 | **VALUE**: 8/10

---

### **MÓDULO 4: Style Learner** 📊
**ARQUIVO**: `src/style_learner.py`
**PRIORIDADE**: **4 (BAIXA)** - Advanced feature, needs training data

#### **Requirements Detalhados**:

##### **Functional Requirements**:
```python
class StyleLearner:
    """Learn and classify musical styles from feature patterns"""
    
    # CORE METHODS:
    def train_genre_classifier(self, training_data: List[Dict]) -> None:
        """
        - Supervised learning from labeled examples
        - Feature importance analysis
        - Cross-validation and hyperparameter tuning
        """
    
    def classify_style(self, features: Dict) -> Dict:
        """
        - Genre classification with confidence scores
        - Style similarity analysis
        - Subgenre detection
        """
    
    def analyze_similarity(self, features1: Dict, features2: Dict) -> float:
        """
        - Musical similarity scoring
        - Feature-weighted distance metrics
        - Cultural and temporal considerations
        """
    
    def learn_from_uploads(self, upload_patterns: List) -> None:
        """
        - Unsupervised pattern detection
        - User preference learning
        - Trend analysis
        """
```

##### **Technical Specifications**:
```python
# DEPENDENCIES
scikit-learn>=1.3.0      # Classification algorithms
pandas>=2.0.0            # Data handling
numpy>=1.24.0            # Numerical operations

# TRAINING DATA REQUIREMENTS
MIN_SAMPLES_PER_GENRE: 50 pieces
SUPPORTED_GENRES: ["classical", "jazz", "folk", "popular", "sacred"]
FEATURE_VECTOR_SIZE: 100+ features from FeatureExtractor

# ML ALGORITHMS
CLASSIFIER: RandomForestClassifier (interpretable + robust)
SIMILARITY_METRIC: Weighted Euclidean distance
CLUSTERING: K-means for style discovery

# PERFORMANCE TARGETS
CLASSIFICATION_ACCURACY: >85% on test set
TRAINING_TIME: <30 minutes on standard hardware
PREDICTION_TIME: <100ms per piece
```

**COMPLEXIDADE**: 8/10 | **RISK**: 7/10 | **VALUE**: 6/10

---

### **MÓDULO 5: Natural Language Interface** 🗣️
**ARQUIVO**: `src/natural_language_interface.py`
**PRIORIDADE**: **5 (MÍNIMA)** - Most complex, lowest immediate value

#### **Requirements Detalhados**:

##### **Functional Requirements**:
```python
class NaturalLanguageInterface:
    """Translate natural language descriptions to musical parameters"""
    
    # CORE METHODS:
    def parse_musical_description(self, text: str) -> Dict:
        """
        - Named entity recognition for musical terms
        - Sentiment analysis for emotional descriptors
        - Intent classification for user goals
        """
    
    def generate_search_filters(self, parsed_description: Dict) -> Dict:
        """
        - Natural language → parameter mapping
        - Fuzzy matching for approximate descriptions
        - Multi-criteria filter generation
        """
    
    def provide_conversational_feedback(self, query: str, results: List) -> str:
        """
        - Natural language result summaries
        - Clarifying questions for ambiguous queries
        - Educational explanations of musical concepts
        """
```

##### **Technical Specifications**:
```python
# DEPENDENCIES (HEAVY)
spacy>=3.6.0             # Advanced NLP
nltk>=3.8                # Text processing
transformers>=4.30.0     # Language models (optional)

# COMPLEXITY ASSESSMENT
NLP_ACCURACY: Highly variable and unpredictable
TRAINING_DATA: Requires large corpus of musical descriptions
MULTILINGUAL: Portuguese/English support needed
MODEL_SIZE: 100MB+ for decent performance

# RISK FACTORS
- NLP models are resource-intensive
- Accuracy is hard to predict
- Requires significant training data
- Complex to integrate and maintain
```

**COMPLEXIDADE**: 9/10 | **RISK**: 8/10 | **VALUE**: 7/10

---

## 🎯 FINAL SPECIFICATIONS & RECOMMENDATIONS

### **PRIORIZAÇÃO FINAL**:
1. **Feature Extractor** - Base essencial, moderate complexity
2. **Performance Optimizer** - High value, low risk
3. **Emotion Mapper** - Good user value, builds on extractor  
4. **Style Learner** - Advanced feature, needs careful planning
5. **Natural Language Interface** - Complex, defer to later phase

### **DEVELOPMENT SEQUENCE**:
```sequence
PHASE 1 (PARALLEL):
├── Feature Extractor implementation 
└── Performance Optimizer implementation

PHASE 2 (SEQUENTIAL):
├── Emotion Mapper (uses Feature Extractor)
└── Integration testing

PHASE 3 (ADVANCED):
├── Style Learner (needs training data)
└── Comprehensive validation

PHASE 4 (OPTIONAL):
└── Natural Language Interface (if resources permit)
```

### **DEPENDENCY INSTALLATION PLAN**:
```bash
# Phase 1 Dependencies
pip install librosa>=0.10.0 psutil>=5.9.0 cachetools>=5.3.0 scipy>=1.11.0

# Phase 2 Dependencies  
pip install scikit-learn>=1.3.0 pandas>=2.0.0

# Phase 3 Dependencies
# (same as Phase 2, focus on training data collection)

# Phase 4 Dependencies (optional)
pip install spacy>=3.6.0 nltk>=3.8
```

### **INTEGRATION ARCHITECTURE**:
```python
# ML Manager Coordination Class
class MLManager:
    def __init__(self):
        self.feature_extractor = MusicalFeatureExtractor()
        self.performance_optimizer = PerformanceOptimizer()
        self.emotion_mapper = EmotionMapper()
        # style_learner and nl_interface added later
    
    def analyze_musicxml(self, musicxml_path: str) -> Dict:
        """Complete ML analysis pipeline"""
        features = self.feature_extractor.extract_all_features(musicxml_path)
        emotions = self.emotion_mapper.calculate_emotional_profile(features)
        return {"features": features, "emotions": emotions}
```

---

**ANALISADOR CONCLUSION**: **SPECS APPROVED** - Ready for DECISOR scoring  
**CERTAINTY**: **87%** (high confidence)  
**HUMAN_NEEDED**: **no** (clear technical path)  
**RISK MITIGATION**: Phased approach with early wins
