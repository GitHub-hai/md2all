#!/usr/bin/env bash
# md2all 一键安装脚本 (Linux / macOS / WSL)
# 用法: curl -fsSL <url> | bash  或  bash install.sh

set -euo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info()  { echo -e "${GREEN}[+]${NC} $*"; }
warn()  { echo -e "${YELLOW}[!]${NC} $*"; }
err()   { echo -e "${RED}[x]${NC} $*"; exit 1; }

OS="$(uname -s)"
MIRROR="${PIP_INDEX:-https://pypi.tuna.tsinghua.edu.cn/simple}"
PLAYWRIGHT_MIRROR="${PLAYWRIGHT_DOWNLOAD_HOST:-https://npmmirror.com/mirrors/playwright/}"

echo "============================================"
echo "  md2all 安装脚本"
echo "============================================"
echo ""

# ---- 步骤 1: 检查 Python ----
info "检查 Python ..."
if command -v python3 &>/dev/null; then
    PYTHON=python3
    PIP=pip3
elif command -v python &>/dev/null; then
    PYTHON=python
    PIP=pip
else
    err "未找到 Python，请先安装 Python 3.10+"
fi

PY_VER=$($PYTHON -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
info "Python $PY_VER ($(command -v $PYTHON))"

# ---- 步骤 2: 安装系统依赖 (仅 Linux) ----
if [ "$OS" = "Linux" ]; then
    info "检测到 Linux，安装系统依赖 ..."
    if command -v sudo &>/dev/null; then
        SUDO="sudo"
    else
        SUDO=""
    fi

    PKGS="libnspr4 libnss3 libatk-bridge2.0-0 libdrm2 libxkbcommon0 libgbm1 libcups2"
    # Ubuntu 24.04+ 使用 libasound2t64
    if ldconfig -p 2>/dev/null | grep -q libasound; then
        ALREADY_HAS_ALSA=true
    else
        if apt-cache show libasound2t64 &>/dev/null 2>&1; then
            PKGS="$PKGS libasound2t64"
        elif apt-cache show libasound2 &>/dev/null 2>&1; then
            PKGS="$PKGS libasound2"
        fi
    fi

    # 可选：中文字体
    if apt-cache show fonts-wqy-microhei &>/dev/null 2>&1; then
        PKGS="$PKGS fonts-wqy-microhei"
    fi

    # 可选：emoji 字体
    if apt-cache show fonts-noto-color-emoji &>/dev/null 2>&1; then
        PKGS="$PKGS fonts-noto-color-emoji"
    fi

    if [ -n "$SUDO" ]; then
        info "安装 apt 包: $PKGS"
        $SUDO apt-get update -qq
        $SUDO apt-get install -y -qq $PKGS
    else
        warn "无 sudo 权限，跳过系统依赖安装"
        warn "请手动安装: apt-get install $PKGS"
    fi
elif [ "$OS" = "Darwin" ]; then
    info "检测到 macOS，无需额外系统依赖"
fi

# ---- 步骤 3: 安装 Python 包 ----
info "安装 Python 依赖 (镜像: $MIRROR) ..."
$PIP install --break-system-packages \
    markdown weasyprint python-docx pygments playwright \
    -i "$MIRROR" 2>&1 | tail -3

# ---- 步骤 4: 安装 Chromium ----
info "安装 Chromium (Playwright) ..."
export PLAYWRIGHT_DOWNLOAD_HOST="$PLAYWRIGHT_MIRROR"
$PYTHON -m playwright install chromium 2>&1 | tail -3

# ---- 完成 ----
echo ""
echo "============================================"
echo "  md2all 安装完成！"
echo "============================================"
echo ""
echo "  使用方式:"
echo "    cd /path/to/md2all"
echo "    python3 -m md2all.cli README.md -f pdf -o out.pdf"
echo "    python3 -m md2all.cli README.md -f docx -o out.docx"
echo "    python3 -m md2all.cli README.md -f html -o out.html"
echo ""
