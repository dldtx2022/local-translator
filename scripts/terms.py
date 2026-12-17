"""
术语保护层：翻译后把误译替换回正确形式（后处理法）。

为什么用后处理而不是占位符：
  实测发现，往原文里插 <0> 这类模型没见过的符号，会触发基座模型
  "复读机"式退化（玩玩玩玩玩），且 beam>=2 会把占位符拆散。
  后处理让模型全程看到正常句子，质量不受影响，替换 100% 可控。

每条术语规则：
  source   - 原文里的词
  strategy - keep(保留原文) 或 zh(固定译成中文)
  wrong    - 模型常见的误译列表，翻译后把这些替换掉
"""
import json
import os

BASE = os.path.join(os.path.dirname(__file__), "..")
TERMS_FILE = os.path.join(BASE, "data", "terms.json")


def load_terms(path=TERMS_FILE):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def fix_translation(text, terms):
    """
    翻译后处理：把误译词替换回目标形式。
    - keep 策略：误译 -> 原文（如 切换器 -> Switch）
    - zh   策略：误译或原文 -> 固定中文（如 Minecraft -> 我的世界）
    """
    out = text
    for t in terms:
        target = t.get("zh", t.get("source")) if t.get("strategy") == "zh" else t.get("keep", t.get("source"))
        wrong = t.get("wrong", [])
        # 长误译优先替换，避免短词抢先（如"开关"抢在"专业开关"前）
        for w in sorted(wrong, key=len, reverse=True):
            if w and w != target:
                out = out.replace(w, target)
        # zh 策略：若原文残留在译文里，也替换成固定中文
        if t.get("strategy") == "zh":
            src = t.get("source", "")
            if src and src != target:
                out = out.replace(src, target)
    return out


if __name__ == "__main__":
    terms = load_terms()
    print(f"加载 {len(terms)} 条术语规则")
    demo = "老師帶走了我的切换器。I played 开关 yesterday with Python。"
    print("修正前:", demo)
    print("修正后:", fix_translation(demo, terms))
