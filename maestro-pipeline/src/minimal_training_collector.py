#!/usr/bin/env python3
"""
Minimal ML Training Data Collector
Collects PDFs from local directory for training
"""

import os
import json
from pathlib import Path
from typing import List, Dict

class MinimalTrainingCollector:
    """Collect training data without S3 dependency"""
    
    def __init__(self, local_pdf_dir: str = None):
        self.local_pdf_dir = Path(local_pdf_dir) if local_pdf_dir else Path("./data/training_pdfs")
        self.output_dir = Path("./output/training_data")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def collect_local_pdfs(self, limit: int = 50) -> List[Dict]:
        """Collect PDFs from local directory"""
        pdf_files = []
        
        if self.local_pdf_dir.exists():
            for pdf_file in self.local_pdf_dir.glob("*.pdf"):
                if len(pdf_files) >= limit:
                    break
                
                pdf_info = {
                    'filename': pdf_file.name,
                    'path': str(pdf_file),
                    'size': pdf_file.stat().st_size,
                    'source': 'local'
                }
                pdf_files.append(pdf_info)
        
        print(f"Found {len(pdf_files)} local PDF files")
        return pdf_files
    
    def prepare_training_manifest(self, pdf_files: List[Dict]) -> str:
        """Create training manifest"""
        manifest = {
            'training_files': pdf_files,
            'total_count': len(pdf_files),
            'source': 'local_collection',
            'timestamp': str(datetime.now())
        }
        
        manifest_path = self.output_dir / "training_manifest.json"
        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"Training manifest saved: {manifest_path}")
        return str(manifest_path)

if __name__ == "__main__":
    # Example usage
    collector = MinimalTrainingCollector()
    pdfs = collector.collect_local_pdfs(limit=10)
    if pdfs:
        manifest = collector.prepare_training_manifest(pdfs)
        print(f"Ready for training with {len(pdfs)} files")
    else:
        print("No PDF files found. Add PDFs to ./data/training_pdfs/")
