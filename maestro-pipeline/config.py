#!/usr/bin/env python3
"""
Configuration module for Maestro Pipeline
Loads settings from .env file and provides easy access to configuration values
"""

import os
from pathlib import Path
from typing import Optional
import logging

# Try to load dotenv if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not available, continue with os.environ
    pass

class Config:
    """Configuration class that loads settings from environment variables"""
    
    def __init__(self):
        """Initialize configuration from environment variables"""
        
        # Base paths
        self.BASE_DIR = Path(__file__).parent
        self.PROJECT_ROOT = self.BASE_DIR  # Alias for compatibility
        self.SRC_DIR = self.BASE_DIR / "src"
        self.DATA_DIR = self.BASE_DIR / "data"
        self.OUTPUT_DIR = self.BASE_DIR / "output"
        self.LOGS_DIR = self.BASE_DIR / "logs"
        self.TEMP_DIR = self.BASE_DIR / "temp"
        
        # Create directories if they don't exist
        for dir_path in [self.DATA_DIR, self.OUTPUT_DIR, self.LOGS_DIR, self.TEMP_DIR]:
            dir_path.mkdir(exist_ok=True)
        
        # API Keys - REQUIRED
        self.GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
        self.GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')
        self.GEMINI_TEMPERATURE = float(os.getenv('GEMINI_TEMPERATURE', '0.7'))
        self.GEMINI_MAX_TOKENS = int(os.getenv('GEMINI_MAX_TOKENS', '2048'))
        self.AWS_PROFILE = os.getenv('AWS_PROFILE', 'default')
        
        # Google Sheets - REQUIRED
        self.GOOGLE_SHEET_URL = os.getenv('GOOGLE_SHEET_URL')
        self.GOOGLE_APPLICATION_CREDENTIALS = os.getenv('GOOGLE_APPLICATION_CREDENTIALS', 'service_account.json')
        
        # AWS S3 - REQUIRED
        self.S3_BUCKET = os.getenv('S3_BUCKET', 'maestro-br-partituras')
        self.S3_PREFIX_PDFS = os.getenv('S3_PREFIX_PDFS', 'originais/')
        self.S3_PREFIX_PDFs = self.S3_PREFIX_PDFS  # Compatibility alias
        self.S3_PREFIX_MUSICXML = os.getenv('S3_PREFIX_MUSICXML', 'derivados/musicxml/')
        
        # Processing settings
        self.BATCH_SIZE = int(os.getenv('BATCH_SIZE', '10'))
        self.MAX_RETRIES = int(os.getenv('MAX_RETRIES', '2'))
        self.PROCESSING_TIMEOUT = int(os.getenv('PROCESSING_TIMEOUT', '300'))
        
        # Test Flight settings
        self.UPLOAD_TO_S3 = os.getenv('UPLOAD_TO_S3', 'false').lower() == 'true'
        self.LOCAL_OUTPUT_ONLY = os.getenv('LOCAL_OUTPUT_ONLY', 'true').lower() == 'true'
        
        # Quality thresholds
        self.MIN_QUALITY_SCORE = float(os.getenv('MIN_QUALITY_SCORE', '0.6'))
        self.RETRY_QUALITY_THRESHOLD = float(os.getenv('RETRY_QUALITY_THRESHOLD', '0.4'))
        self.HUMAN_REVIEW_THRESHOLD = float(os.getenv('HUMAN_REVIEW_THRESHOLD', '0.7'))
        
        # Audiveris configuration
        self.AUDIVERIS_EXECUTABLE = os.getenv('AUDIVERIS_EXECUTABLE', '/Applications/Audiveris.app/Contents/MacOS/Audiveris')
        self.JAVA_PATH = os.getenv('JAVA_PATH', '/opt/homebrew/opt/openjdk@21/bin/java')
        self.JAVA_HEAP_SIZE = os.getenv('JAVA_HEAP_SIZE', '-Xmx4g')
        
        # Audiveris JAR path (fallback to local jar)
        self.AUDIVERIS_JAR = self.BASE_DIR / "audiveris-latest.jar"
        
        # Logging configuration
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()
        
        # Validate required settings
        self._validate_config()
    
    def _validate_config(self):
        """Validate that required configuration is present"""
        required_settings = {
            'GEMINI_API_KEY': self.GEMINI_API_KEY,
            'GOOGLE_SHEET_URL': self.GOOGLE_SHEET_URL,
            'S3_BUCKET': self.S3_BUCKET
        }
        
        missing = []
        for name, value in required_settings.items():
            if not value:
                missing.append(name)
        
        if missing:
            logger = logging.getLogger('Config')
            logger.warning(f"⚠️ Missing required configuration: {', '.join(missing)}")
            logger.warning("   Some features may not work correctly")
    
    def get_aws_session_config(self) -> dict:
        """Get AWS session configuration"""
        return {
            'profile_name': self.AWS_PROFILE,
            'region_name': 'us-east-1'  # Default region
        }
    
    def get_google_credentials_path(self) -> Path:
        """Get path to Google service account credentials"""
        creds_path = Path(self.GOOGLE_APPLICATION_CREDENTIALS)
        if not creds_path.is_absolute():
            creds_path = self.BASE_DIR / creds_path
        return creds_path
    
    def is_test_mode(self) -> bool:
        """Check if running in test mode"""
        return self.LOCAL_OUTPUT_ONLY or not self.UPLOAD_TO_S3

# Create global config instance
config = Config()

# Legacy compatibility - expose config values at module level
GEMINI_API_KEY = config.GEMINI_API_KEY
GEMINI_MODEL = config.GEMINI_MODEL
GEMINI_TEMPERATURE = config.GEMINI_TEMPERATURE
AWS_PROFILE = config.AWS_PROFILE
GOOGLE_SHEET_URL = config.GOOGLE_SHEET_URL
GOOGLE_APPLICATION_CREDENTIALS = config.GOOGLE_APPLICATION_CREDENTIALS
S3_BUCKET = config.S3_BUCKET
S3_PREFIX_PDFS = config.S3_PREFIX_PDFS
S3_PREFIX_PDFs = config.S3_PREFIX_PDFs  # Compatibility alias
S3_PREFIX_MUSICXML = config.S3_PREFIX_MUSICXML
BATCH_SIZE = config.BATCH_SIZE
MAX_RETRIES = config.MAX_RETRIES
OUTPUT_DIR = config.OUTPUT_DIR
LOGS_DIR = config.LOGS_DIR
TEMP_DIR = config.TEMP_DIR
PROJECT_ROOT = config.PROJECT_ROOT
AUDIVERIS_EXECUTABLE = config.AUDIVERIS_EXECUTABLE
AUDIVERIS_JAR = config.AUDIVERIS_JAR
