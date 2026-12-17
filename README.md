# 本地翻译器 Local Translator

完全离线的本地翻译工具。原生 transformers 推理，支持术语保护、字幕/文档/网页翻译、多语言包按需安装。

## 特点

- **完全离线**：所有模型在本地，不联网、数据不出本机
- **术语保护**：预装专有名词表（Switch、Python、我的世界等），自动修正误译，可自定义增删
- **多格式**：字幕(.srt) / Word(.docx) / 网页(.html) / 文本(.txt) / PDF，只翻文字保留结构
- **多语言包**：核心支持英↔中，日语/韩语/西语/德语等按需安装
- **美观 UI**：Gradio 毛玻璃界面，浏览器访问

## 快速开始

### 1. 安装依赖
```bash
python -m venv venv
venv\Scripts\pip install -r requirements.txt
```
（国内建议加 `-i https://pypi.tuna.tsinghua.edu.cn/simple`）

### 2. 启动界面
```bash
venv\Scripts\python scripts/app.py
```
浏览器打开 http://localhost:7860

## 语言包

核心包已含英↔中。其他语言按需安装：

```bash
venv\Scripts\python scripts/langpack.py list        # 查看可用包
venv\Scripts\python scripts/langpack.py install ko  # 安装韩语包
```

或在 Web UI 的「语言包」标签页点击安装。

每个语言包约 290MB，安装后重启生效。语言包下载地址见 Releases 页面。

| 语言 | 代码 | 方向 |
|---|---|---|
| 日语 | ja | 日→中 |
| 韩语 | ko | 韩→中 |
| 西班牙语 | es | 西→中 |
| 德语 | de | 德→中 |
| 法语 | fr | 法→中 |

## 翻译方向

- 英文 → 中文（核心）
- 中文 → 英文（核心）
- 日文 → 中文（动漫字幕，中转）
- 韩文/西语/德语/法语 → 中文（需装对应语言包）

小语种走中转：源语言 → 英文 → 中文。

## 术语保护

编辑 `data/terms.json`：
```json
{"source":"Switch","strategy":"keep","keep":"Switch","wrong":["切换器","开关"],"note":"任天堂游戏机"}
```
- `strategy=keep`：保留原文
- `strategy=zh`：固定中文译法
- `wrong`：常见误译，翻译后自动替换回正确形式

## 为什么不用量化模型

实测 CTranslate2 量化会破坏 Marian 模型的 EOS 机制，导致翻译无限复读。本项目使用原生 transformers + FP16 权重，保证质量。

## 许可

模型权重来自 Helsinki-NLP (opus-mt) / Facebook (NLLB)，遵循各自许可。代码 MIT。
