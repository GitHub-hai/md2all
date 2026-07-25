"""核心转换引擎：Markdown → HTML / PDF / Word."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Optional

import markdown


# ---------------------------------------------------------------------------
# HTML 模板
# ---------------------------------------------------------------------------

HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        @font-face {{
            font-family: 'LatinFont';
            src: local('DejaVu Sans'), local('Segoe UI'),
                 local('Helvetica'), local('Arial');
            unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC,
                           U+02C6, U+02DA, U+02DC, U+2000-206F, U+2074,
                           U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215,
                           U+FEFF, U+FFFD;
        }}
        @font-face {{
            font-family: 'CJKFont';
            src: local('WenQuanYi Micro Hei'), local('Microsoft YaHei'),
                 local('PingFang SC'), local('Noto Sans CJK SC');
            unicode-range: U+2E80-2EFF, U+3000-303F, U+3400-4DBF, U+4E00-9FFF,
                           U+F900-FAFF, U+FE30-FE4F, U+FF00-FFEF;
        }}
        @font-face {{
            font-family: 'EmojiFont';
            src: local('Noto Color Emoji'), local('Apple Color Emoji'),
                 local('Segoe UI Emoji');
            unicode-range: U+2600-26FF, U+2700-27BF, U+1F300-1F5FF,
                           U+1F600-1F64F, U+1F680-1F6FF, U+1F900-1F9FF;
        }}
        :root {{
            --text-color: #1a1a1a;
            --bg-color: #ffffff;
            --code-bg: #f5f5f5;
            --border-color: #e0e0e0;
            --link-color: #0366d6;
            --heading-color: #24292e;
        }}
        * {{ box-sizing: border-box; }}
        body {{
            max-width: 860px;
            margin: 0 auto;
            padding: 40px 24px 80px;
            font-family: 'LatinFont', 'CJKFont', 'EmojiFont', sans-serif;
            font-size: 16px;
            line-height: 1.7;
            color: var(--text-color);
            background: var(--bg-color);
        }}
        h1, h2, h3, h4, h5, h6 {{
            margin-top: 28px;
            margin-bottom: 16px;
            color: var(--heading-color);
            line-height: 1.35;
        }}
        h1 {{ font-size: 2em; border-bottom: 1px solid var(--border-color); padding-bottom: .3em; }}
        h2 {{ font-size: 1.5em; border-bottom: 1px solid var(--border-color); padding-bottom: .25em; }}
        h3 {{ font-size: 1.25em; }}
        p {{ margin: 0 0 16px; }}
        a {{ color: var(--link-color); text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        code {{
            font-family: "Fira Code", "Cascadia Code", "JetBrains Mono",
                         "SF Mono", "Source Code Pro", monospace;
            background: var(--code-bg);
            padding: .2em .4em;
            border-radius: 3px;
            font-size: 0.9em;
        }}
        pre {{
            background: var(--code-bg);
            padding: 16px;
            border-radius: 6px;
            overflow-x: auto;
            line-height: 1.45;
        }}
        pre code {{
            background: none;
            padding: 0;
            font-size: 0.88em;
        }}
        blockquote {{
            margin: 0 0 16px;
            padding: 0 16px;
            color: #6a737d;
            border-left: 4px solid #dfe2e5;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 16px;
        }}
        th, td {{
            padding: 8px 12px;
            border: 1px solid var(--border-color);
            text-align: left;
        }}
        th {{ background: #f6f8fa; font-weight: 600; }}
        tr:nth-child(even) {{ background: #fafbfc; }}
        img {{ max-width: 100%; }}
        ul, ol {{ padding-left: 2em; margin-bottom: 16px; }}
        li {{ margin-bottom: 4px; }}
        hr {{ border: none; border-top: 1px solid var(--border-color); margin: 24px 0; }}
        @media print {{
            body {{ max-width: 100%; padding: 0; }}
        }}
        @page {{
            size: {page_size};
            margin: {margin};
        }}
    </style>
</head>
<body>
{body}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 数据模型
# ---------------------------------------------------------------------------

@dataclass
class ConvertOptions:
    """转换选项."""

    title: str = "Document"
    css: Optional[str] = None            # 自定义 CSS 文件路径
    highlight_style: str = "default"     # Pygments 代码高亮样式
    toc_depth: int = 3                   # 目录深度 (0 = 不生成)
    page_size: str = "A4"               # PDF 页面大小
    margin: str = "20mm"                # PDF 页边距
    pdf_engine: Literal["playwright", "weasyprint"] = "playwright"
    engine_extra: dict = field(default_factory=dict)  # 传给引擎的额外参数


# ---------------------------------------------------------------------------
# 转换器
# ---------------------------------------------------------------------------

class MarkdownConverter:
    """Markdown 文档转换器.

    支持输出格式: HTML, PDF (Playwright/WeasyPrint), DOCX.

    PDF 引擎对比:
    ┌─────────────┬──────────────┬───────────────────┐
    │ 引擎         │ 中文 / Emoji  │ 依赖               │
    ├─────────────┼──────────────┼───────────────────┤
    │ playwright  │ ✅ 完美       │ pip install play-  │
    │             │               │ wright + chromium  │
    ├─────────────┼──────────────┼───────────────────┤
    │ weasyprint  │ ⚠️ 需字体     │ pip install weasy- │
    │             │               │ print + 系统字体    │
    └─────────────┴──────────────┴───────────────────┘
    """

    def __init__(self, options: Optional[ConvertOptions] = None) -> None:
        self.options = options or ConvertOptions()
        self.used_engine: str | None = None   # PDF 实际使用的引擎名

    # ---- 内部 ------------------------------------------------------------

    def _md_to_html_body(self, text: str) -> str:
        """将 Markdown 文本转为 HTML body 片段."""
        extensions = [
            "markdown.extensions.extra",
            "markdown.extensions.codehilite",
            "markdown.extensions.toc",
            "markdown.extensions.sane_lists",
            "markdown.extensions.smarty",
        ]
        ext_configs = {
            "markdown.extensions.codehilite": {
                "guess_lang": True,
                "css_class": "highlight",
                "pygments_style": self.options.highlight_style,
            },
            "markdown.extensions.toc": {
                "toc_depth": str(self.options.toc_depth),
                "title": "目录",
            },
        }

        md = markdown.Markdown(extensions=extensions, extension_configs=ext_configs)
        return md.convert(text)

    def _full_html(self, body: str, title: str = "") -> str:
        """将 HTML body 包裹进完整 HTML 模板."""
        return HTML_TEMPLATE.format(
            title=title or self.options.title,
            body=body,
            page_size=self.options.page_size,
            margin=self.options.margin,
        )

    # ---- 公开 API --------------------------------------------------------

    def to_html(self, markdown_text: str, *, full_page: bool = True) -> str:
        """Markdown → HTML.

        Args:
            markdown_text: Markdown 源文本.
            full_page: True 返回完整 HTML 页面, False 仅返回 body 片段.

        Returns:
            HTML 字符串.
        """
        body = self._md_to_html_body(markdown_text)
        if full_page:
            return self._full_html(body)
        return body

    # ---- PDF -------------------------------------------------------------

    def to_pdf(
        self,
        markdown_text: str,
        output_path: str | Path,
    ) -> Path:
        """Markdown → PDF，支持三级自动降级.

        降级链路: Playwright → WeasyPrint → HTML 文件(提示浏览器打印).
        实际使用的引擎记录在 self.used_engine 中.

        Args:
            markdown_text: Markdown 源文本.
            output_path: 输出 PDF 文件路径.

        Returns:
            输出文件路径.
        """
        output_path = Path(output_path)

        fallback_chain = (
            ["playwright", "weasyprint"]
            if self.options.pdf_engine == "playwright"
            else ["weasyprint", "playwright"]
        )

        last_error = ""
        for engine in fallback_chain:
            try:
                if engine == "playwright":
                    result = self._to_pdf_playwright(markdown_text, output_path)
                else:
                    result = self._to_pdf_weasyprint(markdown_text, output_path)
                self.used_engine = engine
                return result
            except Exception as e:
                last_error = str(e)
                continue

        # 所有引擎都失败 → 输出 HTML 兜底
        html_path = output_path.with_suffix(".html")
        html_str = self.to_html(markdown_text, full_page=True)
        html_path.write_text(html_str, encoding="utf-8")
        raise RuntimeError(
            f"所有 PDF 引擎均失败:\n{last_error}\n\n"
            f"已生成 HTML 文件: {html_path}\n"
            f"请在浏览器中打开该文件，使用「打印 → 另存为 PDF」获得 PDF 文档。"
        )

    def _to_pdf_playwright(self, markdown_text: str, output_path: Path) -> Path:
        """使用 Playwright (Chromium) 渲染 HTML → PDF."""
        output_path = output_path.resolve()
        html_str = self.to_html(markdown_text, full_page=True)

        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(
                args=["--no-sandbox", "--disable-setuid-sandbox"],
            )
            page = browser.new_page()
            page.set_content(html_str, wait_until="networkidle")
            page.pdf(
                path=str(output_path),
                format=self.options.page_size,
                margin={
                    "top": self.options.margin,
                    "bottom": self.options.margin,
                    "left": self.options.margin,
                    "right": self.options.margin,
                },
                print_background=True,
            )
            browser.close()

        return output_path

    def _to_pdf_weasyprint(self, markdown_text: str, output_path: Path) -> Path:
        """使用 WeasyPrint 渲染 HTML → PDF."""
        from weasyprint import HTML

        html_str = self.to_html(markdown_text, full_page=True)
        doc = HTML(string=html_str)
        doc.write_pdf(
            target=output_path,
            optimize_size=("fonts", "images"),
        )
        return output_path

    # ---- DOCX ------------------------------------------------------------

    def to_docx(self, markdown_text: str, output_path: str | Path) -> Path:
        """Markdown → Word (.docx).

        解析 Markdown AST 逐元素构建 Word 文档，保留标题层级、
        表格、代码块、列表等语义结构.

        Args:
            markdown_text: Markdown 源文本.
            output_path: 输出 .docx 文件路径.

        Returns:
            输出文件的 Path.
        """
        from docx import Document
        from docx.shared import Pt

        output_path = Path(output_path)
        doc = Document()

        style = doc.styles["Normal"]
        font = style.font
        font.name = "Arial"
        font.size = Pt(11)

        self._render_md_elements(doc, markdown_text)
        doc.save(str(output_path))
        return output_path

    # ---- Markdown 逐行渲染为 Word 元素 -------------------------------------

    def _render_md_elements(self, doc, text: str) -> None:
        """将 Markdown 文本逐段渲染到 Word 文档."""
        lines = text.split("\n")
        i = 0
        in_code_block = False
        code_lines: list[str] = []
        code_lang = ""

        while i < len(lines):
            line = lines[i]

            if line.strip().startswith("```"):
                if not in_code_block:
                    in_code_block = True
                    code_lang = line.strip()[3:].strip()
                    code_lines = []
                else:
                    in_code_block = False
                    self._add_code_block(doc, "\n".join(code_lines))
                i += 1
                continue

            if in_code_block:
                code_lines.append(line)
                i += 1
                continue

            if not line.strip():
                i += 1
                continue

            # 标题
            heading_match = re.match(r"^(#{1,6})\s+(.+)", line)
            if heading_match:
                level = len(heading_match.group(1))
                title_text = heading_match.group(2).strip()
                doc.add_heading(title_text, level=min(level, 4))
                i += 1
                continue

            # 无序列表
            if re.match(r"^(\s*)[-*+]\s+(.+)", line):
                p = doc.add_paragraph(
                    re.match(r"^(\s*)[-*+]\s+(.+)", line).group(2),
                    style="List Bullet",
                )
                i += 1
                continue

            # 有序列表
            ol_match = re.match(r"^(\s*)\d+\.\s+(.+)", line)
            if ol_match:
                doc.add_paragraph(ol_match.group(2), style="List Number")
                i += 1
                continue

            # 引用
            bq_match = re.match(r"^>\s?(.*)", line)
            if bq_match:
                self._add_blockquote(doc, bq_match.group(1))
                i += 1
                continue

            # 水平线
            if line.strip() in ("---", "***", "___"):
                doc.add_paragraph("─" * 40)
                i += 1
                continue

            # 表格
            if "|" in line and i + 1 < len(lines) and "---" in lines[i + 1]:
                table_lines = [line]
                i += 1  # 跳过分隔行
                i += 1
                while i < len(lines) and "|" in lines[i]:
                    table_lines.append(lines[i])
                    i += 1
                self._add_table(doc, table_lines)
                continue

            self._add_paragraph(doc, line)
            i += 1

    def _add_paragraph(self, doc, text: str) -> None:
        p = doc.add_paragraph()
        p.add_run(text)

    def _add_blockquote(self, doc, text: str) -> None:
        from docx.shared import Pt, RGBColor
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(24)
        run = p.add_run(text)
        run.font.italic = True
        run.font.color.rgb = RGBColor(0x6A, 0x73, 0x7D)

    def _add_code_block(self, doc, code: str) -> None:
        from docx.shared import Pt, RGBColor
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(12)
        run = p.add_run(code)
        run.font.name = "Courier New"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x24, 0x29, 0x2E)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "F5F5F5")
        shd.set(qn("w:val"), "clear")
        p.paragraph_format.element.get_or_add_pPr().append(shd)

    def _add_table(self, doc, table_lines: list[str]) -> None:
        rows = []
        for line in table_lines:
            cells = [c.strip() for c in line.strip("|").split("|")]
            rows.append(cells)

        if not rows:
            return

        num_cols = max(len(r) for r in rows)
        table = doc.add_table(rows=len(rows), cols=num_cols, style="Light Grid Accent 1")

        for ri, row in enumerate(rows):
            for ci, cell_text in enumerate(row):
                if ci < num_cols:
                    table.cell(ri, ci).text = cell_text


# ---------------------------------------------------------------------------
# 便捷函数
# ---------------------------------------------------------------------------

def convert(
    markdown_text: str,
    fmt: str = "html",
    output: Optional[str | Path] = None,
    **kwargs,
) -> str | Path:
    """便捷转换函数.

    Args:
        markdown_text: Markdown 源文本.
        fmt: 目标格式 - "html", "pdf", "docx".
        output: 输出路径 (pdf/docx 必填; html 可选，不填返回字符串).
        **kwargs: 传递给 ConvertOptions 的参数.

    Returns:
        HTML 格式返回字符串, PDF/DOCX 返回输出路径.

    Raises:
        ValueError: 格式不支持或缺少必要参数.
    """
    opts = ConvertOptions(**kwargs)
    converter = MarkdownConverter(opts)

    fmt_lower = fmt.lower()
    if fmt_lower == "html":
        result = converter.to_html(markdown_text)
        if output:
            output = Path(output)
            output.write_text(result, encoding="utf-8")
            return output
        return result

    if fmt_lower == "pdf":
        if not output:
            raise ValueError("PDF 输出必须指定 output 路径")
        result = converter.to_pdf(markdown_text, output)
        return result, converter.used_engine  # type: ignore[return-value]

    if fmt_lower == "docx":
        if not output:
            raise ValueError("DOCX 输出必须指定 output 路径")
        return converter.to_docx(markdown_text, output)

    raise ValueError(f"不支持的格式: {fmt!r}，可选: html, pdf, docx")


def convert_file(
    input_path: str | Path,
    fmt: str = "html",
    output: Optional[str | Path] = None,
    **kwargs,
) -> str | Path:
    """从文件读取 Markdown 并转换.

    Args:
        input_path: Markdown 文件路径.
        fmt: 目标格式.
        output: 输出路径 (默认: 同输入文件名 + 对应扩展名).
        **kwargs: 传递给 ConvertOptions 的参数.

    Returns:
        同 convert().
    """
    input_path = Path(input_path)
    text = input_path.read_text(encoding="utf-8")

    if output is None:
        ext_map = {"html": ".html", "pdf": ".pdf", "docx": ".docx"}
        output = input_path.with_suffix(ext_map.get(fmt, ".out"))

    if "title" not in kwargs:
        # 优先取第一个 H1 标题，回退到文件名
        for line in text.split("\n"):
            m = re.match(r"^#\s+(.+)", line)
            if m:
                kwargs["title"] = m.group(1).strip()
                break
        else:
            kwargs["title"] = input_path.stem

    return convert(text, fmt=fmt, output=output, **kwargs)
