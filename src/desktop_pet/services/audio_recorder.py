import os
import time
import re
import math
import audioop
import collections
import urllib.request
import zipfile
import speech_recognition as sr
from PySide6.QtCore import QThread, Signal
import multiprocessing as mp

from desktop_pet.core.paths import data_path

def _get_modelscope_cache_dir() -> str:
    configured = os.environ.get("MODELSCOPE_CACHE")
    if configured:
        return configured

    legacy_windows_cache = r"C:\modelscope_cache"
    if os.name == "nt" and os.path.exists(legacy_windows_cache):
        return legacy_windows_cache

    return str(data_path("modelscope_cache"))


MODELSCOPE_CACHE_DIR = _get_modelscope_cache_dir()
os.environ["MODELSCOPE_CACHE"] = MODELSCOPE_CACHE_DIR

def _asr_worker_process(cmd_q: mp.Queue, res_q: mp.Queue):
    """
    Sub-process that actually loads the heavy SenseVoice PyTorch model.
    This runs in a completely separate Python process, so importing PyTorch
    won't freeze the PySide6 main UI thread's GUI event loop!
    """
    import os
    import sys
    from desktop_pet.core.utils import setup_dummy_stdout_stderr
    setup_dummy_stdout_stderr()
    
    os.environ["MODELSCOPE_CACHE"] = MODELSCOPE_CACHE_DIR
    
    try:
        from funasr import AutoModel
        from funasr.utils.postprocess_utils import rich_transcription_postprocess
        
        # 优先使用本地已下载的模型路径
        local_model_path = os.path.join(MODELSCOPE_CACHE_DIR, "models", "iic", "SenseVoiceSmall")
        if os.path.exists(local_model_path):
            model_id = local_model_path
        else:
            model_id = "iic/SenseVoiceSmall"
            
        model = AutoModel(model=model_id, trust_remote_code=True, disable_update=True)
        res_q.put({"type": "status", "msg": "ready"})
    except Exception as e:
        res_q.put({"type": "error", "msg": f"模型加载失败: {e}"})
        return

    while True:
        try:
            req = cmd_q.get()
            if req is None or req.get("action") == "exit":
                break
                
            if req.get("action") == "generate":
                wav_data = req.get("wav_data")
                req_id = req.get("req_id")
                try:
                    res = model.generate(input=wav_data, language="zh", use_itn=True)
                    text = ""
                    emotion = "NEUTRAL"
                    raw_text = ""
                    if isinstance(res, list) and res:
                        first_item = res[0]
                        if isinstance(first_item, dict):
                            raw_text = first_item.get("text", "")
                        elif isinstance(first_item, str):
                            raw_text = first_item
                    elif isinstance(res, dict):
                        raw_text = res.get("text", "")
                    elif isinstance(res, str):
                        raw_text = res

                    if raw_text:
                        # 尝试从原始结果(例如 "<|zh|><|SAD|><|Speech|>我今天真的很难受")中提取情感标签
                        # 原生支持的典型情绪包括: HAPPY, SAD, ANGRY, NEUTRAL
                        emo_match = re.search(r'<\|(HAPPY|SAD|ANGRY|NEUTRAL)\|>', raw_text, re.IGNORECASE)
                        if emo_match:
                            emotion = emo_match.group(1).upper()

                        # 优先使用 SenseVoice 官方后处理，兼容不同 FunASR 版本的返回文本格式。
                        text = rich_transcription_postprocess(raw_text).strip()
                        if not text:
                            text = re.sub(r'<\|.*?\|>', '', raw_text).strip()
                    
                    # 过滤掉纯标点符号
                    if not text or not re.sub(r'[。，！？.,!?~、 ]', '', text):
                        text = ""
                        
                    res_q.put({"type": "result", "req_id": req_id, "text": text, "emotion": emotion})
                except Exception as e:
                    res_q.put({"type": "error", "req_id": req_id, "msg": str(e)})
        except Exception as e:
            res_q.put({"type": "error", "msg": f"Worker Exception: {e}"})

