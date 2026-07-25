# md2all 功能演示

> Markdown 转 PDF / Word / HTML 转换工具

---

## 概述

**md2all** 是一个轻量级的 Markdown 文档转换工具，支持三种主流输出格式：

| 格式 | 扩展名 | 场景 |
|------|--------|------|
| HTML | `.html` | 网页发布、预览 |
| PDF | `.pdf` | 打印、分发、归档 |
| Word | `.docx` | 编辑协作、排版 |

---

## 代码示例

### Python

```python
def hello(name: str) -> str:
    """向指定用户问好."""
    return f"Hello, {name}!"

print(hello("World"))
```

### Shell

```bash
#!/bin/bash
set -euo pipefail

echo "当前时间: $(date)"
```

---

## 特性列表

1. 自动代码高亮 (Pygments)
2. 可选目录生成 (TOC)
3. 自定义 PDF 页面尺寸
4. stdin/stdout 管道支持
5. 纯 Python，无外部二进制依赖（除 WeasyPrint 系统库）

---

## 安装方式

- **pip 安装**: `pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple`
- **直接安装**: `pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`

---

## 使用效果

```bash
$ md2all README.md -f pdf -o output.pdf
✅ 已生成: output.pdf
```

> 💡 提示：转换大文档时请确保 WeasyPrint 系统依赖已安装。
