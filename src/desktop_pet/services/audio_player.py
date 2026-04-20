import os
import json
import base64
import requests
import uuid
import tempfile
import pyaudio
import multiprocessing
from PySide6.QtCore import QObject, Signal, QTimer

from desktop_pet.core import config

def _speak_process(text: str, speaker: str = ""):
    """
    独立进程运行的 TTS 函数。
    调用火山引擎 TTS 服务，流式接收 JSON 并将 PCM 流直接打入扬声器进行秒播。
    """
    if not speaker:
        speaker = config.VOLC_TTS_SPEAKER
    p = None
    stream = None
    try:
        headers = {
            "X-Api-App-Id": config.VOLC_TTS_APPID,
            "X-Api-Access-Key": config.VOLC_TTS_ACCESS_TOKEN,
            "X-Api-Resource-Id": config.VOLC_TTS_CLUSTER,
            "X-Api-Request-Id": str(uuid.uuid4()),
            "Authorization": f"Bearer {config.VOLC_TTS_SECRET_KEY}"
        }
        
        payload = {
            "user": {
                "uid": "liqingzhao_pet_user"
            },
            "req_params": {
                "text": text,
                "speaker": speaker,
                "audio_params": {
                    "format": "pcm",  # 使用 PCM 格式可以真正的“一边下载一边播放”
                    "sample_rate": 24000,
                    "emotion": "storytelling"
                }
            }
        }
        
        # 建立 PyAudio 流媒体输出引擎
        # 24000 Hz, 16-bit PCM, 单声道
        p = pyaudio.PyAudio()
        stream = p.open(format=pyaudio.paInt16,
                        channels=1,
                        rate=24000,
                        output=True)
                        
        response = requests.post(config.VOLC_TTS_URL, headers=headers, json=payload, stream=True)
        
        if response.status_code == 200:
            for line in response.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        if chunk.get("code") == 0 and chunk.get("data"):
                            audio_bytes = base64.b64decode(chunk["data"])
                            # 直接写入音频设备进行发声，没有任何磁盘 IO 和 MP3 解码延迟
                            stream.write(audio_bytes)
                    except json.JSONDecodeError:
                        pass
        else:
            print(f"TTS API Error: {response.status_code} - {response.text}")

    except Exception as e:
        print(f"TTS Process Error: {e}")
    finally:
        # 安全销毁音频流
        if stream is not None:
            try:
                stream.stop_stream()
                stream.close()
            except Exception:
                pass
        if p is not None:
            try:
                p.terminate()
            except Exception:
                pass


class AudioPlayer(QObject):
    """
    Manager class to handle queuing and dispatching audio playback
    """
    playback_started = Signal()
    playback_finished = Signal()

    def __init__(self):
        super().__init__()
        self.workers: set[multiprocessing.Process] = set()
        self.playing_text: str | None = None

        self._check_timer = QTimer(self)
        self._check_timer.timeout.connect(self._check_playback_status)
        self._check_timer.setInterval(200)

    def _check_playback_status(self):
        # We periodically clear dead processes
        alive = {p for p in self.workers if p.is_alive()}
        was_playing = bool(self.workers)
        self.workers = alive

        if was_playing and not self.workers:
            # All workers finished
            self.playback_finished.emit()
            self._check_timer.stop()

    def stop(self):
        """停止所有正在播放的语音进程"""
        for p in self.workers:
            if p.is_alive():
                p.terminate()
        was_playing = bool(self.workers)
        self.workers.clear()
        self.playing_text = None
        
        if was_playing:
            self.playback_finished.emit()
            self._check_timer.stop()
            
    def toggle_play(self, text: str):
        """如果当前正在播放该文本，则停止；否则重新播放新的文本"""
        if not text or not text.strip():
            return
            
        self.workers = {p for p in self.workers if p.is_alive()}
        
        # 如果有正在播放的进程，且文本和当前点击的一样，说明用户想停止
        if self.workers and self.playing_text == text:
            self.stop()
            return
            
        # 否则，停止其他声音，开始播放当前的新声音
        self.stop()
        
        self.playing_text = text
        p = multiprocessing.Process(target=_speak_process, args=(text, config.VOLC_TTS_SPEAKER))
        p.daemon = True
        p.start()
        self.workers.add(p)
        self.playback_started.emit()
        self._check_timer.start()