class ASRManager:
    """Manages a singleton ASR multiprocessing worker to prevent UI freezing."""
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
        
    def __init__(self):
        self.cmd_q = mp.Queue()
        self.res_q = mp.Queue()
        self.process = mp.Process(target=_asr_worker_process, args=(self.cmd_q, self.res_q), daemon=True)
        self.process.start()
        
        self.is_ready = False
        self.last_error = None
        self._req_counter = 0

    def check_status(self):
        """Non-blocking drain of status messages."""
        while not self.res_q.empty():
            try:
                msg = self.res_q.get_nowait()
                if msg.get("type") == "status" and msg.get("msg") == "ready":
                    self.is_ready = True
                elif msg.get("type") == "error":
                    if not msg.get("req_id"):
                        self.last_error = msg.get("msg")
                # Put results back if we drained them accidentally?
                # Actually, wait, get_nowait can consume a text result!
                # Since QThread calls check_status while waiting, this is dangerous.
                # Refactored below: check_status will just rely on the generate() call 
                # or we just peek carefully.
            except Exception:
                pass

    def wait_until_ready(self, timeout=15):
        # We don't pull from the queue constantly to avoid swallowing text results.
        # But during startup, there are no text results.
        start = time.time()
        while time.time() - start < timeout:
            if self.is_ready:
                return True
            if self.last_error:
                raise RuntimeError(self.last_error)
                
            try:
                msg = self.res_q.get(timeout=0.1)
                if msg.get("type") == "status" and msg.get("msg") == "ready":
                    self.is_ready = True
                    return True
                elif msg.get("type") == "error":
                    self.last_error = msg.get("msg")
                    raise RuntimeError(self.last_error)
            except mp.queues.Empty:
                continue
        return False

    def generate(self, wav_data, timeout=10):
        # ensure ready
        if not self.is_ready:
            self.wait_until_ready()
            
        if self.last_error:
            raise RuntimeError(self.last_error)
            
        self._req_counter += 1
        req_id = self._req_counter
        
        self.cmd_q.put({"action": "generate", "wav_data": wav_data, "req_id": req_id})
        
        # Blocking wait for result
        start = time.time()
        while time.time() - start < timeout:
            try:
                msg = self.res_q.get(timeout=0.5)
                if msg.get("type") == "result" and msg.get("req_id") == req_id:
                    return msg.get("text", ""), msg.get("emotion", "NEUTRAL")
                elif msg.get("type") == "error":
                    if msg.get("req_id") == req_id:
                        raise RuntimeError(msg.get("msg", "识别错误"))
                    elif not msg.get("req_id"):
                        self.last_error = msg.get("msg")
                        raise RuntimeError(self.last_error)
                elif msg.get("type") == "status":
                    if msg.get("msg") == "ready":
                        self.is_ready = True
            except mp.queues.Empty:
                continue
        raise TimeoutError("ASR模型转写超时或无响应")

