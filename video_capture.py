import cv2
import numpy as np
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

class VideoCaptureWorker(QThread):
    """
    Sub-thread to handle continuous video capturing from webcam.
    """
    new_frame = Signal(QImage)
    error = Signal(str)

    def __init__(self, camera_index=0, parent=None):
        super().__init__(parent)
        self.camera_index = camera_index
        self.running = False
        self.cap = None

    def run(self):
        self.running = True
        
        import platform
        # 在 Windows 环境下，默认的 MSMF 后端（Media Foundation）经常会偶发 -1072873821 错误
        # 改用更老但非常稳定的 DSHOW (DirectShow) 后端可以解决大多数帧截取失败问题
        if platform.system() == "Windows":
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.camera_index)
            
        if not self.cap.isOpened():
            self.error.emit(f"无法打开摄像头 (Index: {self.camera_index})")
            self.running = False
            return
            
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                self.error.emit("读取摄像头画面失败")
                self.msleep(100) # Wait a bit before retrying or failing
                continue
                
            # Convert OpenCV BGR to RGB
            rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            
            # Create QImage from numpy array
            q_img = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            
            # Emit the image to the main UI thread
            # QImage must be independent before sending across threads to avoid memory corruption
            self.new_frame.emit(q_img.copy())
            
            # Control frame rate (~30 FPS)
            self.msleep(30)
            
        # Clean up camera safely within thread
        if self.cap and self.cap.isOpened():
            self.cap.release()
            
    def stop(self):
        self.running = False
