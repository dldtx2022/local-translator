"""
本地翻译器 Web UI（Gradio 6）
毛玻璃效果 + 渐变背景，调用统一引擎。

功能：
  1. 文本翻译（英→中、中→英、日→中、韩→中）
  2. 批量翻译（逐句，适合字幕）
  3. 文档翻译（srt/docx/html/txt/pdf，保留结构）
  4. 术语表管理（查看/添加/删除）
  5. 翻译历史

启动：
    python scripts/app.py
浏览器打开 http://localhost:7860
"""
import os
import sys
import json
import gradio as gr

sys.path.insert(0, os.path.dirname(__file__))
from engine import translate, translate_via_pivot
import terms

BASE = os.path.join(os.path.dirname(__file__), "..")
TERMS_FILE = os.path.join(BASE, "data", "terms.json")

# 所有可能的方向（UI 会根据已安装的语言包动态筛选）
ALL_DIRECTIONS = {
    "英文 → 中文": ("en2zh", False, None),
    "中文 → 英文": ("zh2en", False, None),
    "日文 → 中文（动漫字幕）": ("ja2zh", True, "ja"),
    "韩文 → 中文": ("ko2zh", True, "ko"),
    "西班牙语 → 中文": ("es2zh", True, "es"),
    "德语 → 中文": ("de2zh", True, "de"),
    "法语 → 中文": ("fr2zh", True, "fr"),
}

# 语言包代码 -> 模型目录（用于判断是否安装）
LANGPACK_MODEL_DIR = {
    "ja": "opus-mt-ja-en", "ko": "opus-mt-ko-en", "es": "opus-mt-es-en",
    "de": "opus-mt-de-en", "fr": "opus-mt-fr-en",
}


def is_pack_installed(code):
    if code is None:
        return True
    d = os.path.join(BASE, "models", LANGPACK_MODEL_DIR.get(code, ""))
    return os.path.exists(os.path.join(d, "pytorch_model.bin"))


def available_directions():
    """只返回已安装语言包对应的方向"""
    return [name for name, (_, _, pack) in ALL_DIRECTIONS.items() if is_pack_installed(pack)]


DIRECTIONS = {k: (v[0], v[1]) for k, v in ALL_DIRECTIONS.items()}

EXAMPLES = {
    "英文 → 中文": [
        "The teacher took my Switch away.",
        "I have been waiting for you for two hours.",
        "This is a challenging task, but we can finish it together.",
    ],
    "中文 → 英文": [
        "今天天气很好，我们一起去公园吧。",
        "老师把我的Switch没收了。",
        "这个项目很有挑战性，但我们可以一起完成。",
    ],
    "日文 → 中文（动漫字幕）": [
        "今日はいい天気ですね",
        "一緒に公園に行きましょう",
        "待って、ちょっと待って!",
    ],
    "韩文 → 中文": [
        "안녕하세요",
        "오늘 날씨가 정말 좋네요",
    ],
    "西班牙语 → 中文": [
        "Hola, ¿cómo estás?",
        "Hoy hace muy buen tiempo.",
    ],
    "德语 → 中文": [
        "Guten Tag, wie geht es Ihnen?",
        "Das Wetter ist heute sehr schön.",
    ],
    "法语 → 中文": [
        "Bonjour, comment ça va?",
        "Il fait beau aujourd'hui.",
    ],
}

# 翻译历史（内存）
history = []


def do_translate(text, direction_label, use_term):
    if not text.strip():
        return ""
    internal, is_pivot = DIRECTIONS[direction_label]
    try:
        if is_pivot:
            _, result = translate_via_pivot(text, internal)
        else:
            result = translate(text, internal, use_terms=use_term)
        history.append((direction_label, text.strip(), result))
        return result
    except Exception as e:
        return f"[错误] {e}"


def do_batch(text, direction_label, use_term):
    """批量翻译：按行逐句翻译，适合字幕/台词"""
    lines = [l for l in text.split("\n") if l.strip()]
    results = []
    for i, line in enumerate(lines, 1):
        r = do_translate(line, direction_label, use_term)
        results.append(f"{i}. {r}")
    return "\n".join(results) if results else ""


def load_examples(direction_label):
    return "\n".join(EXAMPLES.get(direction_label, []))


def get_terms_md():
    data = terms.load_terms()
    lines = ["| 原词 | 策略 | 固定译文 |", "|---|---|---|"]
    for t in data:
        strategy = "保留原文" if t.get("strategy") == "keep" else "固定中文"
        target = t.get("keep", "") if t.get("strategy") == "keep" else t.get("zh", "")
        lines.append(f"| {t.get('source','')} | {strategy} | {target} |")
    return "\n".join(lines)


