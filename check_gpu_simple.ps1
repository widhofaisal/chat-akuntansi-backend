# GPU Detection and Recommendation Script for Chat Akuntansi
# Simple version without emojis for better compatibility

Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "GPU Detection and Recommendation" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# Get GPU info
Write-Host "Detecting GPU..." -ForegroundColor Yellow
Write-Host ""

$gpuInfo = Get-WmiObject Win32_VideoController | Select-Object Name, AdapterRAM

$hasNvidia = $false
$hasIntelIntegrated = $false

foreach ($gpu in $gpuInfo) {
    $gpuName = $gpu.Name
    $vram = [math]::Round($gpu.AdapterRAM / 1GB, 2)
    
    Write-Host "GPU Found: $gpuName" -ForegroundColor Green
    Write-Host "  VRAM: $vram GB (approximate)" -ForegroundColor Gray
    Write-Host ""
    
    # Analyze GPU type
    if ($gpuName -match "NVIDIA") {
        if ($gpuName -match "RTX|GTX|Tesla|Quadro") {
            Write-Host "[OK] NVIDIA GPU DETECTED!" -ForegroundColor Green
            Write-Host "   Status: Supported by Ollama" -ForegroundColor Green
            Write-Host "   Recommendation: Enable GPU acceleration!" -ForegroundColor Green
            Write-Host ""
            Write-Host "Setup GPU Acceleration:" -ForegroundColor Yellow
            Write-Host "   1. Install NVIDIA Container Toolkit" -ForegroundColor White
            Write-Host "   2. Edit docker-compose.yml to enable GPU" -ForegroundColor White
            Write-Host "   3. See PERFORMANCE_GUIDE.md section D" -ForegroundColor White
            Write-Host ""
            Write-Host "   Expected improvement: 10-50x faster!" -ForegroundColor Green
            $hasNvidia = $true
        }
    }
    elseif ($gpuName -match "Intel.*UHD|Intel.*Iris|Intel.*HD") {
        Write-Host "[WARNING] INTEL INTEGRATED GPU DETECTED" -ForegroundColor Yellow
        Write-Host "   Status: NOT supported by Ollama" -ForegroundColor Red
        Write-Host "   Type: Integrated GPU (UHD/Iris)" -ForegroundColor Gray
        Write-Host ""
        Write-Host "Recommendation for Intel UHD/Iris:" -ForegroundColor Cyan
        Write-Host "   1. Use CPU optimization (already applied)" -ForegroundColor White
        Write-Host "   2. Switch to lighter model: llama3.2:1b" -ForegroundColor White
        Write-Host "   3. Set top_k: 2 for faster response" -ForegroundColor White
        Write-Host ""
        Write-Host "   Expected response time: 5-15s (acceptable)" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "   Read: INTEL_GPU_FAQ.md for details" -ForegroundColor Cyan
        $hasIntelIntegrated = $true
    }
    elseif ($gpuName -match "Intel.*Arc") {
        Write-Host "[WARNING] INTEL ARC GPU DETECTED" -ForegroundColor Yellow
        Write-Host "   Status: Experimental support (complex setup)" -ForegroundColor Yellow
        Write-Host "   Recommendation: Use CPU optimization for now" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "   Read: INTEL_GPU_FAQ.md for Arc setup" -ForegroundColor Cyan
    }
    elseif ($gpuName -match "AMD|Radeon") {
        Write-Host "[WARNING] AMD GPU DETECTED" -ForegroundColor Yellow
        Write-Host "   Status: Limited support (ROCm, Linux only)" -ForegroundColor Yellow
        Write-Host "   Recommendation: Use CPU optimization" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Current Configuration Analysis" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan

# Check current .env configuration
if (Test-Path ".env") {
    $envContent = Get-Content ".env" -Raw
    
    # Extract current model
    if ($envContent -match "OLLAMA_MODEL=(.+)") {
        $currentModel = $matches[1].Trim()
        Write-Host ""
        Write-Host "Current Model: $currentModel" -ForegroundColor Green
        
        # Recommendations based on GPU
        if ($hasIntelIntegrated) {
            if ($currentModel -match "3b|7b|13b") {
                Write-Host ""
                Write-Host "[WARNING] Model too heavy for CPU-only!" -ForegroundColor Yellow
                Write-Host ""
                Write-Host "RECOMMENDED ACTION:" -ForegroundColor Cyan
                Write-Host "   Change to lighter model for better performance" -ForegroundColor White
                Write-Host ""
                Write-Host "   Commands:" -ForegroundColor Yellow
                Write-Host "   docker exec -it ollama ollama pull llama3.2:1b" -ForegroundColor White
                Write-Host "   # Then edit .env: OLLAMA_MODEL=llama3.2:1b" -ForegroundColor Gray
                Write-Host "   docker-compose restart" -ForegroundColor White
                Write-Host ""
                Write-Host "   Expected improvement: ~50% faster (5-10s)" -ForegroundColor Green
            }
            else {
                Write-Host "   [OK] Good choice for CPU-only system" -ForegroundColor Green
            }
        }
    }
}

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Summary and Next Steps" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# Check CPU
$cpuCores = $env:NUMBER_OF_PROCESSORS
Write-Host "System Info:" -ForegroundColor Yellow
Write-Host "  CPU Cores: $cpuCores" -ForegroundColor Gray
if ($gpuInfo -and $gpuInfo.Count -gt 0) {
    Write-Host "  GPU: $($gpuInfo[0].Name)" -ForegroundColor Gray
}
Write-Host ""

if ($hasNvidia) {
    Write-Host "[OK] YOUR SYSTEM: GPU-capable" -ForegroundColor Green
    Write-Host "   Action: Enable GPU in docker-compose.yml" -ForegroundColor White
    Write-Host "   Expected: 1-5s response time" -ForegroundColor Green
}
elseif ($hasIntelIntegrated) {
    Write-Host "[INFO] YOUR SYSTEM: CPU-only (Intel UHD)" -ForegroundColor Yellow
    Write-Host "   Action: Optimize for CPU" -ForegroundColor White
    Write-Host "   Expected: 5-15s response time" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "   Quick Optimization Steps:" -ForegroundColor Cyan
    Write-Host "   1. docker exec -it ollama ollama pull llama3.2:1b" -ForegroundColor White
    Write-Host "   2. Edit .env: OLLAMA_MODEL=llama3.2:1b" -ForegroundColor White
    Write-Host "   3. docker-compose restart" -ForegroundColor White
    Write-Host "   4. python test_performance.py" -ForegroundColor White
}
else {
    Write-Host "[INFO] YOUR SYSTEM: CPU-only" -ForegroundColor Yellow
    Write-Host "   Action: Use CPU optimization" -ForegroundColor White
    Write-Host "   Expected: 10-20s response time" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Documentation:" -ForegroundColor Green
Write-Host "   - PERFORMANCE_GUIDE.md (optimization guide)" -ForegroundColor White
Write-Host "   - INTEL_GPU_FAQ.md (Intel GPU explanation)" -ForegroundColor White
Write-Host "   - README.md (full documentation)" -ForegroundColor White
Write-Host "=============================================" -ForegroundColor Cyan
