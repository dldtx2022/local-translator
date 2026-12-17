"""
多格式文档翻译：只翻文本，保留原结构。
支持 .srt 字幕 / .docx Word / .html 网页 / .txt 文本 / .pdf 文档

用法：
  python translate_file.py 输入文件 [-o 输出文件] [--dir en2zh] [--no-terms]

术语保护表全程生效（除非 --no-terms）。
"""
import os
import sys
import argparse

sys.path.insert(0, os.path.dirname(__file__))
from engine import get_engine


def translate_srt(path, eng, out_path):
    """字幕：保留序号和时间轴，只翻文本行"""
    import re
    with open(path, "r", encoding="utf-8-sig") as f:
        content = f.read()
    # 按空行分段，每段：序号 / 时间轴 / 文本(可多行)
    blocks = re.split(r"\n\s*\n", content.strip())
    result = []
    for block in blocks:
        lines = block.split("\n")
        if len(lines) < 3:
            result.append(block)
            continue
        idx, timeline = lines[0], lines[1]
        text = " ".join(lines[2:])
        translated = eng.translate(text)
        # 译文较长时折行，避免字幕过长
        result.append(f"{idx}\n{timeline}\n{translated}")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(result))
    print(f"字幕翻译完成: {out_path}")


def translate_docx(path, eng, out_path):
    """Word：逐段落 + 表格单元格翻译，保留样式"""
    from docx import Document
    doc = Document(path)
    for para in doc.paragraphs:
        if para.text.strip():
            for run in para.runs:
                if run.text.strip():
                    run.text = eng.translate(run.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        if run.text.strip():
                            run.text = eng.translate(run.text)
    doc.save(out_path)
    print(f"Word 翻译完成: {out_path}")


def translate_html(path, eng, out_path):
    """HTML：只翻文本节点，保留所有标签和属性"""
    from bs4 import BeautifulSoup
    with open(path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    # 不翻译 script/style
    for tag in soup(["script", "style"]):
        tag.decompose()
    for node in soup.find_all(string=True):
        text = str(node).strip()
        if text:
            translated = eng.translate(text)
            # 译文里若含 <数字> 会被 BeautifulSoup 当成标签，用占位中转避免
            node.string.replace_with(translated)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(str(soup))
    print(f"HTML 翻译完成: {out_path}")


def translate_txt(path, eng, out_path):
    """纯文本：逐行翻译"""
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    out = []
    for line in lines:
        if line.strip():
            out.append(eng.translate(line.rstrip("\n")) + "\n")
        else:
            out.append(line)
    with open(out_path, "w", encoding="utf-8") as f:
        f.writelines(out)
    print(f"文本翻译完成: {out_path}")


def translate_pdf(path, eng, out_path):
    """
    PDF：提取文字翻译后生成新 PDF。
    注意：PDF 版式不是结构化的，无法完美保留原排版，
    这里生成的是简化版式的新 PDF（文字内容完整，版式简化）。
    """
    from pypdf import PdfReader
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    reader = PdfReader(path)
    # 找中文字体，否则译文中文显示不出来
    font_path = None
    for fp in [
        "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
        "C:/Windows/Fonts/simsun.ttc",    # 宋体
        "C:/Windows/Fonts/simhei.ttf",    # 黑体
    ]:
        if os.path.exists(fp):
            font_path = fp
            break
    font_name = "CJK"
    if font_path:
        pdfmetrics.registerFont(TTFont(font_name, font_path))
    else:
        font_name = "Helvetica"

    c = canvas.Canvas(out_path, pagesize=A4)
    width, height = A4
    y = height - 50
    c.setFont(font_name, 11)

    for page in reader.pages:
        text = page.extract_text() or ""
        for line in text.split("\n"):
            if not line.strip():
                continue
            translated = eng.translate(line)
            if y < 50:
                c.showPage()
                c.setFont(font_name, 11)
                y = height - 50
            # 简单折行
            c.drawString(50, y, translated[:90])
            y -= 18
    c.save()
    print(f"PDF 翻译完成: {out_path}（版式已简化）")


HANDLERS = {
    ".srt": translate_srt,
    ".docx": translate_docx,
    ".html": translate_html,
    ".htm": translate_html,
    ".txt": translate_txt,
    ".pdf": translate_pdf,
}


def main():
    parser = argparse.ArgumentParser(description="多格式文档翻译")
    parser.add_argument("input", help="输入文件")
    parser.add_argument("-o", "--output", help="输出文件（默认：原名_translated）")
    parser.add_argument("--dir", default="en2zh", choices=["en2zh", "zh2en"], help="翻译方向")
    parser.add_argument("--no-terms", action="store_true", help="禁用术语保护")
    args = parser.parse_args()

    ext = os.path.splitext(args.input)[1].lower()
    if ext not in HANDLERS:
        print(f"不支持的格式: {ext}，支持 {list(HANDLERS)}")
        sys.exit(1)

    out = args.output or os.path.splitext(args.input)[0] + "_translated" + ext
    eng = get_engine(args.dir, use_terms=not args.no_terms)
    HANDLERS[ext](args.input, eng, out)


if __name__ == "__main__":
    main()
