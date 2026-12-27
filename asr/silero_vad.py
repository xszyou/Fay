"""
Silero 人声检测：判断一段声音里是不是有人在说话，用来断句。比按音量判断更不容易被噪音触发，也不会把一句话拆开。
"""
import os

import numpy as np

MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "sensevoice", "silero_vad.onnx")
SAMPLE_RATE = 16000
WINDOW = 512  # 模型每次固定处理 512 个采样点


class SileroVad:
    """每路麦克风用一个实例"""

    def __init__(self):
        if not os.path.isfile(MODEL):
            raise FileNotFoundError(f"缺少模型 {MODEL}，请先运行 python scripts/download_voice_models.py sensevoice")
        import sherpa_onnx  # 惰性导入：只有选用 sensevoice_local 时才需要
        config = sherpa_onnx.VadModelConfig()
        config.silero_vad.model = MODEL
        config.silero_vad.threshold = 0.5
        config.silero_vad.min_speech_duration = 0.1
        config.silero_vad.min_silence_duration = 0.1  # 停顿多久算说完由 Recorder 决定
        config.sample_rate = SAMPLE_RATE
        self.__vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)
        self.__rest = np.zeros(0, np.float32)
        self.__used = False

    def is_speech(self, samples):
        """samples：接着上一次的 16kHz 单声道 int16 声音；返回此刻是否有人在说话"""
        self.__used = True
        self.__rest = np.concatenate([self.__rest, samples.astype(np.float32) / 32768])
        while len(self.__rest) >= WINDOW:
            self.__vad.accept_waveform(self.__rest[:WINDOW])
            self.__rest = self.__rest[WINDOW:]
        while not self.__vad.empty():  # 这里只需要判断，不需要它切好的声音
            self.__vad.pop()
        return self.__vad.is_speech_detected()

    def reset(self):
        """声音中断过（例如数字人说话时不拾音），从头开始判断"""
        if self.__used:
            self.__vad.reset()
            self.__rest = np.zeros(0, np.float32)
            self.__used = False
