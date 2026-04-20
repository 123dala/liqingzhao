"""
诗歌盲盒 / 占卜 / 贺词定制 —— 独立功能弹窗与结果展示
包含：
  - 三个信息收集弹窗（从 ui_chat.py 迁移）
  - 一个通用结果展示基类 FeatureResultDialog
  - 三个专属结果展示窗口
"""

from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QPoint
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QComboBox, QFormLayout, QApplication,
    QGraphicsDropShadowEffect, QGraphicsOpacityEffect
)
from PySide6.QtGui import QColor, QFont

from desktop_pet.core import config
from desktop_pet.services.api_models import ModelAPI


# ============================================================
#   信息收集弹窗（原样迁移自 ui_chat.py）
# ============================================================

class DivinationDialog(QDialog):
    """占卜信息输入弹窗"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AI占卜 / 运势签")
        self.setFixedSize(350, 400)
        self.setStyleSheet("""
            QDialog { background-color: #F8F4ED; }
            QLabel { color: #4A6F72; font-size: 14px; font-family: 'Microsoft YaHei UI'; font-weight: bold; }
            QLineEdit, QComboBox {
                padding: 6px; border: 1px solid #C4D6D6; border-radius: 6px;
                background-color: white; font-family: 'Microsoft YaHei UI'; color: #333;
            }
            QLineEdit:focus, QComboBox:focus { border: 1px solid #5C888B; }
            QPushButton {
                background-color: #5C888B; color: white; border: none; border-radius: 8px;
                padding: 8px 16px; font-family: 'Microsoft YaHei UI'; font-weight: bold;
            }
            QPushButton:hover { background-color: #4F7A7D; }
            QPushButton:pressed { background-color: #3F6669; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title = QLabel("🔮 开启专属运势")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; margin-bottom: 10px;")
        layout.addWidget(title)

        form_layout = QFormLayout()
        form_layout.setSpacing(12)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("您的称呼（如：王先生/苏姑娘）")
        form_layout.addRow("姓名称呼:", self.name_input)

        self.birth_input = QLineEdit()
        self.birth_input.setPlaceholderText("如：1990年8月15日")
        form_layout.addRow("出生日期:", self.birth_input)

        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["男", "女", "保密"])
        form_layout.addRow("性       别:", self.gender_combo)

        self.focus_input = QLineEdit()
        self.focus_input.setPlaceholderText("如：事业、姻缘、学业、近期烦恼等")
        form_layout.addRow("所求之事:", self.focus_input)

        layout.addLayout(form_layout)

        btn_layout = QHBoxLayout()
        self.submit_btn = QPushButton("开始占卜")
        self.submit_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setStyleSheet("QPushButton { background-color: #E0E0E0; color: #555; } QPushButton:hover { background-color: #D6D6D6; }")
        self.cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.submit_btn)
        layout.addLayout(btn_layout)

    def get_divination_data(self) -> dict:
        return {
            "name": self.name_input.text().strip() or "有缘人",
            "birthdate": self.birth_input.text().strip() or "未知",
            "gender": self.gender_combo.currentText(),
            "focus": self.focus_input.text().strip() or "总体运势"
        }


class BlindBoxDialog(QDialog):
    """诗歌盲盒提示与类型选择弹窗"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("诗歌盲盒抽取")
        self.setFixedSize(320, 250)
        self.setStyleSheet("""
            QDialog { background-color: #F8F4ED; }
            QLabel { color: #4A6F72; font-size: 14px; font-family: 'Microsoft YaHei UI'; font-weight: bold; }
            QComboBox { padding: 6px; border: 1px solid #C4D6D6; border-radius: 6px; background-color: white; font-family: 'Microsoft YaHei UI'; color: #333; }
            QPushButton { background-color: #5C888B; color: white; border: none; border-radius: 8px; padding: 8px 16px; font-family: 'Microsoft YaHei UI'; font-weight: bold; }
            QPushButton:hover { background-color: #4F7A7D; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title = QLabel("🎁 抽取今日专属诗歌盲盒")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; margin-bottom: 5px;")
        layout.addWidget(title)

        desc = QLabel("盲盒内含为不同对象特制的专属诗歌，\n也许会有意想不到的惊喜哦！")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet("font-size: 13px; color: #666; font-weight: normal; margin-bottom: 15px;")
        layout.addWidget(desc)

        form_layout = QFormLayout()
        self.type_combo = QComboBox()
        self.type_combo.addItems(["盲选（完全随机）", "专属情诗（赠恋人）", "专属赠言（赠知己）", "今日运势（给自己）"])
        form_layout.addRow("盲盒类型:", self.type_combo)
        layout.addLayout(form_layout)

        btn_layout = QHBoxLayout()
        self.submit_btn = QPushButton("拆开盲盒")
        self.submit_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setStyleSheet("background-color: #E0E0E0; color: #555;")
        self.cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.submit_btn)
        layout.addLayout(btn_layout)

    def get_box_type(self) -> str:
        return self.type_combo.currentText()


class CustomGreetingDialog(QDialog):
    """AI贺词/誓词定制弹窗"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("专属贺词定制")
        self.setFixedSize(380, 380)
        self.setStyleSheet("""
            QDialog { background-color: #F8F4ED; }
            QLabel { color: #4A6F72; font-size: 14px; font-family: 'Microsoft YaHei UI'; font-weight: bold; }
            QLineEdit, QComboBox { padding: 6px; border: 1px solid #C4D6D6; border-radius: 6px; background-color: white; font-family: 'Microsoft YaHei UI'; color: #333; }
            QPushButton { background-color: #5C888B; color: white; border: none; border-radius: 8px; padding: 8px 16px; font-family: 'Microsoft YaHei UI'; font-weight: bold; }
            QPushButton:hover { background-color: #4F7A7D; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title = QLabel("✍️ AI 贺词定制")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; margin-bottom: 10px;")
        layout.addWidget(title)

        form_layout = QFormLayout()
        form_layout.setSpacing(12)

        self.scene_combo = QComboBox()
        self.scene_combo.addItems(["婚礼誓词/祝福", "长辈寿宴贺词", "金榜题名祝福", "满月/百日宴", "开业大吉贺词"])
        form_layout.addRow("定制场景:", self.scene_combo)

        self.names_input = QLineEdit()
        self.names_input.setPlaceholderText("如：新郎张三、新娘李四，或李爷爷")
        form_layout.addRow("主 角 名:", self.names_input)

        self.elements_input = QLineEdit()
        self.elements_input.setPlaceholderText("如：相识于西湖，喜欢梅花等")
        form_layout.addRow("核心元素:", self.elements_input)

        self.style_combo = QComboBox()
        self.style_combo.addItems(["唯美古风", "庄重典雅", "喜庆热烈", "清新隽永"])
        form_layout.addRow("文字风格:", self.style_combo)

        layout.addLayout(form_layout)

        btn_layout = QHBoxLayout()
        self.submit_btn = QPushButton("开始创作")
        self.submit_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setStyleSheet("background-color: #E0E0E0; color: #555;")
        self.cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.submit_btn)
        layout.addLayout(btn_layout)

    def get_custom_data(self) -> dict:
        return {
            "scene": self.scene_combo.currentText(),
            "names": self.names_input.text().strip() or "未指定名字",
            "elements": self.elements_input.text().strip() or "无特殊元素",
            "style": self.style_combo.currentText()
        }


# ============================================================
#   通用结果展示基类
# ============================================================

class FeatureResultDialog(QDialog):
    """
    通用的功能结果展示窗口基类。
    子类只需实现：
      - _build_loading_content(): 返回 loading 状态下的提示文字/图标
      - _build_result_display(text): 将 API 返回文字渲染到结果区
      - _window_title(): 窗口左上角标题
      - _accent_color(): 主题强调色（十六进制）
    """

    def __init__(self, prompt: str, parent=None):
        super().__init__(parent)
        self.prompt = prompt
        self._drag_pos = None
        self._result_text = ""

        # 窗口属性
        self.setFixedSize(520, 480)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)

        # ---- 创建 API 实例 ----
        self.api = ModelAPI(config.API_KEY, config.BASE_URL, config.MODEL_NAME)

        # ---- 构建 UI ----
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.bg_frame = QFrame(self)
        self.bg_frame.setStyleSheet(f"""
            QFrame {{
                background-color: #1a1a2e;
                border-radius: 16px;
                border: 1px solid {self._accent_color()};
            }}
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(25)
        shadow.setColor(QColor(0, 0, 0, 160))
        shadow.setOffset(0, 6)
        self.bg_frame.setGraphicsEffect(shadow)
        root.addWidget(self.bg_frame)

        self.inner_layout = QVBoxLayout(self.bg_frame)
        self.inner_layout.setContentsMargins(24, 18, 24, 18)
        self.inner_layout.setSpacing(12)

        # -- 顶栏：标题 + 关闭 --
        top = QHBoxLayout()
        title_lbl = QLabel(self._window_title())
        title_lbl.setStyleSheet(f"color: #f0e6d2; font-size: 17px; font-weight: bold; font-family: 'Kaiti', '楷体', serif;")
        close_btn = QPushButton("×")
        close_btn.setFixedSize(26, 26)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet("QPushButton { background: transparent; color: #888; font-size: 18px; border: none; } QPushButton:hover { color: #fff; }")
        close_btn.clicked.connect(self.reject)
        top.addWidget(title_lbl)
        top.addStretch()
        top.addWidget(close_btn)
        self.inner_layout.addLayout(top)

        # -- 分隔线 --
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"background-color: {self._accent_color()}; max-height: 1px; margin: 2px 0;")
        self.inner_layout.addWidget(line)

        # -- 主内容区 --
        self.content_label = QLabel()
        self.content_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_label.setWordWrap(True)
        self.content_label.setStyleSheet("""
            QLabel {
                color: #e5e5e5;
                font-size: 18px;
                font-family: 'Kaiti', '楷体', 'STKaiti', serif;
                line-height: 1.8;
                padding: 16px;
            }
        """)
        self.inner_layout.addWidget(self.content_label, 1)

        # -- 底部按钮区 --
        self.btn_bar = QHBoxLayout()
        self.btn_bar.setSpacing(12)

        self.copy_btn = QPushButton("📋 复制内容")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self._accent_color()}; color: white; border: none;
                border-radius: 8px; padding: 8px 20px; font-family: 'Microsoft YaHei UI'; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {self._accent_hover()}; }}
        """)
        self.copy_btn.clicked.connect(self._copy_result)
        self.copy_btn.hide()  # loading 时隐藏

        self.close_btn_bottom = QPushButton("关闭")
        self.close_btn_bottom.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn_bottom.setStyleSheet("""
            QPushButton {
                background-color: rgba(255,255,255,0.1); color: #aaa; border: 1px solid rgba(255,255,255,0.15);
                border-radius: 8px; padding: 8px 20px; font-family: 'Microsoft YaHei UI';
            }
            QPushButton:hover { background-color: rgba(255,255,255,0.2); color: #fff; }
        """)
        self.close_btn_bottom.clicked.connect(self.reject)

        self.btn_bar.addStretch()
        self.btn_bar.addWidget(self.copy_btn)
        self.btn_bar.addWidget(self.close_btn_bottom)
        self.btn_bar.addStretch()
        self.inner_layout.addLayout(self.btn_bar)

        # 显示 loading
        self._show_loading()

        # 启动 API 调用
        QTimer.singleShot(100, self._call_api)

    # ---------- 子类可覆写 ----------

    def _window_title(self) -> str:
        return "功能结果"

    def _accent_color(self) -> str:
        return "#5c888b"

    def _accent_hover(self) -> str:
        return "#4f7a7d"

    def _loading_text(self) -> str:
        return "正在生成中..."

    def _loading_emoji(self) -> str:
        return "⏳"

    # ---------- 内部逻辑 ----------

    def _show_loading(self):
        """显示 loading 状态，带动态省略号动画"""
        self._loading_dots = 0
        self._loading_base = self._loading_text().rstrip(".")
        self.content_label.setText(
            f"<div style='text-align:center; padding-top: 80px;'>"
            f"<span style='font-size: 48px;'>{self._loading_emoji()}</span><br><br>"
            f"<span style='font-size: 16px; color: #a0a0a0;'>{self._loading_text()}</span>"
            f"</div>"
        )
        self._loading_timer = QTimer(self)
        self._loading_timer.timeout.connect(self._animate_loading)
        self._loading_timer.start(500)

    def _animate_loading(self):
        self._loading_dots = (self._loading_dots + 1) % 4
        dots = "." * self._loading_dots
        self.content_label.setText(
            f"<div style='text-align:center; padding-top: 80px;'>"
            f"<span style='font-size: 48px;'>{self._loading_emoji()}</span><br><br>"
            f"<span style='font-size: 16px; color: #a0a0a0;'>{self._loading_base}{dots}</span>"
            f"</div>"
        )

    def _call_api(self):
        system_prompt = getattr(config, "SYSTEM_PROMPT", "")
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": self.prompt})

        self.api.chat(
            messages=messages,
            on_success=self._on_api_success,
            on_error=self._on_api_error,
            web_search=False,
        )

    def _on_api_success(self, response: dict):
        self._loading_timer.stop()
        self._result_text = self.api.get_response_text(response)
        self._display_result(self._result_text)
        self.copy_btn.show()

    def _on_api_error(self, error_msg: str):
        self._loading_timer.stop()
        self.content_label.setText(
            f"<div style='text-align:center; padding-top: 60px;'>"
            f"<span style='font-size: 36px;'>😔</span><br><br>"
            f"<span style='font-size: 14px; color: #e57373;'>生成失败</span><br>"
            f"<span style='font-size: 12px; color: #999;'>{error_msg}</span>"
            f"</div>"
        )

    def _display_result(self, text: str):
        """将结果文字渲染到 content_label，子类可覆写以自定义排版"""
        formatted = text.replace("\n", "<br>")
        self.content_label.setText(
            f"<div style='text-align: center; line-height: 1.8;'>"
            f"<span style='font-size: 18px; color: #e5e5e5;'>{formatted}</span>"
            f"</div>"
        )

    def _copy_result(self):
        if self._result_text:
            clipboard = QApplication.clipboard()
            clipboard.setText(self._result_text)
            self.copy_btn.setText("✅ 已复制")
            QTimer.singleShot(2000, lambda: self.copy_btn.setText("📋 复制内容"))

    # ---------- 拖拽支持 ----------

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


# ============================================================
#   诗词盲盒 结果展示窗口
# ============================================================

class BlindBoxResultDialog(FeatureResultDialog):
    """诗词盲盒独立结果展示"""

    def _window_title(self) -> str:
        return "🎁 诗歌盲盒"

    def _accent_color(self) -> str:
        return "#c0392b"

    def _accent_hover(self) -> str:
        return "#a93226"

    def _loading_text(self) -> str:
        return "正在拆开盲盒..."

    def _loading_emoji(self) -> str:
        return "🎁"

    def _display_result(self, text: str):
        formatted = text.replace("\n", "<br>")
        self.content_label.setText(
            f"<div style='text-align: center; line-height: 2.0;'>"
            f"<span style='font-size: 14px; color: #e8a87c;'>—— 盲盒诗歌 ——</span><br><br>"
            f"<span style='font-size: 18px; color: #f0e6d2;'>{formatted}</span>"
            f"</div>"
        )


# ============================================================
#   占卜 结果展示窗口
# ============================================================

class DivinationResultDialog(FeatureResultDialog):
    """占卜结果独立展示"""

    def _window_title(self) -> str:
        return "🔮 运势签文"

    def _accent_color(self) -> str:
        return "#8e44ad"

    def _accent_hover(self) -> str:
        return "#7d3c98"

    def _loading_text(self) -> str:
        return "正在摇签问卦..."

    def _loading_emoji(self) -> str:
        return "🔮"

    def _display_result(self, text: str):
        formatted = text.replace("\n", "<br>")
        self.content_label.setText(
            f"<div style='text-align: center; line-height: 2.0;'>"
            f"<span style='font-size: 14px; color: #bb8fce;'>—— 签 文 ——</span><br><br>"
            f"<span style='font-size: 17px; color: #f0e6d2;'>{formatted}</span>"
            f"</div>"
        )


# ============================================================
#   贺词定制 结果展示窗口
# ============================================================

class CustomGreetingResultDialog(FeatureResultDialog):
    """贺词定制结果独立展示"""

    def _window_title(self) -> str:
        return "✍️ 专属贺词"

    def _accent_color(self) -> str:
        return "#d4a574"

    def _accent_hover(self) -> str:
        return "#c49464"

    def _loading_text(self) -> str:
        return "正在挥毫创作..."

    def _loading_emoji(self) -> str:
        return "✍️"

    def _display_result(self, text: str):
        formatted = text.replace("\n", "<br>")
        self.content_label.setText(
            f"<div style='text-align: center; line-height: 2.0;'>"
            f"<span style='font-size: 14px; color: #d4a574;'>—— 贺 词 ——</span><br><br>"
            f"<span style='font-size: 17px; color: #f0e6d2;'>{formatted}</span>"
            f"</div>"
        )
