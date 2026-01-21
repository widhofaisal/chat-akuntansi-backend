# Chat Akuntansi - Backend AI

Backend API untuk sistem chat AI berbasis materi akuntansi menggunakan RAG (Retrieval Augmented Generation).

##  Daftar Isi
- [Quick Start](#quick-start)
- [API Reference](#api-reference)
- [Performance](#performance)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)

##  Quick Start

### 1. Start Services
```powershell
docker compose up -d
docker compose ps
```

### 2. Upload Materi
```powershell
copy "materi.pdf" .\data\pdf\
copy "video.mp4" .\data\video\
```

### 3. Scan & Process
```powershell
curl -X POST "http://localhost:8000/scan" -H "X-API-Key: your-key"
```

### 4. Chat
```powershell
curl -X POST "http://localhost:8000/chat" -H "X-API-Key: your-key" -d "{\"query\":\"Apa itu neraca?\",\"top_k\":1}"
```

##  API Reference

### Health Check
**GET /health** (no auth required)
```powershell
curl http://localhost:8000/health
```

### Scan Files
**POST /scan** (requires X-API-Key header)

Process new/modified PDF and video files.

### Chat
**POST /chat** (requires X-API-Key header)

Request:
```json
{
  "query": "Apa itu neraca?",
  "top_k": 1
}
```

**top_k parameter:**
- `1`: Tercepat (recommended) 
- `2-3`: Balance
- `5+`: Lebih detail tapi lambat

Response:
```json
{
  "response": "Neraca adalah...",
  "sources": [{"source": "file.pdf", "score": 0.89}]
}
```

### Swagger UI
Interactive API documentation: http://localhost:8000/docs

##  Performance

### Current Setup (Optimized for CPU-only)

**Configuration:**
- Model: gemma:2b atau qwen2.5:1.5b
- Response time: 4-12 detik
- Akurasi: 7.5-8/10
- Default top_k: 1

**Expected Performance:**

| Model | Response Time | Akurasi | Use Case |
|-------|---------------|---------|----------|
| qwen2.5:1.5b | 4-8s | 7.5/10 |  Recommended |
| gemma:2b | 8-12s | 8/10 | Balance |
| llama3.2:3b | 15-25s | 9/10 | Accuracy |

### Ganti Model

```powershell
# Pull model baru
docker exec -it ollama ollama pull qwen2.5:1.5b

# Edit .env
notepad .env
# OLLAMA_MODEL=qwen2.5:1.5b

# Restart
docker compose restart
```

### Check Performance

```powershell
# Test API
.\test_performance.ps1

# Monitor resources
docker stats

# Check GPU capability
.\check_gpu_simple.ps1
```

##  Troubleshooting

### Services tidak start
```powershell
docker compose logs
docker compose down
docker compose up -d --build
```

### Model not found
```powershell
docker exec -it ollama ollama pull gemma:2b
docker exec -it ollama ollama list
```

### Response lambat (>20s)
**Solution:** Gunakan model lebih ringan
```powershell
docker exec -it ollama ollama pull qwen2.5:1.5b
# Edit .env: OLLAMA_MODEL=qwen2.5:1.5b
docker compose restart
```

### Response gagal/timeout
```powershell
docker restart ollama
docker compose ps
docker logs ollama -f
```

### Tidak ada jawaban relevan
**Cause:** Materi belum di-scan atau tidak relevan

**Solution:**
```powershell
curl -X POST "http://localhost:8000/scan" -H "X-API-Key: your-key"
curl http://localhost:8000/health  # Check vector count
```

##  FAQ

### 1. Apa itu top_k?
Jumlah dokumen relevan sebagai konteks:
- `top_k=1`: Tercepat
- `top_k=2-3`: Balance
- `top_k=5+`: Lengkap tapi lambat

### 2. Kenapa response time tidak konsisten?
- First request (cold start): 30-90s (load model)
- Subsequent requests: 4-25s (model sudah di-load)

### 3. Apakah Intel UHD Graphics bisa digunakan?
 TIDAK. Ollama hanya support NVIDIA GPU dan Apple Silicon.
Fokus pada optimasi CPU.

### 4. Perlu scan ulang saat ganti model?
 TIDAK. Cukup `docker compose restart`

### 5. Model mana yang paling cepat?
1. qwen2.5:1.5b - 4-8s  Recommended
2. gemma:2b - 8-12s
3. llama3.2:3b - 15-25s

### 6. Cara tambah materi baru?
```powershell
copy "new-file.pdf" .\data\pdf\
curl -X POST "http://localhost:8000/scan" -H "X-API-Key: your-key"
```

### 7. Kenapa CPU usage tidak 100%?
LLM inference bersifat sequential (token-by-token).
Expected: 30-70% CPU usage (normal)

##  Maintenance

### Backup
```powershell
copy -Recurse .\qdrant_storage\ .\backup\qdrant_backup\
copy .\data\processed_files.json .\backup\
```

### Clean Up
```powershell
docker exec ollama ollama rm unused-model
docker system prune -a
```

### Update Model
```powershell
docker exec -it ollama ollama pull gemma:2b
docker compose restart
```

##  Monitoring

```powershell
# Status
docker compose ps

# Resources
docker stats

# Models
docker exec ollama ollama list

# Health
curl http://localhost:8000/health
```

##  Configuration

Edit `.env`:
```env
API_KEY=your-secret-key
OLLAMA_MODEL=gemma:2b
CHUNK_SIZE=400
CHUNK_OVERLAP=50
```

##  Quick Commands Summary

```powershell
# Start
docker compose up -d

# Scan
curl -X POST "http://localhost:8000/scan" -H "X-API-Key: your-key"

# Chat
curl -X POST "http://localhost:8000/chat" -H "X-API-Key: your-key" -d "{\"query\":\"...\",\"top_k\":1}"

# Monitor
docker stats
.\test_performance.ps1

# Stop
docker compose down
```

**Current Setup:** Optimized untuk CPU-only, response time 4-12s 

---

**Last Updated:** January 2026
