import logging
from typing import List, Dict
import PyPDF2
import pdfplumber
from pathlib import Path

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Process PDF files and extract text content."""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from PDF file using multiple methods."""
        text = ""
        
        try:
            # Try with pdfplumber first (better for complex PDFs)
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            if text.strip():
                logger.info(f"Successfully extracted text from {file_path} using pdfplumber")
                return text
        except Exception as e:
            logger.warning(f"pdfplumber failed for {file_path}: {e}, trying PyPDF2")
        
        try:
            # Fallback to PyPDF2
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            logger.info(f"Successfully extracted text from {file_path} using PyPDF2")
        except Exception as e:
            logger.error(f"Failed to extract text from {file_path}: {e}")
            raise
        
        return text
    
    def chunk_text(self, text: str, metadata: Dict = None) -> List[Dict]:
        """Split text into overlapping chunks."""
        if not text or not text.strip():
            return []
        
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = " ".join(chunk_words)
            
            chunk_data = {
                "text": chunk_text,
                "metadata": metadata or {},
                "chunk_index": len(chunks)
            }
            chunks.append(chunk_data)
        
        logger.info(f"Created {len(chunks)} chunks from text")
        return chunks
    
    def process_pdf(self, file_path: str, filename: str) -> List[Dict]:
        """Process PDF file and return chunks with metadata."""
        try:
            text = self.extract_text(file_path)
            
            if not text.strip():
                logger.warning(f"No text extracted from {filename}")
                return []
            
            metadata = {
                "source": filename,
                "type": "pdf",
                "file_path": file_path
            }
            
            chunks = self.chunk_text(text, metadata)
            logger.info(f"Processed PDF {filename}: {len(chunks)} chunks created")
            return chunks
            
        except Exception as e:
            logger.error(f"Error processing PDF {filename}: {e}")
            raise
