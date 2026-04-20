"""
角色选择界面
启动时展示 10 位中外文学巨匠的卡片，用户点击选择后启动桌宠。
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve, QPoint
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPainterPath, QLinearGradient
from PySide6.QtWidgets import (
    QApplication, QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout,
    QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from desktop_pet.domain.characters import Character, get_all_characters


# ---------------------------------------------------------------------------
#  单 个 角 色 卡 片
# ---------------------------------------------------------------------------
class CharacterCard(QFrame):
    """可点击的角色卡片，鼠标悬停时放大并投射阴影"""

    clicked = Signal(str)   # 发送 character_id

    def __init__(self, character: Character, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._char = character
        self.setFixedSize(165, 240)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("charCard")

        # --- 阴影 ---
        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(16)
        self._shadow.setOffset(0, 4)
        self._shadow.setColor(QColor(0, 0, 0, 40))
        self.setGraphicsEffect(self._shadow)

        # --- 卡片内容 ---
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 顶部色块（时代标签）
        header = QFrame()
        header.setFixedHeight(75)
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {character.theme_color};
                border-top-left-radius: 14px;
                border-top-right-radius: 14px;
            }}
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        era_label = QLabel(character.era)
        era_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        era_label.setStyleSheet("""
            QLabel {
                color: rgba(255,255,255,200);
                font-size: 13px;
                font-family: "Microsoft YaHei UI";
            }
        """)
        header_layout.addWidget(era_label)

        # 大号角色名
        name_label = QLabel(character.name)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                font-size: 22px;
                font-weight: 800;
                font-family: "Microsoft YaHei UI", "SimSun";
                letter-spacing: 2px;
            }
        """)
        header_layout.addWidget(name_label)
        layout.addWidget(header)

        # 底部白色区域
        body = QFrame()
        body.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border-bottom-left-radius: 14px;
                border-bottom-right-radius: 14px;
            }
        """)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(10, 10, 10, 12)
        body_layout.setSpacing(6)

        desc_label = QLabel(character.description)
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setStyleSheet("""
            QLabel {
                color: #555;
                font-size: 11px;
                font-family: "Microsoft YaHei UI";
                line-height: 1.5;
            }
        """)
        body_layout.addWidget(desc_label)
        body_layout.addStretch(1)

        # 选择按钮
        select_btn = QPushButton("选择 TA")
        select_btn.setFixedHeight(28)
        select_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        select_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {character.theme_color};
                color: white;
                border: none;
                border-radius: 14px;
                font-size: 11px;
                font-weight: 600;
                font-family: "Microsoft YaHei UI";
                padding: 0 14px;
            }}
            QPushButton:hover {{
                background-color: {character.theme_color.replace('180)', '220)')};
            }}
        """)
        select_btn.clicked.connect(lambda: self.clicked.emit(self._char.id))
        body_layout.addWidget(select_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(body, 1)

        # 默认样式
        self.setStyleSheet("""
            #charCard {
                border-radius: 14px;
                background: transparent;
            }
        """)

    # --- 悬停动画 ---
    def enterEvent(self, event):
        self._shadow.setBlurRadius(28)
        self._shadow.setOffset(0, 8)
        self._shadow.setColor(QColor(0, 0, 0, 70))
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._shadow.setBlurRadius(16)
        self._shadow.setOffset(0, 4)
        self._shadow.setColor(QColor(0, 0, 0, 40))
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._char.id)
        super().mousePressEvent(event)


