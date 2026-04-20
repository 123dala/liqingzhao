"""
桌宠主体 UI 类
无边框、背景透明、保持在最顶层
包含：右下角出生、拖拽、重力下落、底部水平漫步、右键菜单与聊天弹窗
"""

from typing import Optional
import os
import json
import random
import traceback

from PySide6.QtCore import Qt, QTimer, QPoint, QPropertyAnimation, QEasingCurve, Signal
from PySide6.QtGui import QMouseEvent, QMovie, QPixmap, QAction, QColor
from PySide6.QtWidgets import QApplication, QLabel, QMenu, QMessageBox, QWidget, QVBoxLayout, QGraphicsDropShadowEffect

from desktop_pet.core import config
from desktop_pet.core.utils import get_base_path
from desktop_pet.services.audio_player import AudioPlayer
from desktop_pet.ui.ui_chat import ChatDialog


class PetLabel(QLabel):
    """桌宠展示层：区分点击 / 拖拽 / 右键菜单"""

    leftClicked = Signal()
    beginDrag = Signal(QPoint)  # global_pos
    dragging = Signal(QPoint)  # global_pos
    endDrag = Signal()
    rightClicked = Signal(QPoint)  # global_pos

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._press_global: Optional[QPoint] = None
        self._drag_started = False
        self._long_press_ready = False
        self._long_press_timer = QTimer(self)
        self._long_press_timer.setSingleShot(True)
        self._long_press_timer.timeout.connect(self._on_long_press_ready)

    def _on_long_press_ready(self) -> None:
        self._long_press_ready = True

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.RightButton:
            self.rightClicked.emit(event.globalPosition().toPoint())
            event.accept()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self._press_global = event.globalPosition().toPoint()
            self._drag_started = False
            self._long_press_ready = False
            self._long_press_timer.start(180)
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._press_global is None:
            super().mouseMoveEvent(event)
            return

        cur = event.globalPosition().toPoint()
        if not self._drag_started:
            moved = (cur - self._press_global).manhattanLength()
            if self._long_press_ready and moved >= 6:
                self._drag_started = True
                self.beginDrag.emit(self._press_global)

        if self._drag_started:
            self.dragging.emit(cur)
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press_global is not None:
            self._long_press_timer.stop()
            if self._drag_started:
                self.endDrag.emit()
            else:
                self.leftClicked.emit()
            self._press_global = None
            event.accept()
            return

        super().mouseReleaseEvent(event)


class BubbleWidget(QWidget):
    """主动发起的科普小气泡"""
    clicked = Signal(str)

    def __init__(self, text: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.text_content = text
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.label.setStyleSheet(
            """
            QLabel {
                background-color: #F8F4ED;
                border: 2px solid #5C888B;
                border-radius: 12px;
                padding: 10px;
                color: #333333;
                font-family: "Microsoft YaHei UI";
                font-size: 13px;
            }
            """
        )
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.label.setGraphicsEffect(shadow)

        layout.addWidget(self.label)

        # 10秒后自动消失
        QTimer.singleShot(10000, self.close)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.text_content)
            self.close()
            event.accept()
        else:
            super().mousePressEvent(event)


