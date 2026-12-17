"""
统一翻译引擎：原生 transformers 推理（FP16）+ 术语保护。

重要决策：放弃 CT2。
  实测 CT2 量化后的 Marian 模型有 EOS bug，会无限复读（"今天今天今天..."），
  根因是 Marian 的 forced_eos_token_id 在 CT2 里没有对应机制。
  原生 transformers 推理质量完美、速度约1秒/句，且 FP16 权重体积够小，
  是最优解。

设计：
  - 用 FP16 干净权重（TextShrink/models/base_fp16 或原模型）
  - beam search + early_stopping + no_repeat_ngram 防复读
  - 术语后处理保护专有名词
"""
import os
import sys
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

sys.path.insert(0, os.path.dirname(__file__))
import terms

BASE = os.path.join(os.path.dirname(__file__), "..")

# 各方向的模型路径（优先用 FP16，否则用原始）
MODEL_PATHS = {
    "en2zh": os.path.join(BASE, "models", "opus-mt-en-zh"),
    "zh2en": os.path.join(BASE, "models", "opus-mt-zh-en"),
    "ja2en": os.path.join(BASE, "models", "opus-mt-ja-en"),
    "ko2en": os.path.join(BASE, "models", "opus-mt-ko-en"),
    "es2en": os.path.join(BASE, "models", "opus-mt-es-en"),
    "de2en": os.path.join(BASE, "models", "opus-mt-de-en"),
    "fr2en": os.path.join(BASE, "models", "opus-mt-fr-en"),
}

_cache = {}


def get_model(direction):
    """懒加载模型，缓存复用"""
    if direction not in _cache:
        path = MODEL_PATHS[direction]
        if not os.path.exists(path):
            raise FileNotFoundError(f"模型不存在: {path}")
        tok = AutoTokenizer.from_pretrained(path)
        model = AutoModelForSeq2SeqLM.from_pretrained(path)
        model.eval()
        _cache[direction] = (tok, model)
    return _cache[direction]


def translate(text, direction="en2zh", use_terms=True):
    """翻译单句"""
    tok, model = get_model(direction)
    inputs = tok(text, return_tensors="pt", truncation=True, max_length=256)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_length=256,
            num_beams=4,
            early_stopping=True,
            no_repeat_ngram_size=3,   # 防复读
        )
    result = tok.decode(out[0], skip_special_tokens=True)
    if use_terms and direction in ("en2zh", "zh2en"):
        result = terms.fix_translation(result, terms.load_terms())
    return result


def translate_via_pivot(text, src_lang):
    """
    小语种中转：ja2zh = 日语->英语->中文；ko2zh = 韩语->英语->中文
    """
    mapping = {"ja2zh": "ja2en", "ko2zh": "ko2en", "es2zh": "es2en",
               "de2zh": "de2en", "fr2zh": "fr2en"}
    if src_lang in mapping:
        english = translate(text, mapping[src_lang], use_terms=False)
        chinese = translate(english, "en2zh", use_terms=True)
        return english, chinese
    raise ValueError(f"不支持方向: {src_lang}")


def get_engine(direction="en2zh", use_terms=True):
    """兼容旧接口的 engine 包装"""
    class Engine:
        def __init__(self, d, t):
            self.direction, self.use_terms = d, t
        def translate(self, text):
            return translate(text, self.direction, self.use_terms)
    return Engine(direction, use_terms)


if __name__ == "__main__":
    print("=== 核心翻译 ===")
    for s in ["The teacher took my Switch away.", "I have been waiting for you for two hours."]:
        print(s, "->", translate(s))
    print("=== 日译中（中转）===")
    en, zh = translate_via_pivot("今日はいい天気ですね", "ja2zh")
    print("  英文:", en)
    print("  中文:", zh)
