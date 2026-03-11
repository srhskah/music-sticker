import subprocess
import sys
import os
from PyQt5.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu, QAction, QDialog, QLabel, QLineEdit, QPushButton, QFileDialog, QVBoxLayout, QHBoxLayout, QCheckBox, QComboBox, QSpinBox, QMessageBox, QToolTip
from PyQt5.QtCore import Qt, QTimer, QPoint, QSize, QUrl
from PyQt5.QtGui import QIcon, QFont, QPixmap, QMovie, QImage, QFontDatabase
from PIL import Image
import winsound
import numpy as np
from scipy.io.wavfile import write

# 设置默认字体，避免字体警告
# try:
#     QFontDatabase.addApplicationFont('.')
# except:
#     pass

def pil_to_qimage(im):
    if im.mode == "RGB":
        r, g, b = im.split()
        im = Image.merge("RGB", (b, g, r))
    elif im.mode == "RGBA":
        r, g, b, a = im.split()
        im = Image.merge("RGBA", (b, g, r, a))
    elif im.mode == "L":
        im = im.convert("RGBA")
    im2 = im.convert("RGBA")
    data = im2.tobytes("raw", "RGBA")
    qim = QImage(data, im.size[0], im.size[1], QImage.Format_ARGB32)
    return qim

class StickerWindow(QWidget):
    def __init__(self, app=None):
        super().__init__()
        self.app = app
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setGeometry(100, 100, 200, 200)
        self.label = QLabel("贴纸内容", self)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: black; background-color: rgba(255, 255, 255, 180); border: 1px solid black;")
        self.label.setFont(QFont("Arial", 12))
        self.label.resize(200, 200)
        self.show()
        self.sound_file = 'beep1.wav'  # 默认音效
        self.click_count = 0
        self.image_path = None
        self.dragging = False
        self.dragged = False
        self.offset = QPoint()
        self.movie = None
        self.timer = None
        self.frames = []
        self.current_frame = 0
        self.resizing = False
        self.resize_dir = None
        self.media_player = None
        self.setAcceptDrops(True)
        self.has_border = True
        self.transparent_bg = True
        self.update_display()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            dir = self.is_in_edge(event.pos())
            if dir:
                self.resizing = True
                self.resize_dir = dir
                self.offset = event.pos()
                self.shift_pressed = event.modifiers() & Qt.ShiftModifier
                self.aspect_ratio = self.width() / self.height()
            else:
                self.dragged = False
                self.dragging = True
                self.offset = event.pos()
        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.pos())

    def mouseMoveEvent(self, event):
        if self.resizing:
            self.resize_window(event)
        elif self.dragging:
            self.dragged = True
            self.move(event.globalPos() - self.offset)
        else:
            dir = self.is_in_edge(event.pos())
            if dir:
                self.set_cursor(dir)
            else:
                self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.resizing:
                self.resizing = False
                self.resize_dir = None
            elif self.dragging:
                self.dragging = False
                if not self.dragged:
                    self.play_sound()

    def is_in_edge(self, pos):
        margin = 10
        x, y = pos.x(), pos.y()
        w, h = self.width(), self.height()
        if x < margin and y < margin:
            return 'top-left'
        elif x > w - margin and y < margin:
            return 'top-right'
        elif x < margin and y > h - margin:
            return 'bottom-left'
        elif x > w - margin and y > h - margin:
            return 'bottom-right'
        elif x < margin:
            return 'left'
        elif x > w - margin:
            return 'right'
        elif y < margin:
            return 'top'
        elif y > h - margin:
            return 'bottom'
        return None

    def set_cursor(self, dir):
        if dir in ['left', 'right']:
            self.setCursor(Qt.SizeHorCursor)
        elif dir in ['top', 'bottom']:
            self.setCursor(Qt.SizeVerCursor)
        elif dir in ['top-left', 'bottom-right']:
            self.setCursor(Qt.SizeFDiagCursor)
        elif dir in ['top-right', 'bottom-left']:
            self.setCursor(Qt.SizeBDiagCursor)

    def resize_window(self, event):
        dx = event.globalPos().x() - self.mapToGlobal(self.offset).x()
        dy = event.globalPos().y() - self.mapToGlobal(self.offset).y()
        new_w = self.width()
        new_h = self.height()
        new_x = self.x()
        new_y = self.y()
        
        if self.shift_pressed and hasattr(self, 'aspect_ratio'):
            # 等比例缩放
            if 'left' in self.resize_dir or 'right' in self.resize_dir:
                new_w = self.width() + (dx if 'right' in self.resize_dir else -dx)
                new_h = int(new_w / self.aspect_ratio)
                if 'left' in self.resize_dir:
                    new_x = self.x() + (self.width() - new_w)
            elif 'top' in self.resize_dir or 'bottom' in self.resize_dir:
                new_h = self.height() + (dy if 'bottom' in self.resize_dir else -dy)
                new_w = int(new_h * self.aspect_ratio)
                if 'top' in self.resize_dir:
                    new_y = self.y() + (self.height() - new_h)
            else:  # 角落拖拽
                scale_w = self.width() + dx if 'right' in self.resize_dir else self.width() - dx
                scale_h = scale_w / self.aspect_ratio
                if 'bottom' in self.resize_dir:
                    new_h = scale_h
                else:
                    new_h = scale_h
                    new_y = self.y() + (self.height() - new_h)
                new_w = scale_w
                if 'left' in self.resize_dir:
                    new_x = self.x() + (self.width() - new_w)
        else:
            # 自由缩放
            if 'left' in self.resize_dir:
                new_w -= dx
                new_x += dx
            elif 'right' in self.resize_dir:
                new_w += dx
            if 'top' in self.resize_dir:
                new_h -= dy
                new_y += dy
            elif 'bottom' in self.resize_dir:
                new_h += dy
        
        if new_w < 50: new_w = 50
        if new_h < 50: new_h = 50
        self.setGeometry(new_x, new_y, new_w, new_h)
        self.label.resize(new_w, new_h)
        self.update_display()

    def play_sound(self):
        if self.sound_file and os.path.exists(self.sound_file):
            try:
                if self.sound_file.lower().endswith('.wav'):
                    winsound.PlaySound(self.sound_file, winsound.SND_FILENAME | winsound.SND_ASYNC)
                else:
                    subprocess.call(['cmd', '/c', 'start', '""', self.sound_file])
            except Exception as e:
                QMessageBox.warning(self.app, "播放失败", f"无法播放音频文件: {str(e)}")
                winsound.Beep(800, 200)
        else:
            # 默认音效：系统beep
            winsound.Beep(800, 200)

    def show_context_menu(self, pos):
        menu = QMenu(self)
        if self.app:
            edit_action = QAction("编辑", self)
            edit_action.triggered.connect(self.app.editor.show)
            menu.addAction(edit_action)
            border_action = QAction("隐藏边框" if self.has_border else "显示边框", self)
            border_action.triggered.connect(self.toggle_border)
            menu.addAction(border_action)
            transparent_action = QAction("透明背景" if self.transparent_bg else "白色背景", self)
            transparent_action.triggered.connect(self.toggle_transparent)
            menu.addAction(transparent_action)
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close_app)
        menu.addAction(exit_action)
        menu.exec_(self.mapToGlobal(pos))

    def close_app(self):
        QApplication.quit()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close_app()

    def update_display(self):
        # Stop previous animations
        if self.movie:
            self.movie.stop()
            self.movie = None
        if self.timer:
            self.timer.stop()
            self.timer = None
        self.frames = []
        self.current_frame = 0

        # Set label style
        border = "border: none;" if not self.has_border else "border: 1px solid black;"
        bg = "background-color: transparent;" if not self.transparent_bg else "background-color: rgba(255, 255, 255, 180);"
        self.label.setStyleSheet(f"color: black; {bg} {border}")

        if self.image_path and os.path.exists(self.image_path):
            ext = os.path.splitext(self.image_path)[1].lower()
            if ext == '.gif':
                self.movie = QMovie(self.image_path)
                self.movie.setScaledSize(self.label.size())
                self.label.setMovie(self.movie)
                self.movie.start()
                self.label.setText("")
            elif ext == '.png':
                try:
                    im = Image.open(self.image_path)
                    if im.n_frames > 1:
                        # APNG
                        self.frames = []
                        for i in range(im.n_frames):
                            im.seek(i)
                            self.frames.append(im.copy())
                        self.current_frame = 0
                        duration = im.info.get('duration', 100)  # default 100ms
                        self.timer = QTimer(self)
                        self.timer.timeout.connect(self.next_frame)
                        self.timer.start(duration)
                        self.next_frame()
                        self.label.setText("")
                    else:
                        # Static PNG
                        pixmap = QPixmap(self.image_path)
                        self.label.setPixmap(pixmap.scaled(self.width(), self.height(), Qt.KeepAspectRatio))
                        self.label.setText("")
                except Exception as e:
                    # Fallback to QPixmap
                    pixmap = QPixmap(self.image_path)
                    self.label.setPixmap(pixmap.scaled(self.width(), self.height(), Qt.KeepAspectRatio))
                    self.label.setText("")
            else:
                # Other images
                pixmap = QPixmap(self.image_path)
                self.label.setPixmap(pixmap.scaled(self.width(), self.height(), Qt.KeepAspectRatio))
                self.label.setText("")
        else:
            self.label.setPixmap(QPixmap())  # clear pixmap
            self.label.setText(self.label.text() or "贴纸内容")

    def mouseDoubleClickEvent(self, event):
        if not self.label.text().strip() and not self.image_path:
            self.select_image()

    def toggle_border(self):
        self.has_border = not self.has_border
        self.update_display()

    def toggle_transparent(self):
        self.transparent_bg = not self.transparent_bg
        self.update_display()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                file = url.toLocalFile()
                ext = os.path.splitext(file)[1].lower()
                if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.gif', '.wav', '.mp3', '.m4a', '.flac', '.ogg']:
                    event.accept()
                    return
        event.ignore()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            file = url.toLocalFile()
            ext = os.path.splitext(file)[1].lower()
            if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.gif']:
                self.image_path = file
                self.update_display()
                event.accept()
                return
            elif ext in ['.wav', '.mp3', '.m4a', '.flac', '.ogg']:
                self.sound_file = file
                # 显示提示信息
                from PyQt5.QtWidgets import QToolTip
                QToolTip.showText(self.mapToGlobal(self.rect().center()), f"已设置音效: {os.path.basename(file)}", self)
                event.accept()
                return
        event.ignore()

    def next_frame(self):
        if self.frames:
            frame = self.frames[self.current_frame]
            qim = pil_to_qimage(frame)
            pixmap = QPixmap.fromImage(qim)
            self.label.setPixmap(pixmap.scaled(self.width(), self.height(), Qt.KeepAspectRatio))
            self.current_frame = (self.current_frame + 1) % len(self.frames)