class PetWidget(QWidget):
    """桌宠主体窗口"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        # 窗口属性：无边框、透明、保持置顶、不占任务栏
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        # 尺寸与背景
        self.setFixedSize(*config.PET_SIZE)
        self.setStyleSheet("QWidget { background: transparent; }")

        # 移动 / 物理相关
        self.is_moving = False
        self._walk_timer = QTimer(self)
        self._walk_timer.setSingleShot(True)
        self._walk_timer.timeout.connect(self._start_idle_hover)
        self._walk_direction = random.choice([-1, 1])

        self.move_animation: Optional[QPropertyAnimation] = None
        self.fall_animation: Optional[QPropertyAnimation] = None

        # 聊天对话框与主动气泡
        self.chat_dialog: Optional[ChatDialog] = None
        self.bubble: Optional[BubbleWidget] = None
        
        self._bubble_timer = QTimer(self)
        self._bubble_timer.timeout.connect(self._show_random_bubble)
        self._bubble_timer.start(10000)  # 每 10 秒尝试弹一次科普

        # 拖拽状态
        self._dragging = False
        self._drag_offset = QPoint(0, 0)
        
        # 切换角色时的语音播放器
        self.switch_audio_player = AudioPlayer()
        self.switch_audio_player.playback_started.connect(self._on_audio_playback_started)
        self.switch_audio_player.playback_finished.connect(self._on_audio_playback_finished)

        # 状态机
        self.current_state = "IDLE"  # IDLE, SLEEP, SPEAKING
        self._current_scale = 1.0    # 全局缩放因子

        # 初始化
        self._init_position()
        self._init_ui()
        self._start_idle_hover()
        QTimer.singleShot(600, self._maybe_show_setup_hint)

    # ---------- 初始化 ----------

    def _init_position(self) -> None:
        """出生在屏幕右下角"""
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry()
        margin = 40
       
        x = avail.x() + avail.width() - self.width() - margin
        y = avail.y() + avail.height() - self.height() - margin
        self.move(x, y)

    def _init_ui(self) -> None:
        """初始化 UI"""
        self.pet_label = PetLabel(self)
        self.pet_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pet_label.setGeometry(0, 0, self.width(), self.height())
        self.pet_label.setCursor(Qt.CursorShape.PointingHandCursor)

        self.pet_label.leftClicked.connect(self._on_pet_clicked)
        self.pet_label.beginDrag.connect(self._on_begin_drag)
        self.pet_label.dragging.connect(self._on_dragging)
        self.pet_label.endDrag.connect(self._on_end_drag)
        self.pet_label.rightClicked.connect(self._show_context_menu)

        self._load_or_render_pet_avatar()

    def _change_state(self, new_state: str, force: bool = False) -> None:
        """统一的状态机切换入口"""
        if self.current_state == new_state and not force:
            return
            
        self.current_state = new_state
        
        # 停止所有先前的运动和动画
        self._stop_all_motion()
        
        if new_state == "IDLE":
            self._load_or_render_pet_avatar("idle")
            self._start_idle_hover()
        elif new_state == "SLEEP":
            self._start_sleep_sequence()
        elif new_state == "SPEAKING":
            self._load_or_render_pet_avatar("speaking")

    def _start_sleep_sequence(self) -> None:
        """睡眠两阶段：先播一次入睡过渡动画，再循环睡眠动画"""
        # 尝试加载过渡动画 (sleep_start)
        pet_image = getattr(config, "PET_IMAGE", "avatars/liqingzhao.png")
        _BASE_DIR = get_base_path()
        char_base = pet_image.rsplit('.', 1)[0]
        transition_path = os.path.join(_BASE_DIR, f"{char_base}_sleep_start.gif")

        if os.path.exists(transition_path):
            self._load_or_render_pet_avatar("sleep_start")
            movie = self.pet_label.movie()
            if movie:
                # 必须连接 finished 或者通过 frameChanged 监控
                movie.frameChanged.connect(self._on_sleep_enter_frame)
                return

        # 没有过渡动画，直接播放循环睡眠
        self._load_or_render_pet_avatar("sleep")

    def _on_sleep_enter_frame(self, frame_number: int) -> None:
        """过渡动画播完一轮后，切换到循环睡眠动画"""
        movie = self.pet_label.movie()
        if not movie:
            return
            
        fc = movie.frameCount()
        
        # 当到达最后一帧时（或者有些 GIF frameCount 获取不到时，可以在循环重新开始时截断）
        if fc > 0 and frame_number >= fc - 1:
            movie.frameChanged.disconnect(self._on_sleep_enter_frame)
            movie.stop()
            # 仅在仍处于 SLEEP 状态时切换（可能已被唤醒）
            if self.current_state == "SLEEP":
                self._load_or_render_pet_avatar("sleep")

    def _load_or_render_pet_avatar(self, state_name: str = "idle", _skip_display_config: bool = False) -> None:
        """根据状态加载对应的 GIF 或 PNG。如果没有对应状态资源，则回退到默认资源"""
        
        # 清除之前的 movie
        if self.pet_label.movie():
            self.pet_label.movie().stop()
            self.pet_label.setMovie(None)
            
        pet_image = getattr(config, "PET_IMAGE", "avatars/liqingzhao.png")
        # 使用 get_base_path 获取基础路径（兼容打包模式）
        _BASE_DIR = get_base_path()
        # 尝试剥离扩展名，构建 {character_id}_{state_name}.gif (.png) 等格式
        char_base = pet_image.rsplit('.', 1)[0]
        # 如果 pet_image 是 avatars/liqingzhao.png, char_base 会是 avatars/liqingzhao
        
        candidates = [
            os.path.join(_BASE_DIR, f"{char_base}_{state_name}.gif"),
            os.path.join(_BASE_DIR, f"{char_base}_{state_name}.png"),
            os.path.join(_BASE_DIR, f"{state_name}.gif"),
            os.path.join(_BASE_DIR, f"{state_name}.png"),
        ]
        # 如果不是 idle 状态，回退到 idle 动画（没有专属动画时用待机动画代替）
        if state_name != "idle":
            candidates.extend([
                os.path.join(_BASE_DIR, f"{char_base}_idle.gif"),
                os.path.join(_BASE_DIR, f"{char_base}_idle.png"),
            ])
        candidates.extend([
            os.path.join(_BASE_DIR, pet_image.replace('.png', '.gif')),
            os.path.join(_BASE_DIR, pet_image),
        ])
        path = next((p for p in candidates if os.path.exists(p)), None)

        # 读取显示配置
        disp = load_display_config().get(config.CHARACTER_ID, {}).get(state_name, {})
        scale_w = (disp.get("w", 100) / 100.0) * self._current_scale
        scale_h = (disp.get("h", 100) / 100.0) * self._current_scale
        ct = int(disp.get("ct", 0) * self._current_scale)
        cb = int(disp.get("cb", 0) * self._current_scale)
        cl = int(disp.get("cl", 0) * self._current_scale)
        cr = int(disp.get("cr", 0) * self._current_scale)
        offset_x = int(disp.get("x", 0) * self._current_scale)
        offset_y = int(disp.get("y", 0) * self._current_scale)

        if path and path.lower().endswith(".gif"):
            movie = QMovie(path)
            # 读取 GIF 原始尺寸，按比例缩放到 PET_SIZE 范围内
            movie.jumpToFrame(0)
            original_size = movie.currentImage().size()
            if original_size.width() > 0 and original_size.height() > 0:
                from PySide6.QtCore import QSize
                target = QSize(config.PET_SIZE[0], config.PET_SIZE[1])
                base_scaled = original_size.scaled(target, Qt.AspectRatioMode.KeepAspectRatio)
                # 应用独立宽高缩放
                final_w = int(base_scaled.width() * scale_w)
                final_h = int(base_scaled.height() * scale_h)
                movie.setScaledSize(QSize(final_w, final_h))
                # 裁剪 + 底部中心锚点
                vis_w = max(10, final_w - cl - cr)
                vis_h = max(10, final_h - ct - cb)
                old_bottom_center_x = self.x() + self.width() // 2
                old_bottom = self.y() + self.height()
                self.setFixedSize(vis_w, vis_h)
                self.pet_label.setGeometry(-cl, -ct, final_w, final_h)
                new_x = old_bottom_center_x - vis_w // 2 + offset_x
                new_y = old_bottom - vis_h + offset_y
                self.move(new_x, new_y)
            else:
                movie.setScaledSize(self.size())
            self.pet_label.setMovie(movie)
            self.pet_label.setStyleSheet("background: transparent;")
            movie.start()
            return

        if path and path.lower().endswith(".png"):
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    int(config.PET_SIZE[0] * self._current_scale),
                    int(config.PET_SIZE[1] * self._current_scale),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.setFixedSize(scaled.width(), scaled.height())
                self.pet_label.setGeometry(0, 0, scaled.width(), scaled.height())
                self.pet_label.setPixmap(scaled)
                self.pet_label.setStyleSheet("background: transparent;")
                return

        # 占位：半透明青绿色圆形 + “清”
        size = min(self.width(), self.height())
        radius = size // 2
        
        # 根据状态显示不同的字
        fallback = getattr(config, "FALLBACK_TEXT", "清照")
        state_text_map = {
            "idle": fallback,
            "speaking": fallback,
            "sleep": "Zzz"
        }
        text = state_text_map.get(state_name, fallback)
        
        self.pet_label.setText(text)
        theme = getattr(config, "THEME_COLOR", "rgba(92, 170, 172, 180)")
        self.pet_label.setStyleSheet(
            f"""
            QLabel {{
                background-color: {theme};
                border-radius: {radius}px;
                color: rgba(255, 255, 255, 235);
                font-size: 30px;
                font-weight: 700;
                font-family: "Microsoft YaHei UI", "Microsoft YaHei", "SimSun";
                letter-spacing: 2px;
            }}
            """
        )

    # ---------- 底部水平漫步 ----------

   # ---------- 平滑漫游与吸附逻辑 ----------
    def _start_idle_hover(self) -> None:
        """平滑的随机呼吸/漫游（待机状态）"""
        if self.chat_dialog or self._dragging:
            return

        cur = self.pos()
        avail = QApplication.primaryScreen().availableGeometry()
        
        # 产生一个微小的随机偏移，模拟“呼吸”或“漂浮” (小范围内缓慢移动)
        dx = random.randint(-15, 15)
        dy = random.randint(-20, 20)
        
        # 严格的边界检测：确保桌宠加上自身的宽高绝对不会超出屏幕范围
        target_x = max(avail.x(), min(avail.x() + avail.width() - self.width(), cur.x() + dx))
        target_y = max(avail.y(), min(avail.y() + avail.height() - self.height(), cur.y() + dy))
        
        self.move_animation = QPropertyAnimation(self, b"pos")
        # 移动时间设长一些（2~4秒），显得非常平滑缓慢，拒绝抽搐
        self.move_animation.setDuration(random.randint(2000, 4000))
        self.move_animation.setStartValue(cur)
        self.move_animation.setEndValue(QPoint(target_x, target_y))
        # 使用 InOutSine 曲线，类似于自然呼吸的丝滑感
        self.move_animation.setEasingCurve(QEasingCurve.Type.InOutSine)
        self.move_animation.finished.connect(self._start_idle_hover)
        self.move_animation.start()

    def _stop_all_motion(self) -> None:
        """停止所有运动"""
        if self.move_animation:
            self.move_animation.stop()
        self.is_moving = False

    def _on_begin_drag(self, press_global: QPoint) -> None:
        self._stop_all_motion()
        self._dragging = True
        self._drag_offset = press_global - self.frameGeometry().topLeft()
        self.pet_label.setCursor(Qt.CursorShape.ClosedHandCursor)

    def _on_dragging(self, global_pos: QPoint) -> None:
        if not self._dragging:
            return

        target = global_pos - self._drag_offset
        avail = QApplication.primaryScreen().availableGeometry()
        # 拖拽时也进行严格的边界限制
        x = max(avail.x(), min(avail.x() + avail.width() - self.width(), target.x()))
        y = max(avail.y(), min(avail.y() + avail.height() - self.height(), target.y()))
        self.move(x, y)

    def _on_end_drag(self) -> None:
        if not self._dragging:
            return
        self._dragging = False
        self.pet_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_edge_snap()

    def _apply_edge_snap(self) -> None:
        """松开鼠标后，如果在屏幕边缘，平滑吸附过去"""
        cur = self.pos()
        avail = QApplication.primaryScreen().availableGeometry()
        
        # 计算距离左右边缘的距离
        dist_left = cur.x() - avail.x()
        dist_right = (avail.x() + avail.width()) - (cur.x() + self.width())
        
        target_x = cur.x()
        snap_threshold = 80  # 距离边缘 80px 以内触发吸附
        
        if dist_left < snap_threshold:
            target_x = avail.x()
        elif dist_right < snap_threshold:
            target_x = avail.x() + avail.width() - self.width()
            
        if target_x != cur.x():
            self._stop_all_motion()
            self.move_animation = QPropertyAnimation(self, b"pos")
            self.move_animation.setDuration(300) # 吸附动画较快 (300毫秒)
            self.move_animation.setStartValue(cur)
            self.move_animation.setEndValue(QPoint(target_x, cur.y()))
            self.move_animation.setEasingCurve(QEasingCurve.Type.OutQuad)
            
            self.move_animation.finished.connect(lambda: self._change_state("IDLE"))
            self.move_animation.start()
        else:
            # 如果不在边缘附近，直接开始待机呼吸动画
            self._change_state("IDLE")
            
    # ---------- 主动气泡与科普 ----------

    def _show_random_bubble(self) -> None:
        if self.chat_dialog is not None and self.chat_dialog.isVisible():
            return  # 正在聊天时不弹气泡
        if self.bubble is not None and self.bubble.isVisible():
            return
        if self.current_state == "SLEEP":
            # 睡眠时不弹气泡
            return
            
        questions = getattr(config, "BUBBLE_QUESTIONS", [
            "你好，有什么想聊的吗？",
        ])
        text = random.choice(questions)
        
        self.bubble = BubbleWidget(text)
        self.bubble.setMaximumWidth(250)  # 限制最大宽度，防止单行过长
        self.bubble.clicked.connect(self._on_bubble_clicked)
        
        # 定位在桌宠上方偏右
        pet_pos = self.pos()
        self.bubble.adjustSize()
        bx = pet_pos.x() + self.width() // 2
        by = pet_pos.y() - self.bubble.height() + 20
        
        # 防止气泡超出屏幕边界
        avail = QApplication.primaryScreen().availableGeometry()
        bx = max(avail.x(), min(bx, avail.x() + avail.width() - self.bubble.width()))
        by = max(avail.y(), min(by, avail.y() + avail.height() - self.bubble.height()))
        
        self.bubble.move(bx, by)
        self.bubble.show()

    def _update_bubble_position(self) -> None:
        """根据桌宠当前位置更新气泡位置"""
        if self.bubble is None or not self.bubble.isVisible():
            return
        pet_pos = self.pos()
        bx = pet_pos.x() + self.width() // 2
        by = pet_pos.y() - self.bubble.height() + 20
        
        avail = QApplication.primaryScreen().availableGeometry()
        bx = max(avail.x(), min(bx, avail.x() + avail.width() - self.bubble.width()))
        by = max(avail.y(), min(by, avail.y() + avail.height() - self.bubble.height()))
        self.bubble.move(bx, by)

    def moveEvent(self, event) -> None:
        """桌宠移动时，气泡跟随"""
        super().moveEvent(event)
        self._update_bubble_position()

    def _on_bubble_clicked(self, text: str) -> None:
        self._stop_all_motion()
        self._show_chat_dialog(initial_text=text, as_assistant_question=True)

    # ---------- 点击与聊天 ----------

    def _on_pet_clicked(self) -> None:
        """左键单击：停止移动，呼出聊天框"""
        if self.current_state == "SLEEP":
            # 睡眠状态点击唤醒
            self._change_state("IDLE")
            return
            
        self._stop_all_motion()
        if self.bubble:
            self.bubble.close()
        self._show_chat_dialog()

    def _show_chat_dialog(self, initial_text: str = "", as_assistant_question: bool = False) -> None:
        if self.chat_dialog is not None and self.chat_dialog.isVisible():
            # 回到前台
            self.chat_dialog.raise_()
            self.chat_dialog.activateWindow()
            if initial_text:
                if as_assistant_question:
                    self.chat_dialog._on_new_chat(initial_assistant_message=initial_text)
                else:
                    self.chat_dialog.input_bar.input_field.setText(initial_text)
            return

        try:
            self.chat_dialog = ChatDialog(None)
            self.chat_dialog.closed.connect(self._on_chat_closed)
            
            # 连接语音播放状态以支持说话动画
            self.chat_dialog.audio_player.playback_started.connect(self._on_audio_playback_started)
            self.chat_dialog.audio_player.playback_finished.connect(self._on_audio_playback_finished)

            pet_pos = self.pos()
            dialog_x = pet_pos.x() + self.width() + 10
            dialog_y = pet_pos.y()

            pet_center = self.frameGeometry().center()
            screen = QApplication.screenAt(pet_center) or QApplication.primaryScreen()
            screen_geo = screen.availableGeometry()

            if dialog_x + self.chat_dialog.width() > screen_geo.x() + screen_geo.width():
                dialog_x = pet_pos.x() - self.chat_dialog.width() - 10
            if dialog_x < screen_geo.x():
                dialog_x = screen_geo.x() + max(0, (screen_geo.width() - self.chat_dialog.width()) // 2)

            if dialog_y + self.chat_dialog.height() > screen_geo.y() + screen_geo.height():
                dialog_y = screen_geo.y() + screen_geo.height() - self.chat_dialog.height()
            if dialog_y < screen_geo.y():
                dialog_y = screen_geo.y()

            self.chat_dialog.move(dialog_x, dialog_y)
            self.chat_dialog.show()
            self.chat_dialog.raise_()
            self.chat_dialog.activateWindow()
            self.chat_dialog.input_bar.input_field.setFocus()
            
            if initial_text:
                if as_assistant_question:
                    self.chat_dialog._on_new_chat(initial_assistant_message=initial_text)
                else:
                    self.chat_dialog.input_bar.input_field.setText(initial_text)
        except Exception as exc:
            self.chat_dialog = None
            error_details = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            QMessageBox.critical(
                self,
                "聊天窗口打开失败",
                f"创建聊天窗口时发生错误：\n{error_details}",
            )

    def _maybe_show_setup_hint(self) -> None:
        if config.has_llm_config():
            return

        QMessageBox.information(
            self,
            "Setup needed",
            (
                "Chat is not configured yet.\n\n"
                "To enable full chat and TTS features:\n"
                "1. Copy api_keys.example.env to api_keys.env\n"
                "2. Fill in your API keys\n"
                "3. Put api_keys.env next to main.py, in .local, or next to the packaged app\n"
                "4. Restart the app\n\n"
                "The pet window can still start without these keys."
            ),
        )
        return

        """

        QMessageBox.information(
            self,
            "首次使用提示",
            (
                "当前未检测到可用的聊天配置。\n\n"
                "如果你是最终使用者：\n"
                "1. 把 api_keys.env 放到 main.app 同一文件夹\n"
                "2. 重新打开应用即可使用\n\n"
                "也可以双击桌宠打开聊天窗口，点击右上角“设置”手动填写。"
            ),
        )

        """

    def _on_chat_closed(self) -> None:
        self.chat_dialog = None
        if self.current_state == "SPEAKING":
            self._change_state("IDLE")

    def _on_audio_playback_started(self) -> None:
        if self.current_state == "IDLE":
            self._change_state("SPEAKING")
            
    def _on_audio_playback_finished(self) -> None:
        if self.current_state == "SPEAKING":
            self._change_state("IDLE")

    # ---------- 右键菜单 ----------

    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu()
        menu.setStyleSheet(
            """
            QMenu {
                background-color: #F8F4ED;
                border: 1px solid rgba(92, 136, 139, 140);
                border-radius: 10px;
                padding: 6px;
                font-family: "Microsoft YaHei UI", "Microsoft YaHei", "SimSun";
                font-size: 12px;
            }
            QMenu::item {
                padding: 8px 16px;
                border-radius: 8px;
            }
            QMenu::item:selected {
                background-color: rgba(92, 136, 139, 35);
            }
            """
        )

        size_menu = menu.addMenu("调整大小")
        action_mini = size_menu.addAction("迷你")
        action_small = size_menu.addAction("小")
        action_normal = size_menu.addAction("正常")
        action_large = size_menu.addAction("大")

        action_sleep = QAction("睡觉", self)
        switch_action = QAction("🔄 切换人物", self)
        about_action = QAction("关于", self)
        exit_action = QAction("退出程序", self)

        # 缩放逻辑
        def resize_pet(factor: float):
            self._current_scale = factor
            # 重新渲染以适应新大小
            self._load_or_render_pet_avatar(self.current_state.lower())

        action_mini.triggered.connect(lambda: resize_pet(0.5))
        action_small.triggered.connect(lambda: resize_pet(0.75))
        action_normal.triggered.connect(lambda: resize_pet(1.0))
        action_large.triggered.connect(lambda: resize_pet(1.5))

        # 行为逻辑
        def on_sleep():
            if self.current_state == "SLEEP":
                self._change_state("IDLE")
            else:
                self._change_state("SLEEP")

        def on_switch_character():
            from desktop_pet.ui.ui_character_select import CharacterSelectWindow
            self._switch_window = CharacterSelectWindow()
            self._switch_window.character_selected.connect(self._apply_character_switch)
            self._switch_window.show()

        def on_about() -> None:
            QMessageBox.information(None, "关于", f"{config.APP_NAME}\n{config.CHAT_TITLE}。")

        def on_exit() -> None:
            QApplication.instance().quit()

        action_sleep.triggered.connect(on_sleep)
        switch_action.triggered.connect(on_switch_character)
        about_action.triggered.connect(on_about)
        exit_action.triggered.connect(on_exit)

        if self.current_state == "SLEEP":
            action_sleep.setText("唤醒")
        menu.addAction(action_sleep)
        menu.addSeparator()
        menu.addAction(switch_action)
        menu.addSeparator()
        
        menu.addAction(about_action)
        menu.addSeparator()
        menu.addAction(exit_action)
        menu.exec(global_pos)

    def _apply_character_switch(self, character_id: str) -> None:
        """运行时切换角色：更新配置、刷新桌宠外观、关闭旧聊天"""
        # 关闭旧聊天窗口
        if self.chat_dialog is not None:
            self.chat_dialog.close()
            self.chat_dialog = None

        # 关闭气泡
        if self.bubble is not None:
            self.bubble.close()
            self.bubble = None

        # 切换配置
        config.set_character(character_id)

        # 刷新桌宠外观
        self.setFixedSize(*config.PET_SIZE)
        self.pet_label.setGeometry(0, 0, self.width(), self.height())
        self._change_state("IDLE", force=True)
        self.play_switch_quote()

    def play_switch_quote(self) -> None:
        """播放当前角色的专属台词"""
        if not getattr(config, "ENABLE_SWITCH_QUOTE", True):
            return
            
        quote = getattr(config, "SWITCH_QUOTE", "")
        if quote:
            self.switch_audio_player.toggle_play(quote)


# ========== 显示配置加载/保存 ==========
_DISPLAY_CONFIG_PATH = os.path.join(get_base_path(), "display_config.json")

def load_display_config() -> dict:
    """加载显示配置 JSON"""
    if os.path.exists(_DISPLAY_CONFIG_PATH):
        try:
            with open(_DISPLAY_CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

