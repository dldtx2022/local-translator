"""
小语种字幕翻译（精简版，原生推理，总量<500MB）。

支持方向：
  ja2zh  日文→中文（动漫字幕，精细）：日语 --ja-en--> 英语 --en-zh--> 中文
  ko2zh  韩文→中文（能用即可）：韩语 --ko-en--> 英语 --en-zh--> 中文

中转语言模型（opus-mt 小模型）：
  ja-en 290MB / ko-en 297MB（原始 FP32）
  用原生 transformers 推理，不用 CT2（CT2 有 EOS 复读 bug）

用法：
  python subtitle_translate.py "今日はいい天気ですね" --dir ja2zh
  python subtitle_translate.py 字幕.srt --dir ja2zh -o 输出.srt
"""
import os
import sys
import re

sys.path.insert(0, os.path.dirname(__file__))
from engine import translate, translate_via_pivot

BASE = os.path.join(os.path.dirname(__file__), "..")

# 中转语言配置：源语言 -> 第一步方向（X→en），第二步固定 en→zh
PIVOT_LANGS = {
    "ja": ("ja2en", "日语"),
    "ko": ("ko2en", "韩语"),
}


def translate_pivot(text, src_lang):
    """中转翻译：源语言 -> 英文 -> 中文"""
    if src_lang not in PIVOT_LANGS:
        raise ValueError(f"不支持 {src_lang}，可选 {list(PIVOT_LANGS)}")
    full_dir = f"{src_lang}2zh"  # ja -> ja2zh
    return translate_via_pivot(text, full_dir)


def translate_srt(path, src_lang, out_path):
    """字幕：保留序号和时间轴，只翻文本"""
    with open(path, "r", encoding="utf-8-sig") as f:
        content = f.read()
    blocks = re.split(r"\n\s*\n", content.strip())
    result = []
    for block in blocks:
        lines = block.split("\n")
        if len(lines) < 3:
            result.append(block)
            continue
        idx, timeline = lines[0], lines[1]
        text = " ".join(lines[2:])
        _, zh = translate_pivot(text, src_lang)
        result.append(f"{idx}\n{timeline}\n{zh}")
        print(f"  {idx}: {text[:30]} -> {zh[:30]}", flush=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(result))
    print(f"字幕翻译完成: {out_path}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="小语种字幕翻译（日/韩 → 中）")
    parser.add_argument("input", help="文本或字幕文件路径")
    parser.add_argument("--dir", default="ja2zh", help="方向: ja2zh/ko2zh")
    parser.add_argument("-o", "--output", help="输出字幕文件")
    args = parser.parse_args()

    src_lang = args.dir.replace("2zh", "")  # ja2zh -> ja
    if args.input.endswith(".srt"):
        if not args.output:
            args.output = os.path.splitext(args.input)[0] + "_zh.srt"
        translate_srt(args.input, src_lang, args.output)
    else:
        en, zh = translate_pivot(args.input, src_lang)
        print(f"中转英文: {en}")
        print(f"中文译文: {zh}")
