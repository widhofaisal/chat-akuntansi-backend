import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Security
    api_key: str = "your-secret-api-key-here-change-this"
    
    # Qdrant Configuration
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333
    qdrant_collection_name: str = "akuntansi_docs"
    
    # Ollama Configuration
    ollama_host: str = "http://ollama:11434"
    ollama_model: str = "llama3.2:3b"  # Alternatif lebih cepat: "llama3.2:1b" atau "gemma:2b"
    
    # Embedding Model
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    
    # Application Configuration
    data_dir: str = "/app/data"
    pdf_dir: str = "/app/data/pdf"
    video_dir: str = "/app/data/video"
    chunk_size: int = 400  # Increase untuk lebih banyak konteks per chunk
    chunk_overlap: int = 50  # Increase untuk better context continuity
    
    # Logging
    log_level: str = "info"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
