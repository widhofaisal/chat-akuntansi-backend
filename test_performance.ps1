# Performance Test Script for Chat Akuntansi API (PowerShell version)
# No additional dependencies required

# Configuration
$API_BASE_URL = "http://localhost:8000"
$API_KEY = "wP3FutUAaRXfHzDsqNkb67mGET3BHIfiy2y6XyIU0PbITVvKce"

# Test queries
$TEST_QUERIES = @(
    @{ query = "Apa itu neraca?"; top_k = 2 },
    @{ query = "Jelaskan tentang jurnal penyesuaian"; top_k = 2 },
    @{ query = "Apa perbedaan debit dan kredit?"; top_k = 2 },
    @{ query = "Bagaimana cara membuat laporan keuangan?"; top_k = 3 },
    @{ query = "Apa itu aset lancar?"; top_k = 2 }
)

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Chat Akuntansi API - Performance Test" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Health check first
Write-Host "`nTesting health endpoint..." -ForegroundColor Yellow
try {
    $healthResponse = Invoke-RestMethod -Uri "$API_BASE_URL/health" -Method Get -TimeoutSec 10 -ErrorAction Stop
    Write-Host "[OK] Health check passed" -ForegroundColor Green
    Write-Host "   Status: $($healthResponse.status)" -ForegroundColor Gray
    if ($healthResponse.services.collection_info.vectors_count) {
        Write-Host "   Vectors in DB: $($healthResponse.services.collection_info.vectors_count)" -ForegroundColor Gray
    }
}
catch {
    Write-Host "[ERROR] Health check failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "`nPlease ensure services are running:" -ForegroundColor Yellow
    Write-Host "   docker compose ps" -ForegroundColor White
    exit 1
}

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "Running Query Tests..." -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$results = @()
$successCount = 0
$failCount = 0

# Warm-up request
Write-Host "`nWarming up (first request may be slower)..." -ForegroundColor Yellow
try {
    $warmupBody = @{ query = "test"; top_k = 1 } | ConvertTo-Json
    $warmupStart = Get-Date
    $warmupResponse = Invoke-RestMethod -Uri "$API_BASE_URL/chat" `
        -Method Post `
        -Headers @{ "X-API-Key" = $API_KEY; "Content-Type" = "application/json" } `
        -Body $warmupBody `
        -TimeoutSec 120 `
        -ErrorAction Stop
    $warmupTime = ((Get-Date) - $warmupStart).TotalSeconds
    Write-Host "[OK] Warmup completed in $([math]::Round($warmupTime, 2))s" -ForegroundColor Green
}
catch {
    Write-Host "[WARNING] Warmup failed: $($_.Exception.Message)" -ForegroundColor Yellow
}

Start-Sleep -Seconds 2

# Run actual tests
$testNum = 1
foreach ($testCase in $TEST_QUERIES) {
    Write-Host "`n[$testNum/$($TEST_QUERIES.Count)] Testing: `"$($testCase.query)`" (top_k=$($testCase.top_k))" -ForegroundColor Cyan
    
    $body = @{
        query = $testCase.query
        top_k = $testCase.top_k
    } | ConvertTo-Json
    
    $startTime = Get-Date
    try {
        $response = Invoke-RestMethod -Uri "$API_BASE_URL/chat" `
            -Method Post `
            -Headers @{ "X-API-Key" = $API_KEY; "Content-Type" = "application/json" } `
            -Body $body `
            -TimeoutSec 120 `
            -ErrorAction Stop
        
        $elapsedTime = ((Get-Date) - $startTime).TotalSeconds
        $responseLength = $response.response.Length
        $sourcesCount = $response.sources.Count
        
        Write-Host "   [OK] Success in $([math]::Round($elapsedTime, 2))s" -ForegroundColor Green
        Write-Host "   Response length: $responseLength chars" -ForegroundColor Gray
        Write-Host "   Sources used: $sourcesCount" -ForegroundColor Gray
        Write-Host "   Preview: $($response.response.Substring(0, [Math]::Min(100, $responseLength)))..." -ForegroundColor Gray
        
        $results += @{
            success         = $true
            time            = $elapsedTime
            response_length = $responseLength
            sources_count   = $sourcesCount
        }
        $successCount++
        
    }
    catch {
        $elapsedTime = ((Get-Date) - $startTime).TotalSeconds
        $errorMsg = $_.Exception.Message
        
        if ($errorMsg -match "timeout|timed out") {
            Write-Host "   [ERROR] Timeout after $([math]::Round($elapsedTime, 2))s" -ForegroundColor Red
            $results += @{ success = $false; time = $elapsedTime; error = "Timeout" }
        }
        else {
            Write-Host "   [ERROR] Failed: $errorMsg" -ForegroundColor Red
            $results += @{ success = $false; time = $elapsedTime; error = $errorMsg }
        }
        $failCount++
    }
    
    $testNum++
    Start-Sleep -Seconds 1
}

# Calculate statistics
Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "Performance Summary" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

Write-Host "`n[OK] Successful: $successCount/$($TEST_QUERIES.Count)" -ForegroundColor Green
Write-Host "[ERROR] Failed: $failCount/$($TEST_QUERIES.Count)" -ForegroundColor $(if ($failCount -gt 0) { "Red" } else { "Gray" })

$successfulResults = $results | Where-Object { $_.success -eq $true }

if ($successfulResults.Count -gt 0) {
    $times = $successfulResults | ForEach-Object { $_.time }
    $minTime = ($times | Measure-Object -Minimum).Minimum
    $maxTime = ($times | Measure-Object -Maximum).Maximum
    $avgTime = ($times | Measure-Object -Average).Average
    $medianTime = ($times | Sort-Object)[[Math]::Floor($times.Count / 2)]
    
    Write-Host "`nResponse Times:" -ForegroundColor Yellow
    Write-Host "   Min: $([math]::Round($minTime, 2))s" -ForegroundColor Gray
    Write-Host "   Max: $([math]::Round($maxTime, 2))s" -ForegroundColor Gray
    Write-Host "   Avg: $([math]::Round($avgTime, 2))s" -ForegroundColor Gray
    Write-Host "   Median: $([math]::Round($medianTime, 2))s" -ForegroundColor Gray
    
    if ($times.Count -gt 1) {
        $variance = ($times | ForEach-Object { [Math]::Pow($_ - $avgTime, 2) } | Measure-Object -Average).Average
        $stdDev = [Math]::Sqrt($variance)
        Write-Host "   Std Dev: $([math]::Round($stdDev, 2))s" -ForegroundColor Gray
    }
    
    $avgLength = ($successfulResults | ForEach-Object { $_.response_length } | Measure-Object -Average).Average
    $avgSources = ($successfulResults | ForEach-Object { $_.sources_count } | Measure-Object -Average).Average
    
    Write-Host "`nResponse Quality:" -ForegroundColor Yellow
    Write-Host "   Avg length: $([math]::Round($avgLength, 0)) chars" -ForegroundColor Gray
    Write-Host "   Avg sources: $([math]::Round($avgSources, 1))" -ForegroundColor Gray
}

if ($failCount -gt 0) {
    Write-Host "`nFailures:" -ForegroundColor Red
    $failedResults = $results | Where-Object { $_.success -eq $false }
    $i = 1
    foreach ($result in $failedResults) {
        Write-Host "   $i. $($result.error)" -ForegroundColor Gray
        $i++
    }
}

# Recommendations
Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "Recommendations" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

if ($successfulResults.Count -gt 0) {
    $avgTime = ($successfulResults | ForEach-Object { $_.time } | Measure-Object -Average).Average
    
    if ($avgTime -gt 30) {
        Write-Host "`n[WARNING] Response time > 30s - Consider:" -ForegroundColor Yellow
        Write-Host "   - Switch to lighter model (llama3.2:1b or gemma:2b)" -ForegroundColor White
        Write-Host "   - Reduce top_k to 2" -ForegroundColor White
        Write-Host "   - Check CPU usage with 'docker stats'" -ForegroundColor White
    }
    elseif ($avgTime -gt 15) {
        Write-Host "`n[INFO] Response time 15-30s - Acceptable, but can optimize:" -ForegroundColor Yellow
        Write-Host "   - Reduce top_k if acceptable" -ForegroundColor White
        Write-Host "   - Consider gemma:2b for balance" -ForegroundColor White
    }
    else {
        Write-Host "`n[OK] Response time < 15s - Excellent!" -ForegroundColor Green
    }
}

if ($failCount -gt 0) {
    Write-Host "`n[WARNING] $failCount failures detected:" -ForegroundColor Yellow
    Write-Host "   - Check Ollama logs: docker logs ollama" -ForegroundColor White
    Write-Host "   - Restart if needed: docker compose restart" -ForegroundColor White
    Write-Host "   - See PERFORMANCE_GUIDE.md for troubleshooting" -ForegroundColor White
}

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "Test completed!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
