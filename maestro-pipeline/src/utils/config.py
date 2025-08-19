import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(env_path)
except ImportError:
    print("Warning: python-dotenv not available. Please ensure environment variables are set.")

@dataclass
class Config:
    """Configuration settings for Maestro Pipeline"""
    
    # API Keys
    GEMINI_API_KEY: str = os.getenv('GEMINI_API_KEY', '')
    AWS_PROFILE: str = os.getenv('AWS_PROFILE', 'default')
    
    # Google Sheets Integration
    GOOGLE_SHEET_URL: str = os.getenv(
        'GOOGLE_SHEET_URL', 
        'https://docs.google.com/spreadsheets/d/17Vmd0s4jzLSTX8mn9d9DaPG1oZwGvES0xu_Bk8g75h4/edit'
    )
    GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv('GOOGLE_APPLICATION_CREDENTIALS', 'service_account.json')
    
    # Pipeline Settings
    BATCH_SIZE: int = int(os.getenv('BATCH_SIZE', '10'))
    MAX_RETRIES: int = int(os.getenv('MAX_RETRIES', '2'))
    PROCESSING_TIMEOUT: int = int(os.getenv('PROCESSING_TIMEOUT', '300'))  # 5 minutes
    
    # Quality Thresholds
    MIN_QUALITY_SCORE: float = float(os.getenv('MIN_QUALITY_SCORE', '0.6'))
    RETRY_QUALITY_THRESHOLD: float = float(os.getenv('RETRY_QUALITY_THRESHOLD', '0.4'))
    HUMAN_REVIEW_THRESHOLD: float = float(os.getenv('HUMAN_REVIEW_THRESHOLD', '0.7'))
    
    # AWS S3 Settings
    S3_BUCKET: str = os.getenv('S3_BUCKET', 'your-bucket-name')
    S3_PREFIX_PDFs: str = os.getenv('S3_PREFIX_PDFS', 'pdfs/')
    S3_PREFIX_MUSICXML: str = os.getenv('S3_PREFIX_MUSICXML', 'musicxml/')
    
    # Local Paths
    PROJECT_ROOT: Path = Path(__file__).parent
    DATA_DIR: Path = PROJECT_ROOT / 'data'
    LOGS_DIR: Path = PROJECT_ROOT / 'logs'
    TEMP_DIR: Path = PROJECT_ROOT / 'temp'
    OUTPUT_DIR: Path = PROJECT_ROOT / 'output'  # For local MusicXML files
    MODELS_DIR: Path = DATA_DIR / 'models'
    PROFILES_DIR: Path = DATA_DIR / 'profiles'
    
    # Audiveris Settings
    AUDIVERIS_EXECUTABLE: str = '/Applications/Audiveris.app/Contents/MacOS/Audiveris'
    AUDIVERIS_JAR: str = '/Applications/Audiveris.app/Contents/app/audiveris.jar'
    JAVA_PATH: str = '/opt/homebrew/opt/openjdk@21/bin/java'
    JAVA_HEAP_SIZE: str = os.getenv('JAVA_HEAP_SIZE', '-Xmx4g')
    
    # Gemini Settings
    GEMINI_MODEL: str = 'gemini-1.5-flash'
    GEMINI_MAX_TOKENS: int = 2048
    GEMINI_TEMPERATURE: float = 0.1
    
    # ML Settings
    FEATURE_CACHE_SIZE: int = 1000
    MODEL_RETRAIN_THRESHOLD: int = 100  # New samples needed for retrain
    ACTIVE_LEARNING_POOL_SIZE: int = 50
    
    def __post_init__(self):
        """Create necessary directories"""
        self.DATA_DIR.mkdir(exist_ok=True)
        self.LOGS_DIR.mkdir(exist_ok=True)
        self.TEMP_DIR.mkdir(exist_ok=True)
        self.OUTPUT_DIR.mkdir(exist_ok=True)
        self.MODELS_DIR.mkdir(exist_ok=True)
        self.PROFILES_DIR.mkdir(exist_ok=True)
    
    def validate(self) -> list[str]:
        """Validate configuration and return list of issues"""
        issues = []
        
        if not self.GEMINI_API_KEY:
            issues.append("GEMINI_API_KEY not set")
        
        if not Path(self.GOOGLE_APPLICATION_CREDENTIALS).exists():
            issues.append(f"Google credentials file not found: {self.GOOGLE_APPLICATION_CREDENTIALS}")
        
        if not self.S3_BUCKET or self.S3_BUCKET == 'your-bucket-name':
            issues.append("S3_BUCKET not properly configured")
            
        return issues

# Global config instance
config = Config()
