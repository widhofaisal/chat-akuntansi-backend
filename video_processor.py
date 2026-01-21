import logging
import os
import tempfile
from typing import List, Dict
import whisper
import ffmpeg
from pathlib import Path

logger = logging.getLogger(__name__)


class VideoProcessor:
    """Process video files and extract text through transcription."""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.whisper_model = None
        self._load_whisper_model()
    
    def _load_whisper_model(self):
        """Load Whisper model for transcription."""
        try:
            # Use 'base' model for balance between speed and accuracy on CPU
            logger.info("Loading Whisper model...")
            self.whisper_model = whisper.load_model("base")
            logger.info("Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise
    
    def extract_audio(self, video_path: str) -> str:
        """Extract audio from video file and save as temporary WAV file."""
        try:
            # Create temporary file for audio
            temp_audio = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_audio_path = temp_audio.name
            temp_audio.close()
            
            # Extract audio using ffmpeg
            logger.info(f"Extracting audio from {video_path}")
            (
                ffmpeg
                .input(video_path)
                .output(temp_audio_path, acodec='pcm_s16le', ac=1, ar='16k')
                .overwrite_output()
                .run(quiet=True)
            )
            
            logger.info(f"Audio extracted to {temp_audio_path}")
            return temp_audio_path
            
        except Exception as e:
            logger.error(f"Failed to extract audio from {video_path}: {e}")
            raise
    
    def transcribe_audio(self, audio_path: str) -> str:
        """Transcribe audio file to text using Whisper."""
        try:
            logger.info(f"Transcribing audio from {audio_path}")
            
            # Transcribe with Whisper
            result = self.whisper_model.transcribe(
                audio_path,
                language="id",  # Indonesian language
                fp16=False  # Use FP32 for CPU
            )
            
            text = result["text"]
            logger.info(f"Transcription completed: {len(text)} characters")
            return text
            
        except Exception as e:
            logger.error(f"Failed to transcribe audio: {e}")
            raise
    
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
    
    def process_video(self, file_path: str, filename: str) -> List[Dict]:
        """Process video file and return chunks with metadata."""
        audio_path = None
        try:
            # Extract audio from video
            audio_path = self.extract_audio(file_path)
            
            # Transcribe audio to text
            text = self.transcribe_audio(audio_path)
            
            if not text.strip():
                logger.warning(f"No text transcribed from {filename}")
                return []
            
            metadata = {
                "source": filename,
                "type": "video",
                "file_path": file_path
            }
            
            chunks = self.chunk_text(text, metadata)
            logger.info(f"Processed video {filename}: {len(chunks)} chunks created")
            return chunks
            
        except Exception as e:
            logger.error(f"Error processing video {filename}: {e}")
            raise
        finally:
            # Clean up temporary audio file
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                    logger.info(f"Cleaned up temporary audio file: {audio_path}")
                except Exception as e:
                    logger.warning(f"Failed to remove temporary audio file: {e}")