class TrayIcon(QSystemTrayIcon):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setIcon(QIcon('music_sticker.ico') if os.path.exists('music_sticker.ico') else QIcon())  # 设置图标文件
        self.setToolTip("音乐贴纸")
        menu = QMenu()
        show_action = QAction("显示管理界面", self)
        show_action.triggered.connect(self.show_editor)
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.app.quit)
        menu.addAction(show_action)
        menu.addAction(exit_action)
        self.setContextMenu(menu)
        self.activated.connect(self.on_activated)

    def on_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_editor()

    def show_editor(self):
        self.app.editor.show()

class StickerApp(QApplication):
    def __init__(self, argv):
        super().__init__(argv)
        self.generate_sounds()
        self.sticker = StickerWindow(self)
        self.tray = TrayIcon(self)
        self.editor = EditorDialog(self.sticker)
        self.setQuitOnLastWindowClosed(False)
        self.tray.show()

    def generate_sounds(self):
        sample_rate = 44100
        duration = 0.5
        # 简单音效：文件名和频率
        simple_sounds = [
            ('beep1.wav', 800),
            ('beep2.wav', 1000),
            ('beep3.wav', 1200),
            ('dog.wav', 400),
            ('hamster.wav', 1500),
        ]
        for filename, frequency in simple_sounds:
            self.generate_tone(filename, frequency, duration, sample_rate)

        # 复杂音效
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        # cat.wav - 高频短促
        frequency1 = 800
        frequency2 = 1000
        wave1 = np.sin(frequency1 * 2 * np.pi * t[:len(t)//2])
        wave2 = np.sin(frequency2 * 2 * np.pi * t[len(t)//2:])
        wave = np.concatenate([wave1, wave2])
        wave = (wave * 32767).astype(np.int16)
        write('cat.wav', sample_rate, wave)
        # chicken.wav - 重复咯咯
        frequency = 600
        wave = np.tile(np.sin(frequency * 2 * np.pi * t[:len(t)//4]), 4)
        wave = (wave * 32767).astype(np.int16)
        write('chicken.wav', sample_rate, wave)

    def generate_tone(self, filename, frequency, duration=0.5, sample_rate=44100):
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        wave = np.sin(frequency * 2 * np.pi * t)
        wave = (wave * 32767).astype(np.int16)
        write(filename, sample_rate, wave)

class EditorDialog(QDialog):
    def __init__(self, sticker):
        super().__init__()
        self.sticker = sticker
        self.setWindowTitle("贴纸管理")
        self.layout = QVBoxLayout()
        self.text_edit = QLineEdit(self.sticker.label.text())
        self.layout.addWidget(QLabel("贴纸内容:"))
        self.layout.addWidget(self.text_edit)
        self.image_label = QLabel("当前图片: " + (self.sticker.image_path or "无"))
        self.layout.addWidget(self.image_label)
        self.select_image_btn = QPushButton("选择图片文件")
        self.select_image_btn.clicked.connect(lambda: self.select_image())
        self.layout.addWidget(self.select_image_btn)
        # 最近图片
        self.layout.addWidget(QLabel("最近图片:"))
        self.recent_image_combo = QComboBox()
        self.recent_image_combo.currentTextChanged.connect(self.on_recent_image_selected)
        self.layout.addWidget(self.recent_image_combo)
        # 大小设置
        size_layout = QHBoxLayout()
        size_layout.addWidget(QLabel("宽度:"))
        self.width_sb = QSpinBox()
        self.width_sb.setRange(50, 1000)
        self.width_sb.setValue(self.sticker.width())
        size_layout.addWidget(self.width_sb)
        size_layout.addWidget(QLabel("高度:"))
        self.height_sb = QSpinBox()
        self.height_sb.setRange(50, 1000)
        self.height_sb.setValue(self.sticker.height())
        size_layout.addWidget(self.height_sb)
        self.layout.addLayout(size_layout)
        # 设置
        # self.hide_border_cb = QCheckBox("隐藏边框")
        # self.hide_border_cb.setEnabled(bool(self.sticker.image_path))
        # self.layout.addWidget(self.hide_border_cb)
        # self.transparent_bg_cb = QCheckBox("透明背景")
        # self.layout.addWidget(self.transparent_bg_cb)
        # 音效
        self.layout.addWidget(QLabel("选择音效:"))
        self.sound_combo = QComboBox()
        sounds = ['默认', 'beep1.wav', 'beep2.wav', 'beep3.wav', 'cat.wav', 'dog.wav', 'chicken.wav', 'hamster.wav','squeak_1.wav','squeak_2.wav']
        self.sound_combo.addItems(sounds)
        current = self.sticker.sound_file if self.sticker.sound_file in sounds else '默认'
        self.sound_combo.setCurrentText(current)
        self.layout.addWidget(self.sound_combo)
        # 最近音频
        self.layout.addWidget(QLabel("最近音频:"))
        self.recent_sound_combo = QComboBox()
        self.recent_sound_combo.currentTextChanged.connect(self.on_recent_sound_selected)
        self.layout.addWidget(self.recent_sound_combo)
        self.sound_label = QLabel("当前音效: " + (self.sticker.sound_file or "默认"))
        self.layout.addWidget(self.sound_label)
        self.select_sound_btn = QPushButton("浏览音效文件")
        self.select_sound_btn.clicked.connect(lambda: self.select_sound())
        self.layout.addWidget(self.select_sound_btn)
        # 拖拽区域
        self.drop_label = QLabel("拖拽图片或音频文件到这里")
        self.drop_label.setAcceptDrops(True)
        self.drop_label.setStyleSheet("border: 2px dashed gray; padding: 10px;")
        self.layout.addWidget(self.drop_label)
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save)
        self.layout.addWidget(self.save_btn)
        self.setLayout(self.layout)
        self.recent_images = []
        self.recent_sounds = []
        self.update_recent_combos()
        self.drop_label.dragEnterEvent = self.dragEnterEvent
        self.drop_label.dropEvent = self.dropEvent

    def select_sound(self, file=None):
        try:
            if file is None:
                file, _ = QFileDialog.getOpenFileName(self, "选择音效文件", "", "Audio Files (*.wav *.mp3 *.m4a *.flac *.ogg);;WAV Files (*.wav);;MP3 Files (*.mp3);;M4A Files (*.m4a);;FLAC Files (*.flac);;OGG Files (*.ogg);;All Files (*)")
            if file:
                self.sticker.sound_file = file
                self.sound_label.setText("当前音效: " + file)
                if file not in self.recent_sounds:
                    self.recent_sounds.insert(0, file)
                    self.recent_sounds = self.recent_sounds[:5]
                    self.update_recent_combos()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"选择音效文件失败: {str(e)}")

    def select_image(self, file=None):
        try:
            if file is None:
                file, _ = QFileDialog.getOpenFileName(self, "选择图片文件", "", "Images (*.png *.jpg *.jpeg *.bmp *.gif)")
            if file:
                self.sticker.image_path = file
                self.image_label.setText("当前图片: " + file)
                # self.hide_border_cb.setEnabled(True)
                if file not in self.recent_images:
                    self.recent_images.insert(0, file)
                    self.recent_images = self.recent_images[:5]
                    self.update_recent_combos()
                self.sticker.update_display()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"选择图片文件失败: {str(e)}")

    def on_recent_image_selected(self, text):
        if text:
            self.sticker.image_path = text
            self.image_label.setText("当前图片: " + text)
            # self.hide_border_cb.setEnabled(True)
            self.sticker.update_display()

    def on_recent_sound_selected(self, text):
        if text:
            self.sticker.sound_file = text
            self.sound_label.setText("当前音效: " + text)

    def update_recent_combos(self):
        self.recent_image_combo.clear()
        self.recent_image_combo.addItems(self.recent_images)
        self.recent_sound_combo.clear()
        self.recent_sound_combo.addItems(self.recent_sounds)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            file = url.toLocalFile()
            ext = os.path.splitext(file)[1].lower()
            if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.gif']:
                self.select_image(file)
            elif ext in ['.wav', '.mp3', '.m4a', '.flac', '.ogg']:
                self.select_sound(file)
        event.accept()

    def save(self):
        self.sticker.label.setText(self.text_edit.text())
        # 应用大小
        width = self.width_sb.value()
        height = self.height_sb.value()
        self.sticker.resize(width, height)
        self.sticker.label.resize(width, height)
        # 应用设置
        # border = "border: none;" if self.hide_border_cb.isChecked() and self.sticker.image_path else "border: 1px solid black;"
        # bg = "background-color: transparent;" if self.transparent_bg_cb.isChecked() else "background-color: rgba(255, 255, 255, 180);"
        # self.sticker.label.setStyleSheet(f"color: black; {bg} {border}")
        # 音效
        selected = self.sound_combo.currentText()
        self.sticker.sound_file = selected if selected != '默认' else None
        self.sound_label.setText("当前音效: " + (selected if selected != '默认' else "默认"))
        self.sticker.update_display()
        self.close()

if __name__ == "__main__":
    app = StickerApp(sys.argv)
    sys.exit(app.exec_())
