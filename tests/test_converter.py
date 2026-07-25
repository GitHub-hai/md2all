"""md2all 核心转换器测试."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from md2all.converter import MarkdownConverter, ConvertOptions, convert, convert_file


# ---------------------------------------------------------------------------
# 测试数据
# ---------------------------------------------------------------------------

SIMPLE_MD = "# Hello\n\nThis is a **test**.\n"

FULL_MD = """\
# 标题一

## 标题二

这是一段普通文本，包含 **粗体** 和 *斜体*。

```python
def foo():
    return 42
```

- 列表项 A
- 列表项 B

1. 有序项 1
2. 有序项 2

> 引用文本

| 列A | 列B |
|-----|-----|
| a1  | b1  |
| a2  | b2  |
"""


# ---------------------------------------------------------------------------
# HTML 测试
# ---------------------------------------------------------------------------

class TestHTML:
    def test_to_html_returns_string(self):
        c = MarkdownConverter()
        result = c.to_html(SIMPLE_MD)
        assert isinstance(result, str)
        assert "<!DOCTYPE html>" in result
        assert "Hello" in result
        assert "<h1" in result

    def test_to_html_fragment(self):
        c = MarkdownConverter()
        result = c.to_html(SIMPLE_MD, full_page=False)
        assert "<!DOCTYPE html>" not in result
        assert "Hello" in result
        assert "<h1" in result

    def test_to_html_with_code_block(self):
        c = MarkdownConverter()
        result = c.to_html(FULL_MD, full_page=False)
        assert 'class="highlight"' in result
        assert "foo" in result
        assert "highlight" in result

    def test_to_html_with_table(self):
        c = MarkdownConverter()
        result = c.to_html(FULL_MD, full_page=False)
        assert "<table>" in result


# ---------------------------------------------------------------------------
# PDF 测试 (需要 WeasyPrint)
# ---------------------------------------------------------------------------

class TestPDF:
    def test_to_pdf_weasyprint(self):
        """使用 WeasyPrint 引擎（无需系统 Chromium 依赖）."""
        c = MarkdownConverter(ConvertOptions(pdf_engine="weasyprint"))
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            tmp = Path(f.name)
        try:
            result = c.to_pdf(SIMPLE_MD, tmp)
            assert result.exists()
            assert result.stat().st_size > 0
        finally:
            tmp.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# DOCX 测试
# ---------------------------------------------------------------------------

class TestDOCX:
    def test_to_docx_generates_file(self):
        c = MarkdownConverter()
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            tmp = Path(f.name)
        try:
            result = c.to_docx(SIMPLE_MD, tmp)
            assert result.exists()
            assert result.stat().st_size > 0
        finally:
            tmp.unlink(missing_ok=True)

    def test_to_docx_with_complex_content(self):
        c = MarkdownConverter()
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            tmp = Path(f.name)
        try:
            result = c.to_docx(FULL_MD, tmp)
            assert result.exists()
            assert result.stat().st_size > 0
        finally:
            tmp.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# convert() 便捷函数
# ---------------------------------------------------------------------------

class TestConvertFunction:
    def test_convert_html_returns_string(self):
        result = convert(SIMPLE_MD, fmt="html")
        assert isinstance(result, str)
        assert "Hello" in result

    def test_convert_html_to_file(self):
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            tmp = Path(f.name)
        try:
            result = convert(SIMPLE_MD, fmt="html", output=tmp)
            assert isinstance(result, Path)
            assert result.exists()
        finally:
            tmp.unlink(missing_ok=True)

    def test_convert_pdf_requires_output(self):
        with pytest.raises(ValueError, match="output"):
            convert(SIMPLE_MD, fmt="pdf")

    def test_convert_docx_requires_output(self):
        with pytest.raises(ValueError, match="output"):
            convert(SIMPLE_MD, fmt="docx")

    def test_convert_unknown_format(self):
        with pytest.raises(ValueError, match="不支持的格式"):
            convert(SIMPLE_MD, fmt="xyz")


# ---------------------------------------------------------------------------
# convert_file() 便捷函数
# ---------------------------------------------------------------------------

class TestConvertFile:
    def test_convert_file_html(self):
        with tempfile.NamedTemporaryFile(suffix=".md", mode="w", delete=False) as f:
            f.write(SIMPLE_MD)
            tmp_md = Path(f.name)
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            tmp_html = Path(f.name)
        try:
            result = convert_file(tmp_md, fmt="html", output=tmp_html)
            assert result.exists()
        finally:
            tmp_md.unlink(missing_ok=True)
            tmp_html.unlink(missing_ok=True)

    def test_convert_file_auto_output_name(self):
        """测试自动生成输出文件名."""
        with tempfile.NamedTemporaryFile(suffix=".md", mode="w", delete=False) as f:
            f.write(SIMPLE_MD)
            tmp_md = Path(f.name)
        try:
            result = convert_file(tmp_md, fmt="html")
            assert isinstance(result, (str, Path))
        finally:
            tmp_md.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# ConvertOptions
# ---------------------------------------------------------------------------

class TestConvertOptions:
    def test_defaults(self):
        opts = ConvertOptions()
        assert opts.title == "Document"
        assert opts.toc_depth == 3
        assert opts.page_size == "A4"

    def test_custom(self):
        opts = ConvertOptions(title="My Doc", toc_depth=0, page_size="A5")
        assert opts.title == "My Doc"
        assert opts.toc_depth == 0
        assert opts.page_size == "A5"
