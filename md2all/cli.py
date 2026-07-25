"""命令行入口."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from md2all import __version__
from md2all.converter import convert, convert_file


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="md2all",
        description="Markdown 转 PDF / Word / HTML 转换工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
示例:
  md2all readme.md                           # → readme.html
  md2all readme.md -f pdf -o out.pdf         # → out.pdf (Playwright 引擎)
  md2all readme.md -f pdf --pdf-engine weasyprint -o out.pdf
  md2all readme.md -f docx -o out.docx       # → out.docx
  md2all readme.md -f pdf --page-size A5 --margin 10mm
  echo "# Hello" | md2all -                  # stdin → stdout (HTML)

PDF 引擎:
  playwright  推荐，完美支持中文和 emoji（需安装 chromium）
  weasyprint  轻量，需系统安装中文字体
""",
    )

    p.add_argument("input", nargs="?", help="Markdown 文件路径, 或 '-' 从 stdin 读取")
    p.add_argument("-f", "--format", choices=["html", "pdf", "docx"], default="html",
                   help="输出格式 (默认: html)")
    p.add_argument("-o", "--output", help="输出文件路径 (默认: 输入文件名 + 对应扩展名)")
    p.add_argument("-t", "--title", default=None, help="文档标题 (默认: 取文件名)")
    p.add_argument("--toc-depth", type=int, default=3, help="目录深度, 0 禁用 (默认: 3)")
    p.add_argument("--highlight-style", default="default",
                   help="代码高亮 Pygments 样式 (默认: default)")
    p.add_argument("--page-size", default="A4", help="PDF 页面大小 (默认: A4)")
    p.add_argument("--margin", default="20mm", help="PDF 页边距 (默认: 20mm)")
    p.add_argument("--pdf-engine", choices=["playwright", "weasyprint"], default="playwright",
                   help="PDF 渲染引擎 (默认: playwright)")
    p.add_argument("--css", help="自定义 CSS 文件路径 (HTML/PDF 输出)")
    p.add_argument("-V", "--version", action="version", version=f"md2all {__version__}")

    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    opts = {
        "toc_depth": args.toc_depth,
        "highlight_style": args.highlight_style,
        "page_size": args.page_size,
        "margin": args.margin,
        "pdf_engine": args.pdf_engine,
        "css": args.css,
    }
    if args.title is not None:
        opts["title"] = args.title

    # stdin 模式
    if args.input is None or args.input == "-":
        text = sys.stdin.read()
        if not text.strip():
            parser.error("stdin 无内容")
        result = convert(text, fmt=args.format, output=args.output, **opts)
    else:
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"错误: 文件不存在 — {input_path}", file=sys.stderr)
            sys.exit(1)
        result = convert_file(input_path, fmt=args.format, output=args.output, **opts)

    # PDF 格式返回 (路径, 引擎名) 元组
    engine = None
    if args.format == "pdf" and isinstance(result, tuple):
        result, engine = result

    if isinstance(result, Path):
        engine_tag = _engine_label(engine) if engine else ""
        print(f"✅ 已生成: {result}{engine_tag}")
    elif args.output:
        Path(args.output).write_text(result, encoding="utf-8")
        print(f"✅ 已生成: {args.output}")
    else:
        sys.stdout.write(result)


def _engine_label(engine: str) -> str:
    """引擎标签，用于输出提示."""
    labels = {
        "playwright": " [Playwright/Chromium]",
        "weasyprint": " [WeasyPrint]",
    }
    return labels.get(engine, f" [{engine}]")


if __name__ == "__main__":
    main()
