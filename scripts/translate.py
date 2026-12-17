"""
翻译推理脚本：加载微调后的模型，英译中。
支持命令行直接传文本，或进入交互模式。

运行：
    python scripts/translate.py "Hello world"
    python scripts/translate.py        # 进入交互模式
"""
import os
import sys
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
FINETUNED = os.path.join(BASE_DIR, "output", "finetuned")
BASEMODEL = os.path.join(BASE_DIR, "models", "opus-mt-en-zh")

# 优先用微调模型，没有则用基座
MODEL_DIR = FINETUNED if os.path.exists(os.path.join(FINETUNED, "pytorch_model.bin")) else BASEMODEL
print(f"加载模型: {MODEL_DIR}")

tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_DIR)
model.eval()


def translate(text, max_length=256):
    inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=max_length)
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_length=max_length,
            num_beams=4,          # beam search，译文更通顺
            early_stopping=True,
        )
    return tokenizer.decode(outputs[0], skip_special_tokens=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(translate(" ".join(sys.argv[1:])))
    else:
        print("英译中交互模式，输入 q 退出。")
        while True:
            line = input("> ")
            if line.strip().lower() == "q":
                break
            if line.strip():
                print(translate(line))
