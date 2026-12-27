"""
下载本地语音用的模型到 models/（来自 ModelScope，下载后校验 sha256；可重复运行，已有的文件会跳过）

python scripts/download_voice_models.py              两个都下载
python scripts/download_voice_models.py sensevoice   只下载识别（约 230 MB）
python scripts/download_voice_models.py kokoro       只下载合成（约 370 MB）
"""
import hashlib
import os
import sys

import requests

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
API = "https://modelscope.cn/api/v1/models/{}/repo"
SOURCES = {
    "sensevoice": [("pengzhendong/sherpa-onnx-sense-voice-zh-en-ja-ko-yue", ("model.int8.onnx", "tokens.txt")),
                   ("pengzhendong/silero-vad", ("silero_vad.onnx",))],
    "kokoro": [("hexgrad/Kokoro-82M-v1.1-zh", ("config.json", "kokoro-v1_1-zh.pth", "voices/"))],
}
# 主要文件的校验值固定写在这里，声音文件用 ModelScope 给出的校验值
SHA256 = {
    "model.int8.onnx": "c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51",
    "tokens.txt": "f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc",
    "silero_vad.onnx": "2623a2953f6ff3d2c1e61740c6cdb7168133479b267dfef114a4a3cc5bdd788f",
    "config.json": "bc333efa5ce4ceff433c8c8e5d027a1eca0166001e4e4a62bea2d26ff7a46890",
    "kokoro-v1_1-zh.pth": "b1d8410fa44dfb5c15471fd6c4225ea6b4e9ac7fa03c98e8bea47a9928476e2b",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def download(name, repo, wanted):
    r = requests.get(API.format(repo) + "/files", params={"Recursive": "true"}, timeout=30)
    r.raise_for_status()
    files = [f for f in r.json()["Data"]["Files"] if f["Type"] == "blob" and f["Path"].startswith(wanted)]
    print(f"{name}: {repo}，{len(files)} 个文件，{sum(f['Size'] for f in files) / 1e6:.0f} MB")
    for f in files:
        path = os.path.join(MODELS, name, *f["Path"].split("/"))
        expected = SHA256.get(f["Path"], f["Sha256"])
        if os.path.isfile(path) and sha256(path) == expected:
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with requests.get(API.format(repo), params={"FilePath": f["Path"]}, stream=True, timeout=60) as d:
            d.raise_for_status()
            done = 0
            with open(path + ".part", "wb") as out:
                for block in d.iter_content(1 << 20):
                    out.write(block)
                    done += len(block)
                    print(f"\r  {f['Path']} {done * 100 // max(1, f['Size'])}%", end="", flush=True)
        print()
        if sha256(path + ".part") != expected:
            os.remove(path + ".part")
            sys.exit(f"{f['Path']} 校验失败，请重新运行")
        os.replace(path + ".part", path)


if __name__ == "__main__":
    names = sys.argv[1:] or list(SOURCES)
    if unknown := [n for n in names if n not in SOURCES]:
        sys.exit(f"不认识 {unknown}，可选：{', '.join(SOURCES)}")
    for n in names:
        for repo, wanted in SOURCES[n]:
            download(n, repo, wanted)
        print(f"{n}: 完成")
