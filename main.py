from fastapi import FastAPI, HTTPException, Security, Depends
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
import logging
import os
from pathlib import Path

from config import get_settings
from vector_store import VectorStore
from pdf_processor import PDFProcessor
from video_processor import VideoProcessor
from chat_service import ChatService
from file_scanner import FileScanner

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Chat Akuntansi API",
    description="Backend API untuk chat AI berbasis materi akuntansi",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get settings
settings = get_settings()

# API Key Security
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

def verify_api_key(api_key: str = Security(api_key_header)):
    """Verify API key from request header."""
    if api_key != settings.api_key:
        raise HTTPException(
            status_code=403,
            detail="Invalid API Key"
        )
    return api_key

# Initialize services (will be done on startup)
vector_store: Optional[VectorStore] = None
pdf_processor: Optional[PDFProcessor] = None
video_processor: Optional[VideoProcessor] = None
chat_service: Optional[ChatService] = None
file_scanner: Optional[FileScanner] = None


# Pydantic models
class ChatRequest(BaseModel):
    query: str
    top_k: int = 1  # ULTRA FAST: hanya ambil 1 dokumen paling relevan


class ChatResponse(BaseModel):
    response: str
    sources: List[dict]


class ScanResponse(BaseModel):
    status: str
    pdf_processed: int
    video_processed: int
    total_chunks_added: int
    message: str
    details: Dict


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    global vector_store, pdf_processor, video_processor, chat_service, file_scanner
    
    try:
        logger.info("Initializing services...")
        
        # Create data directories
        os.makedirs(settings.data_dir, exist_ok=True)
        os.makedirs(settings.pdf_dir, exist_ok=True)
        os.makedirs(settings.video_dir, exist_ok=True)
        
        # Initialize vector store
        vector_store = VectorStore(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            collection_name=settings.qdrant_collection_name,
            embedding_model=settings.embedding_model
        )
        
        # Initialize processors
        pdf_processor = PDFProcessor(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap
        )
        
        video_processor = VideoProcessor(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap
        )
        
        # Initialize file scanner
        file_scanner = FileScanner(
            pdf_dir=settings.pdf_dir,
            video_dir=settings.video_dir
        )
        
        # Initialize chat service
        chat_service = ChatService(
            vector_store=vector_store,
            ollama_host=settings.ollama_host,
            ollama_model=settings.ollama_model
        )
        
        logger.info("All services initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint (no API key required)."""
    try:
        collection_info = vector_store.get_collection_info()
        return {
            "status": "healthy",
            "services": {
                "api": "running",
                "vector_store": "connected",
                "collection_info": collection_info
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


# Scan and process files from directories
@app.post("/scan", response_model=ScanResponse, dependencies=[Depends(verify_api_key)])
async def scan_and_process_files():
    """Scan PDF and video directories and process new/modified files."""
    try:
        logger.info("Starting file scan...")
        
        # Scan for new files
        scanned_files = file_scanner.scan_all_files()
        pdf_files = scanned_files['pdf']
        video_files = scanned_files['video']
        
        total_chunks = 0
        pdf_processed = 0
        video_processed = 0
        errors = []
        
        # Process PDF files
        for file_path, filename in pdf_files:
            try:
                logger.info(f"Processing PDF: {filename}")
                chunks = pdf_processor.process_pdf(file_path, filename)
                
                if chunks:
                    chunks_added = vector_store.add_documents(chunks)
                    total_chunks += chunks_added
                    file_scanner.mark_processed(file_path)
                    pdf_processed += 1
                    logger.info(f"PDF processed successfully: {filename} ({chunks_added} chunks)")
                else:
                    errors.append(f"No text extracted from {filename}")
                    
            except Exception as e:
                error_msg = f"Error processing PDF {filename}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        # Process video files
        for file_path, filename in video_files:
            try:
                logger.info(f"Processing video: {filename}")
                chunks = video_processor.process_video(file_path, filename)
                
                if chunks:
                    chunks_added = vector_store.add_documents(chunks)
                    total_chunks += chunks_added
                    file_scanner.mark_processed(file_path)
                    video_processed += 1
                    logger.info(f"Video processed successfully: {filename} ({chunks_added} chunks)")
                else:
                    errors.append(f"No transcription from {filename}")
                    
            except Exception as e:
                error_msg = f"Error processing video {filename}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        # Build response
        details = {
            "pdf_files_found": len(pdf_files),
            "video_files_found": len(video_files),
            "pdf_processed": pdf_processed,
            "video_processed": video_processed,
            "total_chunks_added": total_chunks
        }
        
        if errors:
            details["errors"] = errors
        
        message = f"Scan selesai: {pdf_processed} PDF dan {video_processed} video diproses ({total_chunks} chunks ditambahkan)"
        
        return ScanResponse(
            status="success",
            pdf_processed=pdf_processed,
            video_processed=video_processed,
            total_chunks_added=total_chunks,
            message=message,
            details=details
        )
        
    except Exception as e:
        logger.error(f"Error in scan endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Chat endpoint
@app.post("/chat", response_model=ChatResponse, dependencies=[Depends(verify_api_key)])
async def chat(request: ChatRequest):
    """Process chat query and return response."""
    try:
        if not request.query or not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        result = chat_service.chat(request.query, top_k=request.top_k)
        
        if "error" in result and result["error"]:
            logger.warning(f"Chat error: {result['error']}")
        
        return ChatResponse(
            response=result["response"],
            sources=result["sources"]
        )
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Get collection info
@app.get("/collection/info", dependencies=[Depends(verify_api_key)])
async def get_collection_info():
    """Get information about the vector collection."""
    try:
        info = vector_store.get_collection_info()
        scanner_stats = file_scanner.get_stats()
        return {
            **info,
            "scanner": scanner_stats
        }
    except Exception as e:
        logger.error(f"Error getting collection info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Delete collection (use with caution)
@app.delete("/collection/delete", dependencies=[Depends(verify_api_key)])
async def delete_collection():
    """Delete the entire collection. USE WITH CAUTION!"""
    try:
        vector_store.delete_collection()
        # Recreate collection
        vector_store._ensure_collection()
        return {"message": "Collection deleted and recreated successfully"}
    except Exception as e:
        logger.error(f"Error deleting collection: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Reset scanner database
@app.delete("/scanner/reset", dependencies=[Depends(verify_api_key)])
async def reset_scanner_database():
    """Reset file scanner database to reprocess all files. USE WITH CAUTION!"""
    try:
        file_scanner.reset_database()
        return {"message": "File scanner database has been reset. Run /scan to reprocess all files."}
    except Exception as e:
        logger.error(f"Error resetting scanner: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