def add_term(source, strategy, target):
    """添加术语"""
    if not source.strip():
        return get_terms_md()
    data = terms.load_terms()
    item = {"source": source.strip(), "strategy": "zh" if "中文" in strategy else "keep", "wrong": []}
    if item["strategy"] == "zh":
        item["zh"] = target.strip() or source.strip()
        item["wrong"] = [source.strip()]
    else:
        item["keep"] = target.strip() or source.strip()
    # 去重
    data = [t for t in data if t.get("source", "").lower() != source.strip().lower()]
    data.append(item)
    with open(TERMS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return get_terms_md()


def get_history_md():
    if not history:
        return "暂无历史记录"
    lines = ["| 方向 | 原文 | 译文 |", "|---|---|---|"]
    for d, src, dst in reversed(history[-20:]):
        lines.append(f"| {d} | {src[:30]} | {dst[:30]} |")
    return "\n".join(lines)


def get_langpack_md():
    """语言包状态表"""
    lines = ["| 语言 | 代码 | 大小 | 状态 |", "|---|---|---|---|"]
    for code in ["ja", "ko", "es", "de", "fr"]:
        name = {"ja": "日语", "ko": "韩语", "es": "西班牙语", "de": "德语", "fr": "法语"}[code]
        status = "已安装 ✓" if is_pack_installed(code) else "未安装"
        size = {"ja": "290MB", "ko": "297MB", "es": "297MB", "de": "297MB", "fr": "297MB"}[code]
        lines.append(f"| {name} | {code} | {size} | {status} |")
    return "\n".join(lines)


def install_pack(code):
    """安装语言包（调用 langpack.py）"""
    import subprocess
    try:
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "langpack.py"), "install", code],
                       check=True, timeout=600)
        return get_langpack_md()
    except Exception as e:
        return get_langpack_md() + f"\n\n安装失败: {e}"


# ============ 朴素工具风 CSS ============
CSS = """
body, .gradio-container, gradio-app {
  background: #ffffff !important;
}
.gradio-container {
  max-width: 880px !important;
  margin: 0 auto !important;
  padding: 18px 16px 40px !important;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif !important;
}
.plain-hdr {
  font-size: 16px;
  font-weight: 600;
  color: #1f2328;
  padding-bottom: 8px;
  border-bottom: 1px solid #e5e7eb;
  margin-bottom: 10px;
}
.gh-card {
  background: #ffffff !important;
  border: 1px solid #e5e7eb !important;
  border-radius: 4px !important;
  padding: 12px 14px !important;
  box-shadow: none !important;
}
[role="tablist"] {
  border-bottom: 1px solid #e5e7eb !important;
  gap: 2px !important;
  margin-bottom: 10px !important;
}
[role="tab"] {
  background: transparent !important;
  border: none !important;
  border-bottom: 2px solid transparent !important;
  border-radius: 0 !important;
  color: #57606a !important;
  font-weight: 400 !important;
  font-size: 13px !important;
  padding: 6px 10px !important;
  box-shadow: none !important;
}
[role="tab"][aria-selected="true"] {
  border-bottom-color: #1f2328 !important;
  font-weight: 600 !important;
  color: #1f2328 !important;
}
.gradio-container textarea, .gradio-container input[type="text"] {
  background: #ffffff !important;
  border: 1px solid #d0d7de !important;
  border-radius: 4px !important;
  color: #1f2328 !important;
  font-size: 13px !important;
}
.gradio-container textarea:focus, .gradio-container input[type="text"]:focus {
  border-color: #0969da !important;
  outline: 2px solid rgba(9,105,218,0.18) !important;
}
.gradio-container button.primary, .gradio-container .gr-button-primary {
  background: #24292f !important;
  border: 1px solid #24292f !important;
  color: #ffffff !important;
  border-radius: 4px !important;
  font-weight: 500 !important;
  font-size: 13px !important;
  box-shadow: none !important;
}
.gradio-container button.primary:hover, .gradio-container .gr-button-primary:hover {
  background: #32383f !important;
}
.gradio-container button {
  border-radius: 4px !important;
  box-shadow: none !important;
  font-size: 13px !important;
}
.gradio-container label, .gradio-container span {
  color: #1f2328;
  font-size: 13px;
}
.gradio-container table {
  border-collapse: collapse !important;
  font-size: 12px !important;
}
.gradio-container th, .gradio-container td {
  border: 1px solid #e5e7eb !important;
  padding: 5px 10px !important;
  color: #1f2328 !important;
  background: #ffffff !important;
}
.gradio-container th { background: #f6f8fa !important; font-weight: 600 !important; }
footer { display: none !important; }
"""

