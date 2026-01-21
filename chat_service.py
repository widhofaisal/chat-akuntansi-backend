import logging
from typing import List, Dict, Optional
import requests
import json

logger = logging.getLogger(__name__)


class ChatService:
    """Service for handling chat interactions with context-aware responses."""
    
    def __init__(self, vector_store, ollama_host: str, ollama_model: str):
        self.vector_store = vector_store
        self.ollama_host = ollama_host
        self.ollama_model = ollama_model
        self.system_prompt = """Asisten akuntansi. Jawab dari konteks. Singkat & jelas."""
    
    def _check_ollama_health(self) -> bool:
        """Check if Ollama service is available."""
        try:
            response = requests.get(f"{self.ollama_host}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False
    
    def _ensure_model_available(self) -> bool:
        """Ensure the model is downloaded and available."""
        try:
            # Check if model exists
            response = requests.get(f"{self.ollama_host}/api/tags")
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model["name"] for model in models]
                
                if self.ollama_model in model_names or f"{self.ollama_model}:latest" in model_names:
                    logger.info(f"Model {self.ollama_model} is available")
                    return True
                
                # Try to pull the model
                logger.info(f"Pulling model {self.ollama_model}...")
                pull_response = requests.post(
                    f"{self.ollama_host}/api/pull",
                    json={"name": self.ollama_model},
                    stream=True,
                    timeout=600
                )
                
                for line in pull_response.iter_lines():
                    if line:
                        data = json.loads(line)
                        if "status" in data:
                            logger.info(f"Pull status: {data['status']}")
                        if data.get("status") == "success":
                            logger.info(f"Model {self.ollama_model} pulled successfully")
                            return True
                
                return True
        except Exception as e:
            logger.error(f"Failed to ensure model availability: {e}")
            return False
    
    def _generate_response(self, prompt: str) -> str:
        """Generate response using Ollama with optimized settings."""
        try:
            response = requests.post(
                f"{self.ollama_host}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0,  # 0 = greedy = fastest (no sampling)
                        "top_k": 10,  # Drastis reduce sampling
                        "top_p": 0.7,  # Lower = faster
                        "num_predict": 75,  # ULTRA reduce untuk speed maksimal
                        "num_ctx": 1024,  # ULTRA reduce context
                        "num_thread": 16,  # Increase ke 16 untuk CPU 24-core
                        "num_gpu": 0,  # Set 0 for CPU
                        "repeat_penalty": 1.3,  # Higher = less repetition = faster
                        "stop": ["\n\n", "PERTANYAAN:", "KONTEKS:", "Pertanyaan:", "."],
                        "num_batch": 1024,  # Increase batch size
                        "use_mlock": True,  # Lock model in RAM
                        "use_mmap": True  # Memory-map model file
                    }
                },
                timeout=30  # ULTRA aggressive timeout 30 detik
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "").strip()
            else:
                error_detail = response.text[:200]  # Limit error text
                logger.error(f"Ollama API error: {response.status_code} - {error_detail}")
                return "Maaf, terjadi kesalahan dalam menghasilkan respons. Silakan coba lagi."
                
        except requests.exceptions.Timeout:
            logger.error("Ollama request timeout - model might be too slow")
            return "Maaf, permintaan timeout. Model sedang terlalu lambat. Coba kurangi top_k atau gunakan model lebih ringan."
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Failed to connect to Ollama: {e}")
            return "Maaf, tidak dapat terhubung ke service LLM. Pastikan Ollama berjalan."
        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            return f"Maaf, terjadi kesalahan: {str(e)[:100]}"
    
    def chat(self, query: str, top_k: int = 3) -> Dict:
        """Process chat query and return response with context."""
        try:
            # Check Ollama availability
            if not self._check_ollama_health():
                return {
                    "response": "Service LLM sedang tidak tersedia. Silakan coba lagi nanti.",
                    "sources": [],
                    "error": "Ollama service unavailable"
                }
            
            # Ensure model is available
            if not self._ensure_model_available():
                return {
                    "response": "Model AI sedang dalam proses inisialisasi. Silakan coba lagi dalam beberapa saat.",
                    "sources": [],
                    "error": "Model not available"
                }
            
            # Search for relevant context
            logger.info(f"Processing query: {query}")
            search_results = self.vector_store.search(query, limit=top_k)
            
            if not search_results:
                return {
                    "response": "Maaf, saya tidak menemukan informasi yang relevan dalam materi yang tersedia. Silakan ajukan pertanyaan lain yang berkaitan dengan materi akuntansi yang telah di-upload.",
                    "sources": []
                }
            
            # Build context from search results dengan batasan panjang sangat agresif
            context_parts = []
            sources = []
            max_context_length = 700  # ULTRA reduce untuk speed maksimal
            max_chunk_length = 350  # ULTRA reduce
            current_length = 0
            
            for i, result in enumerate(search_results):
                text = result['text'].strip()
                # Batasi panjang setiap chunk lebih agresif
                if len(text) > max_chunk_length:
                    text = text[:max_chunk_length] + "..."
                
                if current_length + len(text) < max_context_length:
                    context_parts.append(f"[Dok {i+1}] {text}")
                    current_length += len(text)
                    sources.append({
                        "source": result["metadata"].get("source", "Unknown"),
                        "type": result["metadata"].get("type", "Unknown"),
                        "score": round(result["score"], 3)
                    })
                else:
                    break  # Stop jika sudah mencapai limit
            
            context = "\n\n".join(context_parts)
            
            # Build final prompt - lebih ringkas
            prompt = f"""{self.system_prompt}

KONTEKS: {context}

PERTANYAAN: {query}

JAWABAN:"""
            
            # Generate response
            response = self._generate_response(prompt)
            
            # Check if response is refusing to answer
            refuse_indicators = [
                "tidak memiliki informasi",
                "tidak dapat menjawab",
                "tidak ada informasi",
                "maaf"
            ]
            
            if any(indicator in response.lower() for indicator in refuse_indicators):
                logger.info("Response indicates no relevant information found")
            
            return {
                "response": response,
                "sources": sources[:3]  # Return top 3 sources
            }
            
        except Exception as e:
            logger.error(f"Error in chat processing: {e}")
            return {
                "response": "Maaf, terjadi kesalahan dalam memproses pertanyaan Anda.",
                "sources": [],
                "error": str(e)
            }
