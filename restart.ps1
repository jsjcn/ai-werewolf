# AI Werewolf 前后端一键重启脚本
# 用法: .\restart.ps1

$ErrorActionPreference = "Continue"
$projectRoot = $PSScriptRoot
if (-not $projectRoot) { $projectRoot = (Get-Location).Path }

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AI Werewolf 前后端重启脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "项目路径: $projectRoot" -ForegroundColor Gray
Write-Host ""

# ---- 1. 停止旧进程 ----
Write-Host "[1/3] 停止旧的前后端进程..." -ForegroundColor Yellow

function Stop-PortProcess {
    param([int]$Port, [string]$Name)
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if (-not $conns) {
        Write-Host "  - $Name (端口 $Port) 未运行" -ForegroundColor Gray
        return
    }
    $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($processId in $pids) {
        try {
            $proc = Get-Process -Id $processId -ErrorAction Stop
            Write-Host "  - 停止 $Name PID=$processId ($($proc.ProcessName))" -ForegroundColor Gray
            Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
        } catch {
            Write-Host "  - 进程 $processId 已不存在" -ForegroundColor Gray
        }
    }
    Start-Sleep -Milliseconds 800
}

Stop-PortProcess -Port 8000 -Name "后端"
Stop-PortProcess -Port 5173 -Name "前端"

Write-Host "  ✓ 旧进程已清理" -ForegroundColor Green
Write-Host ""

# ---- 2. 启动后端 ----
Write-Host "[2/3] 启动后端 (新窗口)..." -ForegroundColor Yellow

$backendScript = @"
Set-Location '$projectRoot'
Write-Host '=== Backend (port 8000) ===' -ForegroundColor Cyan
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
"@

$backendScriptPath = Join-Path $env:TEMP "werewolf_backend.ps1"
$backendScript | Out-File -FilePath $backendScriptPath -Encoding UTF8
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", $backendScriptPath -WindowStyle Normal

Write-Host "  - 等待后端就绪..." -ForegroundColor Gray
$backendReady = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
        $backendReady = $true
        break
    }
}
if ($backendReady) {
    Write-Host "  ✓ 后端已启动: http://127.0.0.1:8000" -ForegroundColor Green
} else {
    Write-Host "  ⚠ 后端启动超时，请查看后端窗口的报错信息" -ForegroundColor Yellow
}
Write-Host ""

# ---- 3. 启动前端 ----
Write-Host "[3/3] 启动前端 (新窗口)..." -ForegroundColor Yellow

$frontendScript = @"
Set-Location '$projectRoot\frontend'
Write-Host '=== Frontend (port 5173) ===' -ForegroundColor Cyan
npm.cmd run dev
"@

$frontendScriptPath = Join-Path $env:TEMP "werewolf_frontend.ps1"
$frontendScript | Out-File -FilePath $frontendScriptPath -Encoding UTF8
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", $frontendScriptPath -WindowStyle Normal

Write-Host "  - 等待前端就绪..." -ForegroundColor Gray
$frontendReady = $false
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Milliseconds 500
    if (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue) {
        $frontendReady = $true
        break
    }
}
if ($frontendReady) {
    Write-Host "  ✓ 前端已启动: http://127.0.0.1:5173" -ForegroundColor Green
} else {
    Write-Host "  ⚠ 前端启动超时，请查看前端窗口的报错信息" -ForegroundColor Yellow
}
Write-Host ""

# ---- 4. 完成 ----
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  启动完成" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "后端: http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "前端: http://127.0.0.1:5173" -ForegroundColor Cyan
Write-Host ""
Write-Host "提示:" -ForegroundColor Yellow
Write-Host "  - 服务在独立窗口运行，关闭窗口即停止服务" -ForegroundColor Gray
Write-Host "  - 浏览器请按 Ctrl+Shift+R 强制刷新缓存" -ForegroundColor Gray
Write-Host "  - 再次运行 .\restart.ps1 即可重启" -ForegroundColor Gray
Write-Host ""

# 自动打开浏览器（可选）
$openBrowser = Read-Host "是否自动打开浏览器？(Y/n)"
if ($openBrowser -eq "" -or $openBrowser -match "^[Yy]") {
    Start-Process "http://127.0.0.1:5173"
}
