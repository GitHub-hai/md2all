# md2all 一键安装脚本 (Windows PowerShell)
# 用法: powershell -ExecutionPolicy Bypass -File install.ps1

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  md2all 安装脚本 (Windows)" -ForegroundColor Cyan
Write-Host "============================================"
Write-Host ""

# ---- 步骤 1: 检查 Python ----
Write-Host "[+] 检查 Python ..." -ForegroundColor Green
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command python3 -ErrorAction SilentlyContinue
}
if (-not $python) {
    Write-Host "[x] 未找到 Python，请先安装 Python 3.10+: https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}
$ver = & $python.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
Write-Host "[+] Python $ver ($($python.Source))" -ForegroundColor Green

# ---- 步骤 2: 安装 Python 包 ----
Write-Host "[+] 安装 Python 依赖 ..." -ForegroundColor Green
$env:PIP_INDEX_URL = "https://pypi.tuna.tsinghua.edu.cn/simple"
& $python.Source -m pip install --user markdown weasyprint python-docx pygments playwright

# ---- 步骤 3: 安装 Chromium ----
Write-Host "[+] 安装 Chromium (Playwright) ..." -ForegroundColor Green
$env:PLAYWRIGHT_DOWNLOAD_HOST = "https://npmmirror.com/mirrors/playwright/"
& $python.Source -m playwright install chromium

# ---- 完成 ----
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  md2all 安装完成！" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  使用方式:" -ForegroundColor Yellow
Write-Host "    cd C:\path\to\md2all"
Write-Host "    python -m md2all.cli README.md -f pdf -o out.pdf"
Write-Host "    python -m md2all.cli README.md -f docx -o out.docx"
Write-Host "    python -m md2all.cli README.md -f html -o out.html"
Write-Host ""
