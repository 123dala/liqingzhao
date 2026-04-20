import os
from typing import List, Optional, Callable

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal, QTimer
from PySide6.QtGui import QColor, QFont, QMovie, QPixmap, QImage
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from desktop_pet.core import config

class ChatBubbleItem(QWidget):
    """单条聊天气泡（基于 _BubbleItem 提取）"""
    def __init__(
        self,
        role: str,
        text: str,
        image_paths: Optional[List[str]] = None,
        parent: Optional[QWidget] = None,
        compact: bool = False,
        on_play_requested: Optional[Callable[[str], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._movies: List[QMovie] = []
        root = QHBoxLayout(self)
        self.on_play_requested = on_play_requested
        self.text_content = text

        top_margin = 2 if compact else 14
        root.setContentsMargins(10, top_margin, 10, 2)
        root.setSpacing(4)
        
        container = QFrame(self)
        inner = QVBoxLayout(container)
        inner.setContentsMargins(12, 8, 12, 8)
        inner.setSpacing(6)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(8)
        shadow.setColor(QColor(0, 0, 0, 15))
        shadow.setOffset(0, 1)
        container.setGraphicsEffect(shadow)

        if text:
            bubble_text = QLabel(text)
            bubble_text.setWordWrap(True)
            bubble_text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            bubble_text.setFont(QFont("Microsoft YaHei UI", 10))
            bubble_text.setMaximumWidth(350)
            inner.addWidget(bubble_text)
            
        if image_paths:
            for p in image_paths:
                if not p or not os.path.exists(p):
                    continue
                img = QLabel(container)
                img.setMaximumWidth(250)
                img.setAlignment(Qt.AlignmentFlag.AlignCenter)
                img.setStyleSheet("background-color: transparent; border-radius: 8px;")
                low = p.lower()
                if low.endswith(".gif"):
                    mv = QMovie(p)
                    mv.setScaledSize(QSize(250, 180))
                    img.setMovie(mv)
                    mv.start()
                    self._movies.append(mv)
                else:
                    pm = QPixmap(p)
                    if not pm.isNull():
                        img.setPixmap(pm.scaled(250, 250, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                inner.addWidget(img)

        if role == "user":
            container.setStyleSheet("""
                QFrame {
                    background-color: #E3F2FD;
                    border: 1px solid rgba(144, 202, 249, 40);
                    border-radius: 14px;
                    border-bottom-right-radius: 4px;
                }
            """)
            root.addStretch(1)
            root.addWidget(container, 0, Qt.AlignmentFlag.AlignRight)
        else:
            container.setStyleSheet("""
                QFrame {
                    background-color: #FFFFFF;
                    border: 1px solid rgba(0, 0, 0, 10);
                    border-radius: 14px;
                    border-bottom-left-radius: 4px;
                }
            """)
            
            action_widget = QWidget()
            action_layout = QVBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)
            action_layout.setSpacing(4)
            action_layout.addWidget(container)
            
            if self.on_play_requested:
                play_btn = QPushButton("🔊 朗读")
                play_btn.setFixedSize(60, 24)
                play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                play_btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: #8c7355;
                        border: 1px solid #ddd;
                        border-radius: 12px;
                        font-size: 11px;
                        padding-left: 4px;
                        padding-right: 4px;
                    }
                    QPushButton:hover {
                        background-color: #fcefe3;
                        border: 1px solid #d4a373;
                    }
                """)
                play_btn.clicked.connect(lambda: self.on_play_requested(self.text_content) if self.on_play_requested else None)
                action_layout.addWidget(play_btn, alignment=Qt.AlignmentFlag.AlignLeft)
                
            root.addWidget(action_widget, 0, Qt.AlignmentFlag.AlignLeft)
            root.addStretch(1)

class SidebarWidget(QFrame):
    """侧边栏组件：包括新建对话按钮和历史会话列表"""
    
    # 定义自定义信号
    new_chat_requested = Signal()
    session_selected = Signal(str, QListWidgetItem)
    session_deleted = Signal(str, QListWidgetItem)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(160)
        sidebar_bg = getattr(config, "SIDEBAR_BG", "rgb(62, 140, 142)")
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {sidebar_bg};
                border-top-left-radius: 12px;
                border-bottom-left-radius: 12px;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 12, 8, 12)
        layout.setSpacing(8)

        self.new_chat_btn = QPushButton("＋ 新对话")
        self.new_chat_btn.setFixedHeight(36)
        self.new_chat_btn.setToolTip("开启新对话")
        self.new_chat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_chat_btn.clicked.connect(self.new_chat_requested.emit)
        self.new_chat_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 40);
                color: white;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
                font-family: "Microsoft YaHei UI";
                border: 1px solid rgba(255, 255, 255, 50);
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 60); }
            QPushButton:pressed { background-color: rgba(255, 255, 255, 30); }
        """)
        layout.addWidget(self.new_chat_btn)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: rgba(255,255,255,30); max-height: 1px;")
        layout.addWidget(sep)

        self.session_list = QListWidget()
        self.session_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.session_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.session_list.setStyleSheet("""
            QListWidget {
                background: transparent;
                border: none;
                outline: none;
                font-family: "Microsoft YaHei UI";
                font-size: 12px;
                color: rgba(255,255,255,220);
            }
            QListWidget::item {
                padding: 6px 8px;
                border-radius: 6px;
                border: none;
            }
            QListWidget::item:hover {
                background-color: rgba(255,255,255,25);
            }
            QListWidget::item:selected {
                background-color: rgba(255,255,255,45);
                color: white;
            }
            QScrollBar:vertical {
                width: 4px;
                background: transparent;
            }
            QScrollBar::handle:vertical {
                background: rgba(255,255,255,40);
                border-radius: 2px;
            }
        """)
        self.session_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.session_list.customContextMenuRequested.connect(self._show_session_menu)
        self.session_list.itemClicked.connect(lambda item: self.session_selected.emit(item.data(Qt.ItemDataRole.UserRole), item))
        layout.addWidget(self.session_list, 1)

    def populate_sessions(self, sessions_with_title: List[tuple[str, str]], current_session_path: Optional[str] = None):
        """填充会话列表，接收 (path, title) 的元组列表"""
        self.session_list.clear()
        for path, title in sessions_with_title:
            item = QListWidgetItem(title)
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setToolTip(path)
            self.session_list.addItem(item)
            if path == current_session_path:
                self.session_list.setCurrentItem(item)

    def highlight_session(self, path: str):
        """高亮由 path 指定的会话项"""
        for i in range(self.session_list.count()):
            item = self.session_list.item(i)
            if item and item.data(Qt.ItemDataRole.UserRole) == path:
                self.session_list.setCurrentItem(item)
                break

    def _show_session_menu(self, pos: QPoint):
        item = self.session_list.itemAt(pos)
        if not item: return
        
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #FFFFFF;
                border: 1px solid #CCC;
                border-radius: 4px;
                padding: 4px;
            }
            QMenu::item {
                padding: 4px 20px;
                background-color: transparent;
                color: #333;
            }
            QMenu::item:selected {
                background-color: #E0E0E0;
            }
        """)
        
        delete_action = menu.addAction("删除会话")
        action = menu.exec(self.session_list.mapToGlobal(pos))
        
        if action == delete_action:
            self.session_deleted.emit(item.data(Qt.ItemDataRole.UserRole), item)

class VideoChatWidget(QFrame):
    """视频通话的画面预览组件"""
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(120)
        self.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 20);
                border-radius: 8px;
                margin: 0 12px;
            }
        """)
        self.hide() # 默认隐藏
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        
        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("background: transparent; color: #555; font-size: 12px;")
        self.video_label.setText("正在打开摄像头...")
        layout.addWidget(self.video_label)
        
        self.status_label = QLabel("正在聆听...")
        self.status_label.setStyleSheet("color: #eb5e28; font-weight: bold; font-size: 13px;")
        layout.addWidget(self.status_label)
        layout.addStretch(1)
        
    def update_frame(self, q_img: QImage):
        pm = QPixmap.fromImage(q_img)
        self.video_label.setPixmap(pm.scaled(160, 104, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        
    def set_status(self, text: str):
        self.status_label.setText(text)



class InputBarWidget(QFrame):
    """底部消息输入区域及相关控制器"""
    
    send_requested = Signal(str, bool)  # text, web_search_enabled
    voice_toggled = Signal()
    upload_requested = Signal()
    video_chat_toggled = Signal()
    divination_requested = Signal()
    bedtime_reading_requested = Signal()
    blind_box_requested = Signal()
    custom_greeting_requested = Signal()

    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        
        self.web_search_enabled = False
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 0, 12, 0)
        main_layout.setSpacing(6)
        
        # 联网搜索开关
        self.web_search_btn = QPushButton("🌐 联网搜索：关")
        self.web_search_btn.setFixedHeight(26)
        self.web_search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.web_search_btn.setCheckable(True)
        self.web_search_btn.setChecked(False)
        self.web_search_btn.clicked.connect(self._toggle_web_search)
        self.web_search_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent; color: #999;
                border: 1px solid rgba(0,0,0,20); border-radius: 13px;
                font-size: 11px; font-family: "Microsoft YaHei UI";
                padding: 0 12px; margin: 0;
            }
            QPushButton:hover { background-color: rgba(0,0,0,8); }
            QPushButton:checked {
                background-color: #E8F5E9; color: #2E7D32;
                border: 1px solid #A5D6A7;
            }
            QPushButton:checked:hover { background-color: #C8E6C9; }
        """)
        
        # 视频通话开关
        self.video_chat_btn = QPushButton("📞 视频通话：关")
        self.video_chat_btn.setFixedHeight(26)
        self.video_chat_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.video_chat_btn.setCheckable(True)
        self.video_chat_btn.setChecked(False)
        self.video_chat_btn.clicked.connect(self._toggle_video_chat_btn)
        self.video_chat_btn.setStyleSheet(self.web_search_btn.styleSheet())
        
        # 占卜按钮
        self.divination_btn = QPushButton("🔮 占卜")
        self.divination_btn.setFixedHeight(26)
        self.divination_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.divination_btn.clicked.connect(self.divination_requested.emit)
        self.divination_btn.setStyleSheet(self.web_search_btn.styleSheet())
        
        # 睡前伴读按钮
        self.bedtime_reading_btn = QPushButton("🌙 睡前伴读")
        self.bedtime_reading_btn.setFixedHeight(26)
        self.bedtime_reading_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.bedtime_reading_btn.clicked.connect(self.bedtime_reading_requested.emit)
        self.bedtime_reading_btn.setStyleSheet(self.web_search_btn.styleSheet())
        
        # 诗歌盲盒按钮
        self.blind_box_btn = QPushButton("🎁 诗歌盲盒")
        self.blind_box_btn.setFixedHeight(26)
        self.blind_box_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.blind_box_btn.clicked.connect(self.blind_box_requested.emit)
        self.blind_box_btn.setStyleSheet(self.web_search_btn.styleSheet())
        
        # 贺词定制按钮
        self.custom_greeting_btn = QPushButton("✍️ 贺词定制")
        self.custom_greeting_btn.setFixedHeight(26)
        self.custom_greeting_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.custom_greeting_btn.clicked.connect(self.custom_greeting_requested.emit)
        self.custom_greeting_btn.setStyleSheet(self.web_search_btn.styleSheet())
        
        # 第一排：联网搜索与视频通话（防止被挤压导致图标消失）
        row1_layout = QHBoxLayout()
        row1_layout.setContentsMargins(0, 0, 0, 0)
        row1_layout.setSpacing(6)
        row1_layout.addWidget(self.web_search_btn)
        row1_layout.addWidget(self.video_chat_btn)
        row1_layout.addStretch(1)
        
        # 第二排：特色功能按钮
        row2_layout = QHBoxLayout()
        row2_layout.setContentsMargins(0, 0, 0, 0)
        row2_layout.setSpacing(6)
        row2_layout.addWidget(self.divination_btn)
        row2_layout.addWidget(self.bedtime_reading_btn)
        row2_layout.addWidget(self.blind_box_btn)
        row2_layout.addWidget(self.custom_greeting_btn)
        row2_layout.addStretch(1)

        main_layout.addLayout(row1_layout)
        main_layout.addLayout(row2_layout)

        # 底部输入条
        self.input_bar = QFrame()
        self.input_bar.setFixedHeight(50)
        input_layout = QHBoxLayout(self.input_bar)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(8)

        self.voice_btn = QPushButton("🎤")
        self.voice_btn.setFixedSize(36, 36)
        self.voice_btn.setToolTip("点击后直接说话；说完停顿1秒会自动识别")
        self.voice_btn.clicked.connect(self.voice_toggled.emit)
        input_layout.addWidget(self.voice_btn)

        self.upload_btn = QPushButton("+")
        self.upload_btn.setFixedSize(36, 36)
        self.upload_btn.setToolTip("上传图片")
        self.upload_btn.clicked.connect(self.upload_requested.emit)
        input_layout.addWidget(self.upload_btn)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("输入消息...")
        self.input_field.setFixedHeight(40)
        self.input_field.returnPressed.connect(self._on_send)
        input_layout.addWidget(self.input_field)

        self.send_btn = QPushButton("发送")
        self.send_btn.setFixedSize(60, 40)
        self.send_btn.clicked.connect(self._on_send)
        input_layout.addWidget(self.send_btn)
        
        main_layout.addWidget(self.input_bar)

        self._apply_styles()

    def _apply_styles(self):
        btn_bg = getattr(config, "BUTTON_BG", "rgb(92, 136, 139)")
        btn_hover = getattr(config, "BUTTON_HOVER", "rgb(77, 121, 124)")
        btn_pressed = getattr(config, "BUTTON_PRESSED", "rgb(62, 106, 109)")
        btn_style = f"""
            QPushButton {{
                background-color: {btn_bg}; color: white;
                border: none; border-radius: 10px;
                font-family: "Microsoft YaHei UI"; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {btn_hover}; }}
            QPushButton:pressed {{ background-color: {btn_pressed}; }}
        """
        self.voice_btn.setStyleSheet(btn_style)
        self.upload_btn.setStyleSheet(btn_style)
        self.send_btn.setStyleSheet(btn_style)
        
        self.input_field.setStyleSheet(f"""
            QLineEdit {{
                background-color: #FFFFFF;
                border: 1px solid rgba(0, 0, 0, 10);
                border-radius: 10px;
                padding: 0 12px;
                color: #333;
                font-family: "Microsoft YaHei UI";
            }}
            QLineEdit:focus {{ border: 1px solid {btn_bg}; }}
        """)

    def _toggle_web_search(self):
        self.web_search_enabled = self.web_search_btn.isChecked()
        if self.web_search_enabled:
            self.web_search_btn.setText("🌐 联网搜索：开")
        else:
            self.web_search_btn.setText("🌐 联网搜索：关")

    def _toggle_video_chat_btn(self):
        if self.video_chat_btn.isChecked():
            self.video_chat_btn.setText("📞 视频通话：开")
        else:
            self.video_chat_btn.setText("📞 视频通话：关")
        self.video_chat_toggled.emit()

    def _on_send(self):
        text = self.input_field.text().strip()
        self.send_requested.emit(text, self.web_search_enabled)

    def get_text(self) -> str:
        return self.input_field.text().strip()
        
    def clear_text(self):
        self.input_field.clear()

    def set_recording_state(self, is_recording: bool):
        if is_recording:
            self.voice_btn.setStyleSheet("background-color: #FF5252; color: white; border-radius: 10px;")
            self.voice_btn.setToolTip("正在录音；再点一次会结束录音并开始识别")
            self.input_field.setPlaceholderText("准备录音环境中...")
            self.input_field.setDisabled(True)
            self.send_btn.setDisabled(True)
        else:
            self._apply_styles()
            self.voice_btn.setToolTip("点击后直接说话；说完停顿1秒会自动识别")
            self.input_field.setDisabled(False)
            self.send_btn.setDisabled(False)
            self.input_field.setPlaceholderText("输入消息...")
            self.input_field.setFocus()
            
    def set_recording_status_text(self, msg: str):
        self.input_field.setPlaceholderText(msg)
        
    def append_text(self, text: str):
        current_text = self.input_field.text()
        self.input_field.setText(f"{current_text} {text}".strip())
