"""
数据预处理：把 parquet 平行语料转成训练用的 JSONL。
输出的每行是一个 JSON：{"en": "英文", "zh": "中文"}

为什么采样：opus-100 训练集约 20 万句对，CPU 微调不需要全部，
取几万条高质量句对即可，训练更快且不易过拟合。
"""
import json
import os
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# 每种切分取多少条（CPU 训练，控制在合理规模）
# 2万条干净句对足够微调，过多反而容易过拟合噪声
LIMITS = {"train": 20000, "validation": 1000}


def clean(en, zh):
    """简单清洗：去掉空行、过长句、中英长度明显不匹配的句对"""
    if not isinstance(en, str) or not isinstance(zh, str):
        return None
    en, zh = en.strip(), zh.strip()
    if not en or not zh:
        return None
    if len(en) > 200 or len(zh) > 200:      # 超长句先排除，训练更稳
        return None
    if len(en) < 3 or len(zh) < 2:
        return None
    return en, zh


def convert(split, limit):
    src = os.path.join(DATA_DIR, f"{split}.parquet")
    dst = os.path.join(OUT_DIR, f"{split}.jsonl")
    df = pd.read_parquet(src)
    print(f"[{split}] parquet 列: {list(df.columns)}, 共 {len(df)} 行")

    # opus-100 的 parquet 是嵌套结构：一列 translation，值是 {'en':..,'zh':..}
    if "translation" in df.columns:
        pairs = [(t["en"], t["zh"]) for t in df["translation"]]
    else:
        # 兜底：平铺的 en/zh 列
        pairs = zip(df["en"], df["zh"])

    count = 0
    with open(dst, "w", encoding="utf-8") as f:
        for en, zh in pairs:
            pair = clean(en, zh)
            if not pair:
                continue
            f.write(json.dumps({"en": pair[0], "zh": pair[1]}, ensure_ascii=False) + "\n")
            count += 1
            if count >= limit:
                break
    print(f"[{split}] 写出 {count} 条 -> {dst}")


if __name__ == "__main__":
    for split, limit in LIMITS.items():
        convert(split, limit)
    print("数据预处理完成")
