"""
语言包管理：用户自选下载/安装语言包。

语言包是什么：
  一个 opus-mt 小模型（约290MB），让翻译器支持新的源语言→中文。
  每个包独立下载，不用一次装全部，省空间。

命令：
  python langpack.py list              列出所有可用语言包
  python langpack.py installed         列出已安装的语言包
  python langpack.py install ko        安装韩语包
  python langpack.py install es        安装西班牙语包
  python langpack.py uninstall ko      卸载韩语包
"""
import os
import sys
import json
import subprocess

BASE = os.path.join(os.path.dirname(__file__), "..")
MODELS_DIR = os.path.join(BASE, "models")
REGISTRY = os.path.join(BASE, "data", "langpacks.json")

# 语言包注册表：语言码 -> {模型, 名称, 目标语言}
PACKAGES = {
    "ja": {"model": "Helsinki-NLP/opus-mt-ja-en", "name": "日语", "target": "zh", "size_mb": 290},
    "ko": {"model": "Helsinki-NLP/opus-mt-ko-en", "name": "韩语", "target": "zh", "size_mb": 297},
    "es": {"model": "Helsinki-NLP/opus-mt-es-en", "name": "西班牙语", "target": "zh", "size_mb": 297},
    "de": {"model": "Helsinki-NLP/opus-mt-de-en", "name": "德语", "target": "zh", "size_mb": 297},
    "fr": {"model": "Helsinki-NLP/opus-mt-fr-en", "name": "法语", "target": "zh", "size_mb": 297},
}

# 模型下载所需文件
MODEL_FILES = ["pytorch_model.bin", "config.json", "source.spm", "target.spm",
               "vocab.json", "tokenizer_config.json", "generation_config.json"]


def model_dir(code):
    return os.path.join(MODELS_DIR, f"opus-mt-{code}-en")


def is_installed(code):
    d = model_dir(code)
    return os.path.exists(os.path.join(d, "pytorch_model.bin"))


def cmd_list():
    print("可用语言包（按需安装，每个约290MB）：")
    print(f"{'代码':<6}{'语言':<10}{'大小':<10}{'状态'}")
    for code, info in PACKAGES.items():
        status = "已安装 ✓" if is_installed(code) else "未安装"
        print(f"{code:<6}{info['name']:<10}{str(info['size_mb'])+'MB':<10}{status}")


def cmd_installed():
    installed = [c for c in PACKAGES if is_installed(c)]
    print("已安装:", ", ".join(installed) if installed else "无")


def cmd_install(code):
    if code not in PACKAGES:
        print(f"未知语言包: {code}。可用: {list(PACKAGES)}")
        return
    if is_installed(code):
        print(f"{PACKAGES[code]['name']} 包已安装")
        return
    info = PACKAGES[code]
    dst = model_dir(code)
    os.makedirs(dst, exist_ok=True)
    base = f"https://hf-mirror.com/{info['model']}/resolve/main"
    print(f"安装 {info['name']} 包（约{info['size_mb']}MB）到 {dst}")
    for f in MODEL_FILES:
        target = os.path.join(dst, f)
        if os.path.exists(target) and os.path.getsize(target) > 1000:
            print(f"  跳过 {f}")
            continue
        print(f"  下载 {f}...", flush=True)
        r = subprocess.run(["curl", "-sL", "--retry", "3", f"{base}/{f}", "-o", target])
        if r.returncode != 0:
            print(f"  失败: {f}")
            return
    print(f"✓ {info['name']} 包安装完成。重启 UI 后生效。")


def cmd_uninstall(code):
    if code not in PACKAGES:
        print(f"未知语言包: {code}")
        return
    d = model_dir(code)
    if os.path.exists(d):
        import shutil
        shutil.rmtree(d)
        print(f"已卸载 {PACKAGES[code]['name']} 包")
    else:
        print("未安装")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        cmd_list()
    else:
        cmd = sys.argv[1]
        if cmd == "list":
            cmd_list()
        elif cmd == "installed":
            cmd_installed()
        elif cmd == "install" and len(sys.argv) > 2:
            cmd_install(sys.argv[2])
        elif cmd == "uninstall" and len(sys.argv) > 2:
            cmd_uninstall(sys.argv[2])
        else:
            print(__doc__)
