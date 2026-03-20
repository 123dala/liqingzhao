"""
聊天对话框 UI 类（经重构）
作为 Main Controller，组装子组件与业务 Manager。
"""

import os
import json
import sys
from typing import List, Optional

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QDialog, QFrame, QGroupBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QTabWidget, QVBoxLayout, QWidget, QFileDialog, QGraphicsDropShadowEffect,
    QCheckBox, QDialogButtonBox, QLineEdit
)

import config
from api_models import ModelAPI
from ui_feature_dialogs import (
    DivinationDialog, BlindBoxDialog, CustomGreetingDialog,
    DivinationResultDialog, BlindBoxResultDialog, CustomGreetingResultDialog,
)
from audio_player import AudioPlayer
from audio_recorder import AudioRecorderWorker, ContinuousAudioWorker
from video_capture import VideoCaptureWorker

from components import ChatBubbleItem, SidebarWidget, InputBarWidget, VideoChatWidget
from session_manager import SessionManager




class BedtimeReadingDialog(QDialog):
    """睡前伴读展示弹窗"""
    def __init__(self, char_name: str, poems: List[dict], audio_player: 'AudioPlayer', chat_dialog: 'ChatDialog', parent=None):
        super().__init__(parent)
        self.char_name = char_name
        self.poems = poems
        self.current_idx = 0
        self.audio_player = audio_player
        self.chat_dialog = chat_dialog
        self._drag_pos = None

        self.setWindowTitle(f"🌙 {char_name} 的睡前伴读")
        self.setFixedSize(600, 520)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 主背景容器
        bg_frame = QFrame(self)
        bg_frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a2e;
                border-radius: 15px;
                border: 1px solid #30475e;
            }
        """)
        bg_layout = QHBoxLayout(bg_frame)
        bg_layout.setContentsMargins(15, 15, 15, 15)
        bg_layout.setSpacing(15)
        
        # 阴影效果
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 150))
        shadow.setOffset(0, 5)
        bg_frame.setGraphicsEffect(shadow)
        
        # 左侧列表区
        left_layout = QVBoxLayout()
        list_title = QLabel("📜 播放列表")
        list_title.setStyleSheet("color: #e8e8e8; font-size: 14px; font-weight: bold; margin-bottom: 5px;")
        left_layout.addWidget(list_title)
        
        self.poem_list = QListWidget()
        self.poem_list.setFixedWidth(160)
        self.poem_list.setStyleSheet("""
            QListWidget {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid #30475e;
                border-radius: 8px;
                outline: none;
                color: #ccc;
                font-family: 'Microsoft YaHei UI';
                font-size: 13px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 10px 8px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }
            QListWidget::item:hover {
                background: rgba(255, 255, 255, 0.1);
                border-radius: 4px;
            }
            QListWidget::item:selected {
                background: #5c888b;
                color: white;
                font-weight: bold;
                border-radius: 4px;
            }
        """)
        for p in self.poems:
            self.poem_list.addItem(p.get("title", "未命名诗词"))
        self.poem_list.setCurrentRow(0)
        self.poem_list.itemClicked.connect(self._on_list_item_clicked)
        left_layout.addWidget(self.poem_list)
        bg_layout.addLayout(left_layout)
        
        # 右侧内容区
        right_layout = QVBoxLayout()
        
        title_layout = QHBoxLayout()
        title = QLabel(f"🌙 伴读：{char_name}")
        title.setStyleSheet("color: #e8e8e8; font-size: 16px; font-weight: bold; font-family: 'Kaiti', '楷体', serif;")
        
        # 自动播放下一首 Checkbox
        self.auto_play_cb = QCheckBox("下一首")
        self.auto_play_cb.setStyleSheet("""
            QCheckBox { color: #888; font-size: 13px; font-family: 'Microsoft YaHei UI'; padding-right: 10px; }
            QCheckBox::indicator { width: 14px; height: 14px; }
            QCheckBox::indicator:unchecked { border: 1px solid #555; background: #2a2a3e; border-radius: 3px; }
            QCheckBox::indicator:checked { border: 1px solid #5c888b; background: #5c888b; border-radius: 3px; }
        """)
        self.auto_play_cb.setChecked(False)

        close_btn = QPushButton("×")
        close_btn.setFixedSize(24, 24)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet("""
            QPushButton { background: transparent; color: #888; font-size: 18px; border: none; }
            QPushButton:hover { color: #fff; }
        """)
        close_btn.clicked.connect(self.reject)
        
        title_layout.addWidget(title)
        title_layout.addStretch()
        title_layout.addWidget(self.auto_play_cb)
        title_layout.addWidget(close_btn)
        right_layout.addLayout(title_layout)
        
        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #30475e; max-height: 1px; margin: 5px 0;")
        right_layout.addWidget(line)
        
        # 诗词内容
        self.poem_label = QLabel()
        self.poem_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.poem_label.setWordWrap(True)
        # 使用楷体，加大字号，增加行高感
        self.poem_label.setStyleSheet("""
            QLabel {
                color: #e5e5e5;
                font-size: 18px;
                font-family: 'Kaiti', '楷体', 'STKaiti', serif;
                line-height: 1.5;
                padding: 10px;
            }
        """)
        right_layout.addWidget(self.poem_label, 1) # 占据大部分空间
        bg_layout.addLayout(right_layout, 1) # 右侧占用更多空间
        
        main_layout.addWidget(bg_frame)
        
        # 音频结束后自动播放下一首的信号槽连接
        self.audio_player.playback_finished.connect(self._on_playback_finished)
        
        # 开始朗读第一首
        self._play_current()

    def _on_list_item_clicked(self, item):
        idx = self.poem_list.row(item)
        if idx != self.current_idx:
            self.current_idx = idx
            self._play_current()

    def _play_current(self):
        poem = self.poems[self.current_idx]
        poem_text = poem.get("text", "")
        title_str = poem.get("title", "未命名诗词")
        interpretation = poem.get("interpretation", "")
        
        # 优雅排版：标题 + 作者 + 诗词正文 + 解读
        interp_html = ""
        if interpretation:
            interp_html = f"<br><br><hr style='border: none; border-top: 1px solid #30475e; margin: 8px 20px;'><span style='font-size: 12px; color: #8a8a8a; line-height: 1.6; font-family: Microsoft YaHei UI, sans-serif;'>📖 {interpretation}</span>"
        
        formatted_text = f"<div style='text-align: center;'><span style='font-size: 24px; font-weight: bold; color: #f0e6d2;'>{title_str}</span><br><br><span style='font-size: 15px; color: #a29b8c;'>— {self.char_name} —</span><br><br><br><span style='font-size: 20px; color: #e5e5e5; line-height: 1.8;'>{poem_text.replace(chr(10), '<br>')}</span>{interp_html}</div>"
        
        self.poem_label.setText(formatted_text)
        
        # 确保列表中的选中状态同步（如果是自动跳到下一首的时候）
        self.poem_list.setCurrentRow(self.current_idx)
        
        self.audio_player.toggle_play(f"{title_str}。{poem_text}")
        
        self.chat_dialog.add_message("assistant", f"【睡前伴读 - {title_str}】\n{poem_text}")
        self.chat_dialog.session_manager.add_message("assistant", f"【睡前伴读 - {title_str}】\n{poem_text}")

    def _on_playback_finished(self):
        # 只有在弹窗可见，且开启了自动播放的情况下才继续
        if self.isVisible() and self.auto_play_cb.isChecked():
            self.current_idx = (self.current_idx + 1) % len(self.poems)
            self._play_current()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        event.accept()
        
    def reject(self):
        # 关闭弹窗时停止播放并断开信号，防止内存泄漏和幽灵播放
        self.audio_player.stop()
        try:
            self.audio_player.playback_finished.disconnect(self._on_playback_finished)
        except RuntimeError:
            pass
        super().reject()




class ChatDialog(QWidget):
    """聊天对话框主控枢纽"""
    
    closed = Signal()
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(getattr(config, "CHAT_TITLE", "与李清照煮茶论道"))
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        if sys.platform == "darwin":
            window_flags = (
                Qt.WindowType.FramelessWindowHint
                | Qt.WindowType.Window
                | Qt.WindowType.WindowStaysOnTopHint
            )
        else:
            window_flags = (
                Qt.WindowType.FramelessWindowHint
                | Qt.WindowType.Tool
                | Qt.WindowType.WindowStaysOnTopHint
            )
        self.setWindowFlags(window_flags)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setFixedSize(*config.CHAT_WINDOW_SIZE)

        self._dragging_window = False
        self._drag_offset = QPoint(0, 0)
        self.last_assistant_text: str = ""

        # --- 业务后端组件 ---
        self.session_manager = SessionManager(character_id=getattr(config, "CHARACTER_ID", ""))
        self.api = ModelAPI(config.API_KEY, config.BASE_URL, config.MODEL_NAME)
        self.audio_player = AudioPlayer()
        self.audio_recorder: Optional[AudioRecorderWorker] = None
        self._stopping_audio_recorders: List[AudioRecorderWorker] = []
        self.is_recording = False
        
        self.video_worker: Optional[VideoCaptureWorker] = None
        self.continuous_audio_worker: Optional[ContinuousAudioWorker] = None
        self._latest_vision_frame = None
        self.is_video_chat_active = False

        self._last_message_role: Optional[str] = None
        self.image_paths: List[str] = []

        self.init_ui()
        self._refresh_session_list()
        
        # 加载最新的会话（如果有）
        sessions = self.session_manager.get_all_sessions()
        if sessions:
            self._load_session(sessions[0])

    def init_ui(self) -> None:
        """初始化 UI，装配四大区域：侧边栏、顶栏、聊天列表、输入栏"""
        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 全局 Wrapper，用于整体阴影
        self.wrapper = QFrame(self)
        self.wrapper.setStyleSheet("QFrame { background-color: transparent; border-radius: 12px; }")
        wrapper_layout = QHBoxLayout(self.wrapper)
        wrapper_layout.setContentsMargins(0, 0, 0, 0)
        wrapper_layout.setSpacing(0)

        # 1. 侧边栏
        self.sidebar = SidebarWidget(self)
        self.sidebar.new_chat_requested.connect(self._on_new_chat)
        self.sidebar.session_selected.connect(self._on_session_selected)
        self.sidebar.session_deleted.connect(self._on_session_deleted)
        wrapper_layout.addWidget(self.sidebar)

        # 2. 主区 Frame
        self.main_frame = QFrame(self.wrapper)
        self.main_frame.setStyleSheet("""
            QFrame { background-color: #F8F4ED; border-top-right-radius: 12px; border-bottom-right-radius: 12px; }
        """)
        wrapper_layout.addWidget(self.main_frame, 1)

        # 挂载阴影
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 70))
        self.wrapper.setGraphicsEffect(shadow)
        root_layout.addWidget(self.wrapper)

        content_layout = QVBoxLayout(self.main_frame)
        content_layout.setContentsMargins(0, 0, 0, 12)
        content_layout.setSpacing(10)

        # --- 第一部分：顶部功能区 ---
        self.top_area = QFrame()
        self.top_area.setFixedHeight(50)
        self.top_area.setStyleSheet("background-color: transparent;")
        
        top_layout = QHBoxLayout(self.top_area)
        top_layout.setContentsMargins(16, 0, 10, 0)
        top_layout.setSpacing(10)

        self.avatar_label = QLabel()
        self.avatar_label.setFixedSize(36, 36)
        self.avatar_label.setStyleSheet(f"QLabel {{ background-color: {config.AVATAR_BG}; border-radius: 18px; color: rgba(255, 255, 255, 235); font-size: 16px; font-weight: 600; }}")
        self._load_avatar_image()
        top_layout.addWidget(self.avatar_label)

        name_label = QLabel(getattr(config, "CHARACTER_NAME", "李清照"))
        name_label.setStyleSheet(f"QLabel {{ color: {config.NAME_COLOR}; font-size: 16px; font-weight: bold; font-family: 'Microsoft YaHei UI'; }}")
        top_layout.addWidget(name_label)
        top_layout.addStretch(1)

        self.settings_btn = QPushButton("⚙️ 设置")
        self.settings_btn.setFixedSize(60, 24)
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.setStyleSheet("""
            QPushButton { background-color: transparent; color: #888; border: 1px solid rgba(0,0,0,30); border-radius: 12px; font-size: 12px; } 
            QPushButton:hover { background-color: rgba(0,0,0,10); border: 1px solid rgba(0,0,0,50); }
        """)
        self.settings_btn.clicked.connect(self.open_settings)
        top_layout.addWidget(self.settings_btn)

        self.close_btn = QPushButton("×")
        self.close_btn.setFixedSize(30, 30)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setStyleSheet("QPushButton { background: transparent; color: #888; font-size: 20px; border-radius: 15px; } QPushButton:hover { background-color: rgba(0, 0, 0, 20); color: #333; }")
        self.close_btn.clicked.connect(self.request_hide)
        top_layout.addWidget(self.close_btn)

        self.top_area.installEventFilter(self)
        self.sidebar.installEventFilter(self)
        content_layout.addWidget(self.top_area)

        # --- 第二部分：对话列表区 ---
        self.chat_list = QListWidget(self.main_frame)
        self.chat_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.chat_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.chat_list.setSpacing(0)
        self.chat_list.setStyleSheet("QListWidget { background-color: transparent; border: none; padding: 0 10px; } QListWidget::item { border: none; }")
        content_layout.addWidget(self.chat_list, 1)

        # 附加部分：图片预览区
        self.preview_frame = QFrame(self.main_frame)
        self.preview_frame.setFixedHeight(100)
        self.preview_frame.setStyleSheet("QFrame { background-color: rgba(255, 255, 255, 120); border-radius: 8px; margin: 0 12px; }")
        self.preview_frame.hide()
        
        preview_layout = QHBoxLayout(self.preview_frame)
        preview_layout.setContentsMargins(8, 8, 8, 8)
        preview_layout.setSpacing(8)
        
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("background: transparent;")
        preview_layout.addWidget(self.preview_label)
        preview_layout.addStretch(1)
        
        close_preview_btn = QPushButton("×")
        close_preview_btn.setFixedSize(24, 24)
        close_preview_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_preview_btn.setStyleSheet("QPushButton { background-color: rgba(0, 0, 0, 20); border-radius: 12px; color: #555; font-weight: bold; } QPushButton:hover { background-color: rgba(255, 0, 0, 180); color: white; }")
        close_preview_btn.clicked.connect(self._clear_image_selection)
        preview_layout.addWidget(close_preview_btn, 0, Qt.AlignmentFlag.AlignTop)
        content_layout.addWidget(self.preview_frame)

        # 附加部分2：视频通话预览区
        self.video_chat_widget = VideoChatWidget(self.main_frame)
        content_layout.addWidget(self.video_chat_widget)

        # --- 第三部分：底部输入控制区 ---
        self.input_bar = InputBarWidget(self.main_frame)
        self.input_bar.send_requested.connect(self._on_send_requested)
        self.input_bar.voice_toggled.connect(self.toggle_recording)
        self.input_bar.upload_requested.connect(self.upload_image)
        self.input_bar.video_chat_toggled.connect(self.toggle_video_chat)
        self.input_bar.divination_requested.connect(self._open_divination_dialog)
        self.input_bar.bedtime_reading_requested.connect(self._start_bedtime_reading)
        self.input_bar.blind_box_requested.connect(self._open_blind_box_dialog)
        self.input_bar.custom_greeting_requested.connect(self._open_custom_greeting_dialog)
        content_layout.addWidget(self.input_bar)

    # ---------- 桥接业务回调：会话 ----------

    def _refresh_session_list(self) -> None:
        """从 Manager 刷新 UI 侧边栏"""
        sessions = self.session_manager.get_all_sessions()
        session_data = [(p, self.session_manager.get_session_title(p)) for p in sessions]
        self.sidebar.populate_sessions(session_data, self.session_manager.current_session_file)

    def _on_session_selected(self, path: str, item: QListWidgetItem) -> None:
        if path == self.session_manager.current_session_file:
            return
        self.session_manager.save_session()
        self._load_session(path)

    def _on_session_deleted(self, path: str, item: QListWidgetItem) -> None:
        if self.session_manager.delete_session(path):
            self._refresh_session_list()
            # 如果删的是当前会话，需要自动清空主面板
            if self.session_manager.current_session_file is None:
                self.clear_chat()
                self._last_message_role = None
                self.add_message("assistant", f"{config.CHARACTER_NAME}在此，可愿与我论道？")
            else:
                self.sidebar.highlight_session(self.session_manager.current_session_file)

    def _on_new_chat(self, initial_assistant_message: Optional[str] = None) -> None:
        self.session_manager.save_session()
        self.session_manager.new_session()
        self.clear_chat()
        self._last_message_role = None
        msg = initial_assistant_message if initial_assistant_message else f"{config.CHARACTER_NAME}在此，可愿与我论道？"
        self.add_message("assistant", msg)
        self.session_manager.add_message("assistant", msg)
        self.sidebar.session_list.clearSelection()

    def _load_session(self, path: str) -> None:
        history = self.session_manager.load_session(path)
        self.clear_chat()
        
        for msg in history:
            content = msg.get("content", "")
            # 兼容老数据结构
            if isinstance(content, list):
                text_parts = [item.get("text", "") for item in content if isinstance(item, dict) and item.get("type") in ("text", "input_text")]
                content = " ".join(text_parts)
            elif not isinstance(content, str):
                content = str(content)
                
            img_paths = msg.get("_image_paths")
            role = str(msg.get("role", "user"))
            
            # 兼容性屏蔽
            if img_paths and content == "请根据图片意境作词。":
                content = ""

            if role == "user" and img_paths:
                if content:
                    self.add_message(role, content)
                valid_paths = [str(p) for p in img_paths if os.path.exists(p)]
                if valid_paths:
                    self.add_message(role, "", image_paths=valid_paths)
            else:
                self.add_message(role, content)
                
        self.sidebar.highlight_session(path)

    # ---------- 桥接业务回调：收尾与设置 ----------
    
    def open_settings(self):
        import user_settings

        dialog = QDialog(self)
        dialog.setWindowTitle("设置")
        dialog.setFixedSize(480, 420)
        dialog.setStyleSheet("""
            QDialog { background-color: #fcefe3; }
            QLabel, QCheckBox { color: #5c4a3d; font-size: 13px; font-family: 'Microsoft YaHei UI'; }
            QTabWidget::pane { border: 1px solid #d4b896; border-radius: 4px; background: #fcefe3; }
            QTabBar::tab { background: #e8d5c4; color: #5c4a3d; padding: 6px 18px; margin-right: 2px;
                           border-top-left-radius: 4px; border-top-right-radius: 4px; font-size: 13px; }
            QTabBar::tab:selected { background: #fcefe3; font-weight: bold; }
            QLineEdit { padding: 5px 8px; border: 1px solid #d4b896; border-radius: 4px;
                        background: #fff8f0; color: #5c4a3d; font-size: 13px; }
            QLineEdit:focus { border-color: #b8956a; }
            QGroupBox { font-weight: bold; color: #7a5c3e; border: 1px solid #d4b896;
                        border-radius: 6px; margin-top: 10px; padding-top: 14px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
            QPushButton#toggleBtn { border: none; background: transparent; color: #b8956a;
                                     font-size: 12px; padding: 2px 6px; }
            QPushButton#toggleBtn:hover { color: #7a5c3e; }
        """)

        main_layout = QVBoxLayout(dialog)

        # ---- QTabWidget ----
        tabs = QTabWidget()
        main_layout.addWidget(tabs)

        # ===== Tab 1: 通用设置 =====
        general_tab = QWidget()
        general_layout = QVBoxLayout(general_tab)
        auto_play_cb = QCheckBox("接收到回复时自动播放语音")
        auto_play_cb.setChecked(getattr(config, "AUTO_PLAY_TTS", False))
        
        switch_quote_cb = QCheckBox("随时切换人物/应用启动时：自动播放独属出场台词")
        switch_quote_cb.setChecked(getattr(config, "ENABLE_SWITCH_QUOTE", True))
        
        auto_send_asr_cb = QCheckBox("语音识别完成后自动发送")
        auto_send_asr_cb.setChecked(getattr(config, "AUTO_SEND_ASR_TEXT", False))
        
        general_layout.addWidget(auto_play_cb)
        general_layout.addWidget(switch_quote_cb)
        general_layout.addWidget(auto_send_asr_cb)
        general_layout.addStretch()
        tabs.addTab(general_tab, "通用设置")

        # ===== Tab 2: API 设置 =====
        api_tab = QWidget()
        api_layout = QVBoxLayout(api_tab)

        # 加载当前用户设置
        current = user_settings.get_all()

        def make_password_row(label_text: str, key: str, placeholder: str = ""):
            """创建一行密码/密钥输入框，带显隐切换按钮"""
            row = QHBoxLayout()
            label = QLabel(label_text)
            label.setFixedWidth(110)
            edit = QLineEdit()
            edit.setPlaceholderText(placeholder or "留空则使用内置默认值")
            edit.setText(current.get(key, ""))
            edit.setEchoMode(QLineEdit.EchoMode.Password)

            toggle_btn = QPushButton("👁")
            toggle_btn.setObjectName("toggleBtn")
            toggle_btn.setFixedWidth(28)
            toggle_btn.setCheckable(True)
            toggle_btn.toggled.connect(
                lambda checked, e=edit: e.setEchoMode(
                    QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
                )
            )

            row.addWidget(label)
            row.addWidget(edit)
            row.addWidget(toggle_btn)
            return row, edit

        def make_text_row(label_text: str, key: str, placeholder: str = ""):
            """创建一行普通文本输入框"""
            row = QHBoxLayout()
            label = QLabel(label_text)
            label.setFixedWidth(110)
            edit = QLineEdit()
            edit.setPlaceholderText(placeholder or "留空则使用内置默认值")
            edit.setText(current.get(key, ""))
            row.addWidget(label)
            row.addWidget(edit)
            return row, edit

        # -- 大模型 API 分组 --
        llm_group = QGroupBox("大模型 API（豆包 / OpenAI 兼容）")
        llm_layout = QVBoxLayout(llm_group)

        row_api_key, edit_api_key = make_password_row("API Key：", "api_key")
        row_base_url, edit_base_url = make_text_row("Base URL：", "base_url")
        row_model, edit_model = make_text_row("模型名称：", "model_name")

        llm_layout.addLayout(row_api_key)
        llm_layout.addLayout(row_base_url)
        llm_layout.addLayout(row_model)
        api_layout.addWidget(llm_group)

        # -- TTS API 分组 --
        tts_group = QGroupBox("语音合成 TTS（火山引擎）")
        tts_layout = QVBoxLayout(tts_group)

        row_tts_appid, edit_tts_appid = make_text_row("AppID：", "tts_appid")
        row_tts_token, edit_tts_token = make_password_row("Access Token：", "tts_access_token")
        row_tts_secret, edit_tts_secret = make_password_row("Secret Key：", "tts_secret_key")

        tts_layout.addLayout(row_tts_appid)
        tts_layout.addLayout(row_tts_token)
        tts_layout.addLayout(row_tts_secret)
        api_layout.addWidget(tts_group)

        api_layout.addStretch()
        tabs.addTab(api_tab, "API 设置")

        # ===== 底部按钮 =====
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        main_layout.addWidget(btn_box)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            # 收集设置
            new_settings = {
                "api_key": edit_api_key.text().strip(),
                "base_url": edit_base_url.text().strip(),
                "model_name": edit_model.text().strip(),
                "tts_appid": edit_tts_appid.text().strip(),
                "tts_access_token": edit_tts_token.text().strip(),
                "tts_secret_key": edit_tts_secret.text().strip(),
                "auto_play_tts": auto_play_cb.isChecked(),
                "enable_switch_quote": switch_quote_cb.isChecked(),
                "auto_send_asr_text": auto_send_asr_cb.isChecked(),
            }
            # 持久化 & 热更新
            user_settings.save(new_settings)
            user_settings.apply_to_config()
            config.AUTO_PLAY_TTS = auto_play_cb.isChecked()
            config.ENABLE_SWITCH_QUOTE = switch_quote_cb.isChecked()
            config.AUTO_SEND_ASR_TEXT = auto_send_asr_cb.isChecked()

    def request_hide(self) -> None:
        self.hide()

    def showEvent(self, event) -> None:
        self.input_bar.input_field.setFocus()
        super().showEvent(event)

    def eventFilter(self, obj, event) -> bool:
        """实现无边框拖拽"""
        if obj in (self.top_area, self.sidebar):
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._dragging_window = True
                self._drag_offset = event.globalPosition().toPoint() - self.pos()
                return True
            elif event.type() == QEvent.Type.MouseMove and self._dragging_window:
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True
            elif event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                self._dragging_window = False
                return True
        return super().eventFilter(obj, event)

    def _open_divination_dialog(self):
        dialog = DivinationDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_divination_data()
            prompt = (
                f"请以你的身份和专长，为我进行一次专属运势占卜与诗歌创作。\n"
                f"基本信息：\n"
                f"- 姓名：{data['name']}\n"
                f"- 生辰：{data['birthdate']}\n"
                f"- 性别：{data['gender']}\n"
                f"- 所求之事：{data['focus']}\n\n"
                f"请结合上述信息，以你擅长的方式给出以下内容：\n"
                f"1. 运势解读（基于所求之事的分析与寄语）\n"
                f"2. 一首契合当前心境与运势的诗歌\n"
                f"3. 寄语或行动建议"
            )
            # 在独立窗口中展示结果
            result_dialog = DivinationResultDialog(prompt, self)
            result_dialog.exec()

    def _start_bedtime_reading(self):
        import characters
        current_char_id = getattr(config, "CHARACTER_ID", "liqingzhao")
        char = characters.get_character(current_char_id)
        
        poems = [{"title": "安眠曲", "text": "夜已深，好生歇息吧。"}]
        char_name = "未知角色"
        if char:
            char_name = char.name
            if hasattr(char, 'bedtime_poems') and char.bedtime_poems:
                if isinstance(char.bedtime_poems[0], dict):
                    poems = char.bedtime_poems
                else:
                    poems = [{"title": f"诗意 {i+1}", "text": p} for i, p in enumerate(char.bedtime_poems)]
                
        dialog = BedtimeReadingDialog(char_name, poems, self.audio_player, self, self)
        dialog.exec()

    def _open_blind_box_dialog(self):
        dialog = BlindBoxDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            box_type = dialog.get_box_type()
            
            if box_type == "专属情诗（赠恋人）":
                prompt = "我抽取了一个【专属情诗盲盒】。请以你的风格创作一首带有惊喜感的唯美爱情诗歌，并在诗歌后附带一句深情的祝福语。"
            elif box_type == "专属赠言（赠知己）":
                prompt = "我抽取了一个【专属赠言盲盒】。请以你的风格创作一首表达深厚友谊、知音难觅的诗歌，并在最后附带一句温暖的赠言。"
            elif box_type == "今日运势（给自己）":
                prompt = "我抽取了一个【今日运势盲盒】。请为我解读今日运势，并附上一首契合今日运势的诗歌，再用一句有哲理的话作为结尾勉励我。"
            else:
                prompt = "我盲选了一个【诗歌盲盒】。请以你的风格随机为我创作一首充满惊喜感的诗歌（题材不限，如风景、人生哲理、情感等），并在结尾增加盲盒开箱般的互动感话语。"

            # 在独立窗口中展示结果
            result_dialog = BlindBoxResultDialog(prompt, self)
            result_dialog.exec()

    def _open_custom_greeting_dialog(self):
        dialog = CustomGreetingDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_custom_data()
            prompt = (
                f"请以你的身份和文学素养，为以下场景撰写专属的定制贺词或誓词：\n"
                f"- 定制场景：{data['scene']}\n"
                f"- 主角姓名：{data['names']}\n"
                f"- 核心元素/故事：{data['elements']}\n"
                f"- 文字风格：{data['style']}\n\n"
                f"要求：\n"
                f"1. 包含至少一首（或两句）你风格的诗歌，与核心元素自然结合。\n"
                f"2. 根据定制场景的特点，语气和称呼需恰当。\n"
                f"3. 整体篇幅适中，适合直接朗读或记录在贺卡/誓词本上。"
            )
            # 在独立窗口中展示结果
            result_dialog = CustomGreetingResultDialog(prompt, self)
            result_dialog.exec()

    def _load_avatar_image(self) -> None:
        avatar_path = getattr(config, "AVATAR_PATH", "assets/avatar.png")
        if os.path.exists(avatar_path):
            pm = QPixmap(avatar_path)
            if not pm.isNull():
                pm = pm.scaled(36, 36, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                self.avatar_label.setPixmap(pm)
        else:
            fallback = getattr(config, "FALLBACK_TEXT", "清照")
            self.avatar_label.setText(fallback[0] if fallback else "?")
            self.avatar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    # ---------- 交互逻辑：图片与语音 ----------
    
    def upload_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "选择图片", "", "Images (*.png *.jpg *.jpeg *.bmp *.gif)")
        if file_path:
            self.image_paths.append(file_path)
            pm = QPixmap(file_path)
            if not pm.isNull():
                pm = pm.scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                self.preview_label.setPixmap(pm)
                self.preview_frame.show()
                QTimer.singleShot(50, self.scroll_to_bottom)

    def _clear_image_selection(self) -> None:
        self.image_paths = []
        self.preview_label.clear()
        self.preview_frame.hide()

    def toggle_recording(self):
        if self.is_recording:
            self.input_bar.set_recording_status_text("正在结束录音，马上开始识别...")
            self._stop_audio_recorder()
        else:
            self._start_recording()
            
    def _start_recording(self):
        try:
            if self.audio_recorder and self.audio_recorder.isRunning():
                return
        except RuntimeError:
            self.audio_recorder = None
            
        self.is_recording = True
        self.input_bar.set_recording_state(True)
        self.input_bar.set_recording_status_text("请开始说话，说完停顿1秒会自动识别")

        self.audio_recorder = AudioRecorderWorker(parent=self)
        worker = self.audio_recorder
        worker.finished.connect(worker.deleteLater)
        worker.status.connect(self.input_bar.set_recording_status_text)
        worker.finished.connect(self._on_record_finished)
        worker.finished.connect(lambda _result, worker=worker: self._release_audio_recorder(worker))
        worker.error.connect(self._on_record_error)
        worker.error.connect(lambda _msg, worker=worker: self._release_audio_recorder(worker))
        worker.start()

    def _release_audio_recorder(self, recorder: AudioRecorderWorker):
        if recorder in self._stopping_audio_recorders:
            self._stopping_audio_recorders.remove(recorder)

    def _stop_audio_recorder(self):
        recorder = self.audio_recorder
        self.audio_recorder = None
        self.is_recording = False
        self.input_bar.set_recording_state(False)

        if not recorder:
            return

        try:
            recorder.stop()
        except RuntimeError:
            return

        if recorder.isRunning() and recorder not in self._stopping_audio_recorders:
            self._stopping_audio_recorders.append(recorder)

        try:
            if recorder.parent() is self:
                recorder.setParent(None)
        except RuntimeError:
            return
        
    def _on_record_finished(self, result: tuple):
        if self.sender() is not self.audio_recorder:
            return

        self.audio_recorder = None
        self.is_recording = False
        self.input_bar.set_recording_state(False)
        
        text, emotion = result
        if text:
            print(f"[ASR 识别结果] {text}")
            self.input_bar.append_text(text)
            self.latest_asr_emotion = emotion
            
            if getattr(config, "AUTO_SEND_ASR_TEXT", False):
                # 如果开启了自动发送，则立刻发出
                self._on_send_requested(text, web_search_enabled=False, emotion=emotion)
            else:
                # 否则只将焦点设回输入框，等待用户自行发送
                self.input_bar.input_field.setFocus()
        else:
            self.input_bar.set_recording_status_text("没有识别到清晰语音，请再试一次")
            QTimer.singleShot(3000, lambda: self.input_bar.set_recording_status_text("输入消息..."))
            
    def _on_record_error(self, err_msg: str):
        if self.sender() is not self.audio_recorder:
            return

        self.audio_recorder = None
        self.is_recording = False
        self.input_bar.set_recording_state(False)
        self.input_bar.set_recording_status_text(err_msg)
        QTimer.singleShot(3000, lambda: self.input_bar.set_recording_status_text("输入消息..."))

    # ---------- 交互逻辑：视频通话 ----------

    def toggle_video_chat(self):
        if self.is_video_chat_active:
            self._stop_video_chat()
        else:
            self._start_video_chat()
            
    def _start_video_chat(self):
        self.is_video_chat_active = True
        self.video_chat_widget.show()
        self.video_chat_widget.set_status("正在初始化摄像头和麦克风...")
        self.input_bar.input_field.setDisabled(True)
        self.input_bar.voice_btn.setDisabled(True)
        
        # 1. 启动摄像头
        self.video_worker = VideoCaptureWorker(parent=self)
        self.video_worker.finished.connect(self.video_worker.deleteLater)
        self.video_worker.new_frame.connect(self._on_new_video_frame)
        self.video_worker.error.connect(self._on_video_chat_error)
        self.video_worker.start()
        
        # 2. 启动连续音频监控(VAD)
        self.continuous_audio_worker = ContinuousAudioWorker(parent=self)
        self.continuous_audio_worker.finished.connect(self.continuous_audio_worker.deleteLater)
        self.continuous_audio_worker.status.connect(self.video_chat_widget.set_status)
        self.continuous_audio_worker.speech_started.connect(self.audio_player.stop)
        self.continuous_audio_worker.finished_sentence.connect(self._on_continuous_sentence_finished)
        self.continuous_audio_worker.error.connect(self._on_video_chat_error)
        self.continuous_audio_worker.start()
        
    def _stop_video_chat(self):
        self.is_video_chat_active = False
        self.video_chat_widget.hide()
        self.input_bar.input_field.setDisabled(False)
        self.input_bar.voice_btn.setDisabled(False)
        self._latest_vision_frame = None
        
        if self.video_worker:
            self.video_worker.stop()
            self.video_worker = None
            
        if self.continuous_audio_worker:
            self.continuous_audio_worker.stop()
            self.continuous_audio_worker = None
            
    def _on_new_video_frame(self, frame):
        self._latest_vision_frame = frame
        self.video_chat_widget.update_frame(frame)
        
    def _on_continuous_sentence_finished(self, result: tuple):
        text, emotion = result
        if not text or not self._latest_vision_frame:
            return
            
        # 讲完一句话后，保存当前画面截帧，发送给API
        import tempfile
        temp_dir = tempfile.gettempdir()
        temp_img_path = os.path.join(temp_dir, f"video_frame_{hash(text)}.jpg")
        self._latest_vision_frame.save(temp_img_path, "JPG")
        
        # 伪装一次特殊的 send_requested 请求
        original_images = self.image_paths.copy()
        self.image_paths = [temp_img_path]
        
        # 状态提示
        self.video_chat_widget.set_status("正在思考中...")
        
        self._on_send_requested(text, web_search_enabled=False, emotion=emotion)
        
        # 恢复原有选择的图片
        self.image_paths = original_images

    def _on_video_chat_error(self, err_msg: str):
        self.video_chat_widget.set_status(f"错误: {err_msg}")
        QTimer.singleShot(3000, self._stop_video_chat)
        if self.input_bar.video_chat_btn.isChecked():
            self.input_bar.video_chat_btn.setChecked(False)
            self.input_bar.video_chat_btn.setText("📞 视频通话：关")
            
    def closeEvent(self, event) -> None:
        self.closed.emit()
        self.session_manager.save_session()
        self.audio_player.stop()
        self._stop_audio_recorder()
        self._stop_video_chat()
        event.accept()

    # ---------- 交互逻辑：发送、气泡与 API ----------

    def _on_send_requested(self, text: str, web_search_enabled: bool, emotion: str = "NEUTRAL") -> None:
        if emotion == "NEUTRAL" and hasattr(self, "latest_asr_emotion") and self.latest_asr_emotion != "NEUTRAL":
            emotion = self.latest_asr_emotion

        if hasattr(self, "latest_asr_emotion"):
            self.latest_asr_emotion = "NEUTRAL"

        has_image = bool(self.image_paths)
        if not text and not has_image:
            return

        if text:
            self.add_message("user", text)

        sent_image_paths: List[str] = self.image_paths.copy() if has_image else []
        if has_image:
            self.add_message("user", "", image_paths=sent_image_paths)

        self.input_bar.clear_text()
        self.add_message("assistant", "正在思考...")

        # 通过 SessionManager 更新底层历史
        self.session_manager.add_message("user", text, sent_image_paths)
        self._refresh_session_list()
        current_session = self.session_manager.current_session_file

        messages = []
        
        # 1. 基础 System Prompt
        system_prompt = getattr(config, "SYSTEM_PROMPT", "")
        
        # 2. 获取当前角色配置并拼接 Emotion Prompt
        import characters
        current_char_id = getattr(config, "CHARACTER_ID", "")
        char = characters.get_character(current_char_id)
        
        if char and char.emotion_prompts and emotion in char.emotion_prompts:
            emo_prompt = char.emotion_prompts[emotion]
            # 拼接到基础 Prompt 后面
            if system_prompt:
                system_prompt = system_prompt + "\n\n" + emo_prompt
            else:
                system_prompt = emo_prompt
                
        # 无论有没有特殊状态，都把当前检测到的情绪词作为底层信息喂给大模型（便于大模型直接回答“我现在心情如何”类问题）
        emotion_map = {"SAD": "低落/悲伤", "HAPPY": "喜悦/开心", "ANGRY": "愤怒/激动", "NEUTRAL": "平静/中性"}
        current_emo_zh = emotion_map.get(emotion, "平静/中性")
        sys_context = f"\n[系统旁白：当前侦测到的用户语音情绪特征为：{current_emo_zh}。]"
        if system_prompt:
            system_prompt += sys_context
        else:
            system_prompt = sys_context
                
        if isinstance(system_prompt, str) and system_prompt.strip():
            messages.append({"role": "system", "content": system_prompt.strip()})
        
        if self.session_manager.chat_history:
            messages.extend(
                {"role": m["role"], "content": m["content"]}
                for m in self.session_manager.chat_history
                if isinstance(m, dict) and "role" in m and "content" in m
            )
        print(f"\n[向大模型发送的消息内容] {messages}\n")
        self.api.chat(
            messages=messages,
            images=sent_image_paths if sent_image_paths else None,
            on_success=lambda response: self.on_api_success(response, current_session),
            on_error=lambda err: self.on_api_error(err, current_session),
            web_search=web_search_enabled,
        )

        self._clear_image_selection()

    def add_message(self, role: str, content: str, image_paths: Optional[List[str]] = None) -> None:
        """主气泡工厂"""
        compact = False
        if role == self._last_message_role and role != "user":
            compact = True

        bubble = ChatBubbleItem(
            role, content, image_paths, self.chat_list, compact, 
            on_play_requested=self._on_play_requested if role == "assistant" else None
        )
        
        item = QListWidgetItem()
        item.setSizeHint(bubble.sizeHint())
        self.chat_list.addItem(item)
        self.chat_list.setItemWidget(item, bubble)
        
        self._last_message_role = role
        QTimer.singleShot(50, self.scroll_to_bottom)

    def remove_loading_bubble(self) -> None:
        count = self.chat_list.count()
        if count > 0:
            item = self.chat_list.item(count - 1)
            widget = self.chat_list.itemWidget(item)
            if hasattr(widget, "text_content") and widget.text_content == "正在思考...":
                self.chat_list.takeItem(count - 1)
                del item

    def clear_chat(self) -> None:
        self.chat_list.clear()
        self._last_message_role = None

    def scroll_to_bottom(self) -> None:
        self.chat_list.scrollToBottom()

    def _on_play_requested(self, text: str) -> None:
        if not text: return
        self.audio_player.toggle_play(text)

    def on_api_success(self, response: dict, session_file: Optional[str] = None) -> None:
        reply_text = self.api.get_response_text(response)
        
        # 如果当前正处于发消息的那个会话，那么直接操作 UI 和内存
        if session_file == self.session_manager.current_session_file:
            self.remove_loading_bubble()
            self.add_message("assistant", reply_text)
            self.session_manager.add_message("assistant", reply_text)
            self.last_assistant_text = reply_text
            
            if getattr(config, "AUTO_PLAY_TTS", False) or self.is_video_chat_active:
                self._on_play_requested(reply_text)
                
            if self.is_video_chat_active:
                self.video_chat_widget.set_status("连续监听中...")
        else:
            # 用户已经切走了，只需默默写回硬盘中的原会话即可
            if session_file:
                self.session_manager.append_to_session(session_file, "assistant", reply_text)

    def on_api_error(self, error_msg: str, session_file: Optional[str] = None) -> None:
        if session_file == self.session_manager.current_session_file:
            self.remove_loading_bubble()
            self.add_message("assistant", f"出错了：\n{error_msg}")
        else:
            if session_file:
                self.session_manager.append_to_session(session_file, "assistant", f"出错了：\n{error_msg}")
