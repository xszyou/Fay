"""
Kokoro 本地语音合成（Kokoro-82M-v1.1-zh）：直接在 Fay 进程里合成，不联网、不需要 key。有 NVIDIA 显卡时自动使用显卡。
使用方法见 README.md 的“本地语音”。
"""
import os
import re
import threading
import uuid
import wave

import numpy as np

from utils import config_util as cfg
from utils import util

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "kokoro")
REPO_ID = "hexgrad/Kokoro-82M-v1.1-zh"
SAMPLE_RATE = 24000
DEFAULT_VOICE = "zf_083"
LOUDNESS = 0.1  # 模型原始音量偏小，统一到与其他 tts 相近的音量


DIGITS = dict(zip("0123456789", "零幺二三四五六七八九"))
PHONE = re.compile(r"(?<![\d.])(?:(1[3-9]\d)(\d{4})(\d{4})|(0\d{2,3}|[48]00)-(\d{3,4})-?(\d{4}))(?![\d.])")
LONG_NUMBER = re.compile(r"(?<![\d.])\d{8,}(?![\d.]|\s*[十百千万亿元块人个美])")
CLOCK = re.compile(r"(?<![\d:])([01]?\d|2[0-4]):([0-5]\d)(?![\d:])")


def readable(text):
    """模型自己会把电话号码读成“一百三十八亿……”，这里把电话、单号改成逐个数字读，15:30 改成 15点30分"""
    def digits(s):
        return "".join(DIGITS[c] for c in s)
    text = PHONE.sub(lambda m: "，".join(digits(g) for g in m.groups() if g), text)
    text = LONG_NUMBER.sub(lambda m: digits(m[0]), text)
    return CLOCK.sub(lambda m: f"{int(m[1])}点" + ("" if m[2] == "00" else f"{m[2]}分" if m[2][0] != "0" else f"零{int(m[2])}分"), text)


def get_voice_list():
    """已下载的声音：zf_ 女声、zm_ 男声，其余为英文声音"""
    try:
        names = sorted(f[:-3] for f in os.listdir(os.path.join(MODEL_DIR, "voices")) if f.endswith(".pt"))
    except OSError:
        return []
    kinds = {"zf": "女声", "zm": "男声"}
    names.sort(key=lambda n: (list(kinds).index(n[:2]) if n[:2] in kinds else len(kinds), n))
    return [{"id": n, "name": f"{kinds.get(n[:2], '英文')} {n}"} for n in names]


class Speech:
    def __init__(self):
        self.__pipeline = None
        self.__lock = threading.Lock()  # 模型一次只能合成一句

    def __load(self):
        if self.__pipeline is not None:
            return
        model_file = os.path.join(MODEL_DIR, "kokoro-v1_1-zh.pth")
        if not os.path.isfile(model_file):
            raise FileNotFoundError(f"缺少模型 {MODEL_DIR}，请先运行 python scripts/download_voice_models.py kokoro")
        # 惰性导入：只有选用本模式时才需要
        import torch
        from kokoro import KModel, KPipeline
        from misaki.espeak import EspeakG2P
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        model = KModel(repo_id=REPO_ID, config=os.path.join(MODEL_DIR, "config.json"), model=model_file).to(self.device).eval()
        english = EspeakG2P("en-us")  # 中文句子里夹的英文
        self.__pipeline = KPipeline(lang_code="z", repo_id=REPO_ID, model=model, en_callable=lambda word: english(word)[0])

    def connect(self):
        try:
            with self.__lock:
                self.__load()
                self.__synthesize("你好。", self.__get_voice())  # 第一次合成较慢，提前做掉
            util.log(1, f"Kokoro 本地语音已就绪（{'显卡' if self.device == 'cuda' else 'CPU，速度较慢'}）")
        except Exception as e:
            util.log(1, f"[x] Kokoro 本地语音加载失败: {e}" + ("（请先运行 pip install -r requirements-local-voice.txt）" if isinstance(e, ImportError) else ""))

    def close(self):
        pass

    def __get_voice(self):
        name = str(cfg.config["attribute"].get("voice") or "").strip()
        path = os.path.join(MODEL_DIR, "voices", f"{os.path.basename(name)}.pt")
        # 从别的 tts 切换过来时，配置里还是那边的声音名
        return path if name and os.path.isfile(path) else os.path.join(MODEL_DIR, "voices", f"{DEFAULT_VOICE}.pt")

    def __get_speed(self):
        try:
            return min(2.0, max(0.5, float(cfg.kokoro_speed or 1.0)))
        except ValueError:
            return 1.0

    def __synthesize(self, text, voice):
        import torch
        with torch.no_grad():
            parts = [r.audio.cpu().numpy() for r in self.__pipeline(text, voice=voice, speed=self.__get_speed()) if r.audio is not None]
        return np.concatenate(parts) if parts else np.zeros(0, np.float32)

    def to_sample(self, text, style):
        if not any(c.isalnum() for c in text):  # 只有标点，没有可读的内容
            return None
        try:
            with self.__lock:
                self.__load()
                samples = self.__synthesize(readable(text), self.__get_voice())
            loud = np.flatnonzero(np.abs(samples) > 0.01)
            if len(loud) == 0:
                return None
            # 去掉首尾多余的静音，让句子之间更连贯
            samples = samples[max(0, loud[0] - int(0.06 * SAMPLE_RATE)):loud[-1] + int(0.18 * SAMPLE_RATE)]
            samples = samples * min(LOUDNESS / np.sqrt(np.mean(samples ** 2)), 0.95 / np.abs(samples).max())
            file_url = f"./samples/sample-{uuid.uuid4().hex}.wav"
            with wave.open(file_url, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes((samples * 32767).astype("<i2").tobytes())
            return file_url
        except Exception as e:
            util.log(1, "[x] 语音转换失败！")
            util.log(1, "[x] 原因: " + str(e))
            return None
