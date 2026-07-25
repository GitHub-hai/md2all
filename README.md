# md2all — Markdown 转 PDF / Word / HTML

将 Markdown 文档一键转换为 **PDF**、**Word (.docx)**、**HTML** 格式。

---

## 功能

- 📕 **PDF** — 双引擎（Playwright/Chromium + WeasyPrint 自动降级），完美中文 + Emoji
- 📝 **Word (.docx)** — 保留标题层级、表格、列表、代码块语义结构
- 📄 **HTML** — Pygments 代码高亮、目录生成、响应式样式
- 🎨 代码语法高亮 (Pygments)
- 📑 可选目录生成 (TOC)
- 🐧 stdin/stdout 管道友好
- 💻 跨平台：Windows / macOS / Linux

---

## 快速安装

### 一键安装

```bash
# Linux / macOS
bash install.sh

# Windows
powershell -ExecutionPolicy Bypass -File install.ps1
```

### 手动安装

```bash
# 1. Python 依赖（清华镜像加速）
pip install markdown weasyprint python-docx pygments playwright \
  -i https://pypi.tuna.tsinghua.edu.cn/simple

# 2. Chromium 浏览器（Playwright 引擎，国内镜像）
PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright/ \
  playwright install chromium

# 3. Linux 系统依赖（仅 Linux，一次性）
sudo apt-get install -y libnspr4 libnss3 libatk-bridge2.0-0 \
  libdrm2 libxkbcommon0 libgbm1 libcups2 fonts-wqy-microhei
```

> Windows / macOS 无需步骤 3，系统已自带所需库。

---

## 使用

### 命令行

```bash
cd md2all/

# Markdown → HTML（默认，输出到终端）
python3 -m md2all.cli README.md

# Markdown → PDF（默认 Playwright 引擎）
python3 -m md2all.cli README.md -f pdf -o output.pdf

# Markdown → PDF（轻量 WeasyPrint 引擎，无需 Chromium）
python3 -m md2all.cli README.md -f pdf --pdf-engine weasyprint -o output.pdf

# Markdown → Word
python3 -m md2all.cli README.md -f docx -o output.docx

# 自定义 PDF 页面
python3 -m md2all.cli doc.md -f pdf --page-size A5 --margin 10mm

# stdin/stdout 管道
echo "# Hello World" | python3 -m md2all.cli -
cat README.md | python3 -m md2all.cli - -f pdf -o out.pdf
```

输出示例：

```
✅ 已生成: output.pdf [Playwright/Chromium]   ← 默认引擎
✅ 已生成: output.pdf [WeasyPrint]            ← 降级引擎
```

### Python API

```python
from md2all import convert, convert_file, MarkdownConverter

# 文本转换
html = convert("# Hello", fmt="html")

# 文件转换（标题自动取自第一个 H1）
convert_file("readme.md", fmt="pdf", output="out.pdf")

# 高级用法
converter = MarkdownConverter()
converter.to_html(markdown_text)
converter.to_pdf(markdown_text, "out.pdf")
print(f"引擎: {converter.used_engine}")  # "playwright" 或 "weasyprint"
converter.to_docx(markdown_text, "out.docx")
```

---

## PDF 双引擎

| 引擎 | 中文 | Emoji | 依赖 | 大小 |
|------|:----:|:-----:|------|------|
| Playwright (Chromium) | ✅ 完美 | ✅ 完美 | `playwright install chromium` | ~300MB |
| WeasyPrint | ✅ 良好 | ⚠️ 有限 | 纯 Python（需中文字体） | ~10MB |

**三级自动降级**：Playwright → WeasyPrint → HTML 文件（提示浏览器打印），用户无需手动切换。

> 关于中文渲染：采用 `@font-face` + `unicode-range` 隔离拉丁/CJK 字体，确保数字与字母不被 CJK 等宽字体渲染，彻底解决 PDF 中 "md2all" 变成 "md all" 的问题。

---

## 项目结构

```
md2all/
├── md2all/
│   ├── __init__.py        # 包入口，暴露公共 API
│   ├── converter.py       # 核心转换引擎（三级降级）
│   └── cli.py             # 命令行入口
├── tests/
│   └── test_converter.py  # 16 个单元测试
├── samples/
│   └── demo.md            # 示例 Markdown
├── install.sh             # Linux / macOS 安装脚本
├── install.ps1            # Windows 安装脚本
├── pyproject.toml         # 项目元数据
├── requirements.txt       # 依赖列表
└── README.md
```

---

## 依赖

| 库 | 用途 |
|---|------|
| [markdown](https://python-markdown.github.io/) | Markdown → HTML |
| [Playwright](https://playwright.dev/) | HTML → PDF (Chromium) |
| [WeasyPrint](https://weasyprint.org/) | HTML → PDF (纯 Python 备选) |
| [python-docx](https://python-docx.readthedocs.io/) | Word (.docx) 生成 |
| [Pygments](https://pygments.org/) | 代码块语法高亮 |

---

## License

MIT
