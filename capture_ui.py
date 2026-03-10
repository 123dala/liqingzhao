import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

def capture():
    app = QApplication(sys.argv)
    
    # 模拟一些基础配置以防万一
    import config
    if not hasattr(config, 'CHARACTER_ID'): config.CHARACTER_ID = 'liqingzhao'
    if not hasattr(config, 'CHARACTER_NAME'): config.CHARACTER_NAME = '李清照'
    if not hasattr(config, 'API_KEY'): config.API_KEY = ''
    if not hasattr(config, 'BASE_URL'): config.BASE_URL = ''
    if not hasattr(config, 'MODEL_NAME'): config.MODEL_NAME = ''
    
    from ui_feature_dialogs import DivinationDialog, BlindBoxDialog, CustomGreetingDialog
    from ui_chat import ChatDialog, BedtimeReadingDialog
    from ui_character_select import CharacterSelectWindow
    
    base_path = r"c:\liqingzhao"
    
    # 抽取选角界面
    select_win = CharacterSelectWindow()
    select_win.grab().save(os.path.join(base_path, "capture_select.png"))
    
    d1 = DivinationDialog()
    d1.grab().save(os.path.join(base_path, "capture_divination.png"))
    
    d2 = BlindBoxDialog()
    d2.grab().save(os.path.join(base_path, "capture_blindbox.png"))
    
    d3 = CustomGreetingDialog()
    d3.grab().save(os.path.join(base_path, "capture_greeting.png"))
    
    # Bedtime reading capture
    bedtime_poems = [{"title": "一剪梅·红藕香残玉簟秋", "text": "红藕香残玉簟秋。轻解罗裳，独上兰舟。云中谁寄锦书来？雁字回时，月满西楼。花自飘零水自流。一种相思，两处闲愁。此情无计可消除，才下眉头，却上心头。"}]
    from PySide6.QtCore import QObject, Signal
    class MockAudio(QObject):
        playback_finished = Signal()
        def stop(self): pass
        def set_playback_handler(self, cb): pass
        def toggle_play(self, text): pass
    class MockSessionManager:
        def add_message(self, role, msg): pass
    class MockChat:
        def request_tts_stream(self, text, cb, finish_cb): pass
        def add_message(self, role, msg): pass
        session_manager = MockSessionManager()
    b_dialog = BedtimeReadingDialog("李清照", bedtime_poems, MockAudio(), MockChat())
    b_dialog.grab().save(os.path.join(base_path, "capture_bedtime.png"))
    
    c = ChatDialog()
    # 添加一条消息让它看起来生动一点
    c.add_message("assistant", "知否，知否？应是绿肥红瘦。吾乃易安居士李清照，有何心事可与我诉说？")
    c.grab().save(os.path.join(base_path, "capture_chat.png"))
    
    # 获取Loading动画 (调用带有 `_show_loading` 方法的结果展示窗)
    from ui_feature_dialogs import DivinationResultDialog, BlindBoxResultDialog, CustomGreetingResultDialog
    
    # 为了避免立刻发起网络请求导致窗口内容被替换，我们在构造后临时断开或不用管它（因为我们只需要第一帧的动画截图）
    # 显示Loading
    dr = DivinationResultDialog("test")
    dr.grab().save(os.path.join(base_path, "capture_divination_loading.png"))
    
    br = BlindBoxResultDialog("test")
    br.grab().save(os.path.join(base_path, "capture_blindbox_loading.png"))
    
    cr = CustomGreetingResultDialog("test")
    cr.grab().save(os.path.join(base_path, "capture_greeting_loading.png"))
    
    print("UI captures completed.")
    QTimer.singleShot(100, app.quit)
    app.exec()

if __name__ == "__main__":
    capture()
