"""
程序入口
负责实例化应用和启动桌宠
启动时先弹出角色选择界面，选择后再创建桌宠
"""

import sys
import multiprocessing
from utils import setup_dummy_stdout_stderr
setup_dummy_stdout_stderr()

from PySide6.QtWidgets import QApplication
from ui_pet import PetWidget
from ui_character_select import CharacterSelectWindow
import config

# 全局变量来保持对窗口的引用，防止被垃圾回收
app = None
pet_widget = None
select_window = None


def on_character_selected(character_id: str):
    """角色选择完成后的回调"""
    global pet_widget

    # 设置全局角色配置
    config.set_character(character_id)

    # 初始化主窗口（桌宠）
    pet_widget = PetWidget()

    #  全局预热：在此处提前触发 ASR 多进程启动，以便在后台加载数秒（无感）
    # 当用户后续点击语音输入时，模型已经是 "ready" 即可秒开
    from audio_recorder import ASRManager
    ASRManager.get_instance()

    pet_widget.show()
    pet_widget.play_switch_quote()



def main():
    global app, select_window
    app = QApplication(sys.argv)

    # 防止角色选择窗口关闭时应用直接退出（因为此时还没有桌宠窗口）
    app.setQuitOnLastWindowClosed(False)

    # 先弹出角色选择界面
    select_window = CharacterSelectWindow()
    select_window.character_selected.connect(on_character_selected)
    select_window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    # 必须在 Windows 下调用 freeze_support 以支持 multiprocessing
    multiprocessing.freeze_support()
    main()