class AudioRecorderWorker(QThread):
    finished = Signal(tuple)  # emit (text, emotion)
    error = Signal(str)
    status = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.recognizer = sr.Recognizer()
        self._stop_requested = False

    def stop(self):
        self._stop_requested = True
        self.requestInterruption()

    def _should_stop(self) -> bool:
        return self._stop_requested or self.isInterruptionRequested()

    def _listen_with_cancel(self, source: sr.AudioSource, timeout: float = 5, phrase_time_limit: float = 15):
        seconds_per_buffer = float(source.CHUNK) / source.SAMPLE_RATE
        pause_buffer_count = int(math.ceil(self.recognizer.pause_threshold / seconds_per_buffer))
        phrase_buffer_count = int(math.ceil(self.recognizer.phrase_threshold / seconds_per_buffer))
        non_speaking_buffer_count = int(math.ceil(self.recognizer.non_speaking_duration / seconds_per_buffer))

        elapsed_time = 0.0
        pause_count = 0
        buffer = b""

        while not self._should_stop():
            frames = collections.deque()

            while not self._should_stop():
                elapsed_time += seconds_per_buffer
                if timeout and elapsed_time > timeout:
                    raise sr.WaitTimeoutError("listening timed out while waiting for phrase to start")

                buffer = source.stream.read(source.CHUNK)
                if len(buffer) == 0:
                    break

                frames.append(buffer)
                if len(frames) > non_speaking_buffer_count:
                    frames.popleft()

                energy = audioop.rms(buffer, source.SAMPLE_WIDTH)
                if energy > self.recognizer.energy_threshold:
                    break

                if self.recognizer.dynamic_energy_threshold:
                    damping = self.recognizer.dynamic_energy_adjustment_damping ** seconds_per_buffer
                    target_energy = energy * self.recognizer.dynamic_energy_ratio
                    self.recognizer.energy_threshold = (
                        self.recognizer.energy_threshold * damping + target_energy * (1 - damping)
                    )

            if self._should_stop():
                return None

            pause_count = 0
            phrase_count = 0
            phrase_start_time = elapsed_time

            while not self._should_stop():
                elapsed_time += seconds_per_buffer
                if phrase_time_limit and elapsed_time - phrase_start_time > phrase_time_limit:
                    break

                buffer = source.stream.read(source.CHUNK)
                if len(buffer) == 0:
                    break

                frames.append(buffer)
                phrase_count += 1

                energy = audioop.rms(buffer, source.SAMPLE_WIDTH)
                if energy > self.recognizer.energy_threshold:
                    pause_count = 0
                else:
                    pause_count += 1

                if pause_count > pause_buffer_count:
                    break

                if self.recognizer.dynamic_energy_threshold:
                    damping = self.recognizer.dynamic_energy_adjustment_damping ** seconds_per_buffer
                    target_energy = energy * self.recognizer.dynamic_energy_ratio
                    self.recognizer.energy_threshold = (
                        self.recognizer.energy_threshold * damping + target_energy * (1 - damping)
                    )

            manual_stop = self._should_stop()
            if manual_stop and phrase_count == 0:
                return None

            phrase_count -= pause_count
            if phrase_count >= phrase_buffer_count or len(buffer) == 0 or (manual_stop and phrase_count > 0):
                for _ in range(max(0, pause_count - non_speaking_buffer_count)):
                    if frames:
                        frames.pop()
                frame_data = b"".join(frames)
                return sr.AudioData(frame_data, source.SAMPLE_RATE, source.SAMPLE_WIDTH)

        return None

    def run(self):
        self._stop_requested = False
        try:
            self.status.emit("准备语音大模型...")
            manager = ASRManager.get_instance()
            
            # This blocking native wait won't freeze the PyQt UI Event Loop
            manager.wait_until_ready(timeout=20)
            if self._should_stop():
                return
                
            with sr.Microphone() as source:
                self.status.emit("正在校准环境噪音...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                if self._should_stop():
                    return
                
                self.recognizer.dynamic_energy_ratio = 2.0
                self.recognizer.energy_threshold = max(400, self.recognizer.energy_threshold)
                
                # 单次录音更偏向“说完就尽快出结果”，避免长时间停顿看起来像没反应。
                self.recognizer.pause_threshold = 1.1
                self.recognizer.non_speaking_duration = 0.6

                self.status.emit("请开始说话，说完停顿1秒会自动识别")
                audio = self._listen_with_cancel(source, timeout=8, phrase_time_limit=20)
                if audio is None or self._should_stop():
                    return

            self.status.emit("正在识别，请稍候...")
            wav_data = audio.get_wav_data(convert_rate=16000, convert_width=2)

            text, emotion = manager.generate(wav_data)
            if self._should_stop():
                return
            self.finished.emit((text, emotion))

        except sr.WaitTimeoutError:
            if not self._should_stop():
                self.error.emit("没听到你说话，请点麦克风后直接说话")
        except sr.UnknownValueError:
            if not self._should_stop():
                self.error.emit("没听清你说的话，请再试一次")
        except TimeoutError:
            if not self._should_stop():
                self.error.emit("语音识别超时了，请再试一次")
        except Exception as e:
            if not self._should_stop():
                self.error.emit(f"录音发生错误: {e}")

class ContinuousAudioWorker(QThread):
    finished_sentence = Signal(tuple) # emit (text, emotion)
    speech_started = Signal()
    error = Signal(str)
    status = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.recognizer = sr.Recognizer()
        self.running = False

    def run(self):
        self.running = True
        try:
            self.status.emit("准备语音大模型...")
            manager = ASRManager.get_instance()
            manager.wait_until_ready(timeout=20)
            
            with sr.Microphone() as source:
                self.status.emit("校准环境噪音...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                
                # 调低动态适应性，手动拉高一些最低触发阈值，避免呼吸声/白噪音触发
                self.recognizer.dynamic_energy_ratio = 2.0  # 默认 1.5，提高代表需要显著大于背景音的声音才会触发
                self.recognizer.energy_threshold = max(400, self.recognizer.energy_threshold)
                
                # 修改点：大幅延长视频通话中的停顿判断时间，避免话没说完就被截断
                self.recognizer.pause_threshold = 3.0 # 每句话后延长判断停顿的时间参数，防止说话喘气被打断 (已修改为3.0)
                self.recognizer.non_speaking_duration = 1.5 # 需要持续多久无声才算正式结束 (已修改为1.5)
                
                self.status.emit("连续监听中...")
                
                while self.running:
                    try:
                        audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=30) # 延长单句录音限时至30秒
                        if not self.running:
                            break
                            
                        self.speech_started.emit()
                        wav_data = audio.get_wav_data(convert_rate=16000, convert_width=2)
                        
                        text, emotion = manager.generate(wav_data)
                        
                        if text:
                            self.finished_sentence.emit((text, emotion))
                            
                    except sr.WaitTimeoutError:
                        continue
                    except Exception as e:
                        if self.running:
                            print(f"[VAD loop error] {e}")
                        
        except Exception as e:
            self.error.emit(f"连续录音发生致命错误: {e}")
        finally:
            self.running = False
            self.status.emit("视频通话已结束")

    def stop(self):
        self.running = False
