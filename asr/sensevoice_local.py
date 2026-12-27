"""
SenseVoice 本地识别：直接在 Fay 进程里用 CPU 识别，不需要另外启动 asr 服务。
使用方法见 README.md 的“本地语音”。
"""
import os
import threading
import wave

import numpy as np

from core import wsa_server
from utils import config_util as cfg
from utils import util

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "sensevoice")
LANGUAGES = ("auto", "zh", "en", "yue", "ja", "ko")
SHORT_ANSWERS = "好对是行有要不停"  # 单个字里只有这些当作有效回答
NOISE_WORDS = ("i", "the", "yeah")

_lock = threading.Lock()
_recognizer = None


def _get_recognizer():
    global _recognizer
    with _lock:
        if _recognizer is None:
            model = os.path.join(MODEL_DIR, "model.int8.onnx")
            tokens = os.path.join(MODEL_DIR, "tokens.txt")
            if not (os.path.isfile(model) and os.path.isfile(tokens)):
                raise FileNotFoundError(f"缺少模型 {MODEL_DIR}，请先运行 python scripts/download_voice_models.py sensevoice")
            import sherpa_onnx  # 惰性导入：只有选用本模式时才需要
            language = (cfg.sensevoice_language or "zh").strip().lower()
            if language not in LANGUAGES:
                util.log(1, f"[!] sensevoice_language 不支持 {language}，已改用 zh")
                language = "zh"
            _recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
                model=model, tokens=tokens, language=language, use_itn=True,
                num_threads=min(4, max(1, (os.cpu_count() or 2) // 2)))
        return _recognizer


def _is_noise(text):
    """没有人说话时，模型会把杂音写成“我。”“嗯。”“The.”之类"""
    core = "".join(c for c in text.lower() if c.isalnum())
    return core in NOISE_WORDS or (len(core) <= 1 and (not core or core not in SHORT_ANSWERS))


def recognize(wav_path):
    """识别单声道 16 位 wav 文件，返回带标点的文字；只有杂音时返回空字符串"""
    with wave.open(wav_path, "rb") as wf:
        sample_rate = wf.getframerate()
        samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if len(samples) == 0:
        return ""
    recognizer = _get_recognizer()
    stream = recognizer.create_stream()
    stream.accept_waveform(sample_rate, samples)
    recognizer.decode_stream(stream)
    text = stream.result.text.strip()
    return "" if _is_noise(text) else text


def start():
    """启动时预加载，避免第一句话等待模型载入"""
    try:
        _get_recognizer()
        util.log(1, "SenseVoice 本地识别已就绪")
    except Exception as e:
        util.log(1, f"[x] SenseVoice 本地识别加载失败: {e}" + ("（请先运行 pip install -r requirements-local-voice.txt）" if isinstance(e, ImportError) else ""))


class SenseVoiceLocal:
    """与 FunASR 类的用法相同，由 Recorder 调用"""

    def __init__(self, username):
        self.username = username
        self.started = True
        self.done = False
        self.finalResults = ""

    def start(self):
        self.done = False
        self.finalResults = ""

    def send(self, buf):
        pass

    def end(self):
        pass

    def send_url(self, url):
        try:
            self.finalResults = recognize(url)
            if self.finalResults:
                self.__notify(self.finalResults)
        except Exception as e:
            util.printInfo(1, self.username, f"[x] SenseVoice 识别失败: {e}")
        finally:
            self.done = True
            try:
                os.remove(url)
            except OSError:
                pass

    def __notify(self, text):
        if wsa_server.get_web_instance().is_connected(self.username):
            wsa_server.get_web_instance().add_cmd({"panelMsg": text, "Username": self.username})
        if wsa_server.get_instance().is_connected(self.username):
            content = {'Topic': 'human', 'Data': {'Key': 'log', 'Value': text}, 'Username': self.username}
            wsa_server.get_instance().add_cmd(content)