# ---------------------------------------------------------------------------
#  角 色 选 择 主 窗 口
# ---------------------------------------------------------------------------
class CharacterSelectWindow(QWidget):
    """角色选择窗口，展示 10 位文学巨匠卡片"""

    character_selected = Signal(str)  # 选中后发送 character_id

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("选择你的文学知音")
        self.setFixedSize(960, 680)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._dragging = False
        self._drag_offset = QPoint(0, 0)

        self._init_ui()
        self._center_on_screen()

    def _center_on_screen(self):
        screen = QApplication.primaryScreen().availableGeometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)

    def _init_ui(self):
        # 全局根布局
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        # 外框 wrapper（用于阴影）
        wrapper = QFrame()
        wrapper.setObjectName("selectWrapper")
        wrapper.setStyleSheet("""
            #selectWrapper {
                background-color: #F5F0E8;
                border-radius: 16px;
            }
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 80))
        wrapper.setGraphicsEffect(shadow)

        main_layout = QVBoxLayout(wrapper)
        main_layout.setContentsMargins(24, 16, 24, 24)
        main_layout.setSpacing(12)

        # --- 顶栏 ---
        top_bar = QHBoxLayout()
        title_label = QLabel("📜 选择你的文学知音")
        title_label.setStyleSheet("""
            QLabel {
                color: #3A3A3A;
                font-size: 22px;
                font-weight: 700;
                font-family: "Microsoft YaHei UI", "SimHei";
            }
        """)
        top_bar.addWidget(title_label)
        top_bar.addStretch(1)

        subtitle = QLabel("穿越时空，与文学巨匠为伴")
        subtitle.setStyleSheet("""
            QLabel {
                color: #999;
                font-size: 13px;
                font-family: "Microsoft YaHei UI";
            }
        """)
        top_bar.addWidget(subtitle)

        close_btn = QPushButton("×")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #999;
                font-size: 22px;
                border-radius: 16px;
            }
            QPushButton:hover {
                background-color: rgba(0,0,0,15);
                color: #333;
            }
        """)
        close_btn.clicked.connect(self.close)
        top_bar.addWidget(close_btn)
        main_layout.addLayout(top_bar)

        # --- 分类标签 ---
        section_cn = QLabel("🇨🇳 中国文学")
        section_cn.setStyleSheet("""
            QLabel {
                color: #6B4226;
                font-size: 15px;
                font-weight: 600;
                font-family: "Microsoft YaHei UI";
                padding: 4px 0;
            }
        """)
        main_layout.addWidget(section_cn)

        # --- 滚动区域(中国) ---
        cn_scroll = QScrollArea()
        cn_scroll.setWidgetResizable(True)
        cn_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        cn_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        cn_scroll.setFixedHeight(260)
        cn_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        cn_container = QWidget()
        cn_container.setStyleSheet("background: transparent;")
        cn_grid = QHBoxLayout(cn_container)
        cn_grid.setContentsMargins(4, 4, 4, 4)
        cn_grid.setSpacing(10)

        characters = get_all_characters()
        cn_chars = [c for c in characters if c.era in ("秦", "汉", "唐", "宋", "元")]
        for char in cn_chars:
            card = CharacterCard(char)
            card.clicked.connect(self._on_card_clicked)
            cn_grid.addWidget(card)
        cn_grid.addStretch(1)

        cn_scroll.setWidget(cn_container)
        main_layout.addWidget(cn_scroll)

        # --- 分类标签 ---
        section_world = QLabel("🌍 世界文学")
        section_world.setStyleSheet("""
            QLabel {
                color: #2E4057;
                font-size: 15px;
                font-weight: 600;
                font-family: "Microsoft YaHei UI";
                padding: 4px 0;
            }
        """)
        main_layout.addWidget(section_world)

        # --- 滚动区域(世界) ---
        world_scroll = QScrollArea()
        world_scroll.setWidgetResizable(True)
        world_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        world_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        world_scroll.setFixedHeight(260)
        world_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        world_container = QWidget()
        world_container.setStyleSheet("background: transparent;")
        world_grid = QHBoxLayout(world_container)
        world_grid.setContentsMargins(4, 4, 4, 4)
        world_grid.setSpacing(10)

        world_chars = [c for c in characters if c.era not in ("秦", "汉", "唐", "宋", "元")]
        for char in world_chars:
            card = CharacterCard(char)
            card.clicked.connect(self._on_card_clicked)
            world_grid.addWidget(card)
        world_grid.addStretch(1)

        world_scroll.setWidget(world_container)
        main_layout.addWidget(world_scroll)

        root.addWidget(wrapper)

    def _on_card_clicked(self, character_id: str):
        self.character_selected.emit(character_id)
        self.close()

    # --- 无边框拖拽 ---
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_offset = event.globalPosition().toPoint() - self.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._dragging:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._dragging = False
        super().mouseReleaseEvent(event)
