import logging
import os
from pathlib import Path
from typing import List, Dict, Tuple
import hashlib
import json

logger = logging.getLogger(__name__)


class FileScanner:
    """Scan and track files in PDF and video directories."""
    
    def __init__(self, pdf_dir: str, video_dir: str):
        self.pdf_dir = pdf_dir
        self.video_dir = video_dir
        self.processed_files_db = "/app/data/processed_files.json"
        self.processed_files = self._load_processed_files()
        
        # Ensure directories exist
        os.makedirs(self.pdf_dir, exist_ok=True)
        os.makedirs(self.video_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.processed_files_db), exist_ok=True)
    
    def _load_processed_files(self) -> Dict[str, str]:
        """Load processed files database."""
        if os.path.exists(self.processed_files_db):
            try:
                with open(self.processed_files_db, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load processed files DB: {e}")
                return {}
        return {}
    
    def _save_processed_files(self):
        """Save processed files database."""
        try:
            with open(self.processed_files_db, 'w') as f:
                json.dump(self.processed_files, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save processed files DB: {e}")
    
    def _get_file_hash(self, file_path: str) -> str:
        """Calculate file hash for change detection."""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.error(f"Failed to hash file {file_path}: {e}")
            return ""
    
    def _is_file_processed(self, file_path: str) -> bool:
        """Check if file has been processed and hasn't changed."""
        if file_path not in self.processed_files:
            return False
        
        current_hash = self._get_file_hash(file_path)
        return self.processed_files.get(file_path) == current_hash
    
    def _mark_file_processed(self, file_path: str):
        """Mark file as processed."""
        file_hash = self._get_file_hash(file_path)
        if file_hash:
            self.processed_files[file_path] = file_hash
            self._save_processed_files()
            logger.info(f"Marked file as processed: {file_path}")
    
    def scan_pdf_files(self) -> List[Tuple[str, str]]:
        """Scan PDF directory for new or modified PDF files.
        Returns: List of (file_path, filename) tuples
        """
        new_files = []
        pdf_extensions = ['.pdf']
        
        try:
            for root, _, files in os.walk(self.pdf_dir):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in pdf_extensions):
                        file_path = os.path.join(root, file)
                        
                        if not self._is_file_processed(file_path):
                            new_files.append((file_path, file))
                            logger.info(f"Found new/modified PDF: {file}")
            
            logger.info(f"Scan completed: {len(new_files)} new/modified PDF files found")
            return new_files
            
        except Exception as e:
            logger.error(f"Error scanning PDF directory: {e}")
            return []
    
    def scan_video_files(self) -> List[Tuple[str, str]]:
        """Scan video directory for new or modified video files.
        Returns: List of (file_path, filename) tuples
        """
        new_files = []
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
        
        try:
            for root, _, files in os.walk(self.video_dir):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in video_extensions):
                        file_path = os.path.join(root, file)
                        
                        if not self._is_file_processed(file_path):
                            new_files.append((file_path, file))
                            logger.info(f"Found new/modified video: {file}")
            
            logger.info(f"Scan completed: {len(new_files)} new/modified video files found")
            return new_files
            
        except Exception as e:
            logger.error(f"Error scanning video directory: {e}")
            return []
    
    def scan_all_files(self) -> Dict[str, List[Tuple[str, str]]]:
        """Scan both PDF and video directories.
        Returns: Dict with 'pdf' and 'video' keys containing file lists
        """
        return {
            'pdf': self.scan_pdf_files(),
            'video': self.scan_video_files()
        }
    
    def mark_processed(self, file_path: str):
        """Public method to mark file as processed."""
        self._mark_file_processed(file_path)
    
    def get_stats(self) -> Dict:
        """Get statistics about processed files."""
        return {
            "total_processed_files": len(self.processed_files),
            "pdf_directory": self.pdf_dir,
            "video_directory": self.video_dir
        }
    
    def reset_database(self):
        """Reset processed files database. USE WITH CAUTION!"""
        self.processed_files = {}
        self._save_processed_files()
        logger.warning("Processed files database has been reset")