with gr.Blocks(title="本地翻译器") as demo:
    gr.HTML('<div class="plain-hdr">本地翻译器</div>')

    with gr.Tabs():
        # ---- 文本翻译 ----
        with gr.Tab("文本翻译"):
            with gr.Group(elem_classes=["gh-card"]):
                with gr.Row():
                    direction = gr.Dropdown(choices=available_directions(), value="英文 → 中文", label="翻译方向")
                    use_terms = gr.Checkbox(value=True, label="术语保护（Switch/我的世界等）")
                inp = gr.Textbox(label="输入文本", lines=5, placeholder="输入或粘贴要翻译的文本...")
                with gr.Row():
                    btn = gr.Button("翻译", variant="primary")
                    btn_example = gr.Button("填入示例")
                    clear = gr.Button("清空")
                out = gr.Textbox(label="译文", lines=5)
                btn.click(do_translate, inputs=[inp, direction, use_terms], outputs=out)
                btn_example.click(load_examples, inputs=direction, outputs=inp)
                clear.click(lambda: ("", ""), outputs=[inp, out])

        # ---- 批量翻译 ----
        with gr.Tab("批量逐句"):
            with gr.Group(elem_classes=["gh-card"]):
                gr.Markdown("每行一句，逐句翻译，适合字幕台词批量处理")
                with gr.Row():
                    batch_dir = gr.Dropdown(choices=available_directions(), value=available_directions()[0], label="翻译方向")
                    batch_terms = gr.Checkbox(value=True, label="术语保护")
                batch_in = gr.Textbox(label="逐句输入（每行一句）", lines=8)
                batch_btn = gr.Button("批量翻译", variant="primary")
                batch_out = gr.Textbox(label="翻译结果", lines=8)
                batch_btn.click(do_batch, inputs=[batch_in, batch_dir, batch_terms], outputs=batch_out)

        # ---- 文档翻译 ----
        with gr.Tab("文档翻译"):
            with gr.Group(elem_classes=["gh-card"]):
                gr.Markdown("支持 .srt / .docx / .html / .txt / .pdf，保留原有结构")
                with gr.Row():
                    file = gr.File(label="选择文件", file_types=[".srt", ".docx", ".html", ".htm", ".txt", ".pdf"])
                    doc_dir = gr.Dropdown(choices=["英文 → 中文", "中文 → 英文"], value="英文 → 中文", label="方向")
                doc_btn = gr.Button("翻译文件", variant="primary")
                doc_out = gr.File(label="下载译文")

                def do_file(f, d):
                    if f is None:
                        return None
                    import subprocess
                    internal = "en2zh" if "英" in d.split("→")[0] else "zh2en"
                    out_path = f + "_translated" + os.path.splitext(f)[1]
                    try:
                        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "translate_file.py"),
                                        f, "-o", out_path, "--dir", internal], check=True, timeout=1800)
                        return out_path
                    except Exception:
                        return None

                doc_btn.click(do_file, inputs=[file, doc_dir], outputs=doc_out)

        # ---- 术语表 ----
        with gr.Tab("术语表"):
            with gr.Group(elem_classes=["gh-card"]):
                gr.Markdown("预装术语保护表。翻译后自动修正误译（切换器→Switch）。可添加新词。")
                terms_md = gr.Markdown(get_terms_md())
                with gr.Row():
                    t_source = gr.Textbox(label="原词", placeholder="如 Switch")
                    t_strategy = gr.Dropdown(choices=["保留原文", "固定中文"], value="保留原文", label="策略")
                    t_target = gr.Textbox(label="目标形式", placeholder="如 Switch 或 任天堂Switch")
                add_btn = gr.Button("添加术语", variant="primary")
                add_btn.click(add_term, inputs=[t_source, t_strategy, t_target], outputs=terms_md)

        # ---- 历史 ----
        with gr.Tab("翻译历史"):
            with gr.Group(elem_classes=["gh-card"]):
                hist_md = gr.Markdown(get_history_md())
                refresh = gr.Button("刷新历史")
                refresh.click(lambda: get_history_md(), outputs=hist_md)

        # ---- 语言包 ----
        with gr.Tab("语言包"):
            with gr.Group(elem_classes=["gh-card"]):
                gr.Markdown("按需安装语言包，安装后重启程序即可在翻译方向中选择。每个包约 290MB。")
                pack_md = gr.Markdown(get_langpack_md())
                with gr.Row():
                    pack_code = gr.Dropdown(choices=["ko", "es", "de", "fr", "ja"], value="ko", label="选择语言包")
                    pack_btn = gr.Button("安装", variant="primary")
                    pack_refresh = gr.Button("刷新状态")
                pack_btn.click(install_pack, inputs=pack_code, outputs=pack_md)
                pack_refresh.click(lambda: get_langpack_md(), outputs=pack_md)

if __name__ == "__main__":
    print("启动 UI：http://localhost:7860")
    demo.launch(server_name="127.0.0.1", server_port=7860, share=False, css=CSS)
