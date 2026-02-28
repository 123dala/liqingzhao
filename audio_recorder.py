import os
import time
import re
import urllib.request
import zipfile
import speech_recognition as sr
from PySide6.QtCore import QThread, Signal
import multiprocessing as mp

# Fix for funasr failing to load BPE models from paths with Chinese characters
os.environ["MODELSCOPE_CACHE"] = r"C:\modelscope_cache"

def _asr_worker_process(cmd_q: mp.Queue, res_q: mp.Queue):
    """
    Sub-process that actually loads the heavy SenseVoice PyTorch model.
    This runs in a completely separate Python process, so importing PyTorch
    won't freeze the PySide6 main UI thread's GUI event loop!
    """
    import os
    import sys
    from utils import setup_dummy_stdout_stderr
    setup_dummy_stdout_stderr()
    
    os.environ["MODELSCOPE_CACHE"] = r"C:\modelscope_cache"
    
    try:
        from funasr import AutoModel
        
        # 优先使用本地已下载的模型路径
        local_model_path = r"C:\modelscope_cache\models\iic\SenseVoiceSmall"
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
                    if res and isinstance(res, list) and len(res) > 0:
                        raw_text = res[0].get("text", "")
                        
                        # 尝试从原始结果(例如 "<|zh|><|SAD|><|Speech|>我今天真的很难受")中提取情感标签
                        # 原生支持的典型情绪包括: HAPPY, SAD, ANGRY, NEUTRAL
                        emo_match = re.search(r'<\|(HAPPY|SAD|ANGRY|NEUTRAL)\|>', raw_text, re.IGNORECASE)
                        if emo_match:
                            emotion = emo_match.group(1).upper()
                            
                        # 去除诸如 <|zh|><|NEUTRAL|><|Speech|> 等标签以获得纯净文本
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

    def run(self):
        try:
            self.status.emit("准备语音大模型...")
            manager = ASRManager.get_instance()
            
            # This blocking native wait won't freeze the PyQt UI Event Loop
            manager.wait_until_ready(timeout=20)
                
            with sr.Microphone() as source:
                self.status.emit("正在校准环境噪音...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                
                self.recognizer.dynamic_energy_ratio = 2.0
                self.recognizer.energy_threshold = max(400, self.recognizer.energy_threshold)
                
                # 增加停顿和无声的判断时间，防止说话稍微停顿就被截断
                self.recognizer.pause_threshold = 2.0
                self.recognizer.non_speaking_duration = 1.0
                
                self.status.emit("聆听中，请说话...")
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=15)
                
            self.status.emit("正在识别...")
            wav_data = audio.get_wav_data(convert_rate=16000, convert_width=2)
            
            text, emotion = manager.generate(wav_data)
            self.finished.emit((text, emotion))
            
        except sr.WaitTimeoutError:
            self.error.emit("未检测到声音，录音超时。")
        except sr.UnknownValueError:
            self.error.emit("无法理解您说的话，请重试。")
        except Exception as e:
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
                
                self.recognizer.pause_threshold = 1.2 # 每句话后延长判断停顿的时间参数，防止说话喘气被打断
                self.recognizer.non_speaking_duration = 0.6 # 需要持续多久无声才算正式结束
                
                self.status.emit("连续监听中...")
                
                while self.running:
                    try:
                        audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=10)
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
