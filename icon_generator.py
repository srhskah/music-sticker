import sys
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout
from PyQt5.QtGui import QPainter, QColor, QBrush, QPen, QFont, QIcon, QPixmap, QPolygon
from PyQt5.QtCore import Qt, QSize, QPoint

class IconGenerator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Icon Generator')
        self.setFixedSize(400, 300)
        layout = QVBoxLayout()
        self.label = QLabel()
        layout.addWidget(self.label)
        self.setLayout(layout)
        self.generate_icons()
        
    def generate_icons(self):
        # 生成多个尺寸的图标
        sizes = [16, 32, 48, 64, 128, 256]
        
        for size in sizes:
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.transparent)
            
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            
            # 绘制音乐贴纸图标
            # 背景圆角矩形
            painter.setBrush(QBrush(QColor(100, 149, 237)))  # 矢车菊蓝
            painter.setPen(QPen(QColor(70, 130, 180), 2))  # 钢蓝色边框
            painter.drawRoundedRect(2, 2, size-4, size-4, size//8, size//8)
            
            # 绘制音符
            painter.setPen(QPen(Qt.white, 2))
            painter.setBrush(QBrush(Qt.white))
            
            if size >= 32:
                # 音符符杆
                painter.drawLine(size//2 + size//8, size//3, size//2 + size//8, size//3 + size//2)
                # 音符符头
                painter.drawEllipse(size//2 - size//12, size//3 - size//20, size//6, size//10)
                # 音符旗帜
                if size >= 48:
                    painter.setPen(QPen(Qt.white, 1))
                    points = QPolygon([
                        QPoint(size//2 + size//8, size//3),
                        QPoint(size//2 + size//3, size//3 + size//8),
                        QPoint(size//2 + size//8, size//3 + size//4)
                    ])
                    painter.drawPolygon(points)
            
            # 绘制小贴纸效果
            if size >= 64:
                painter.setPen(QPen(QColor(255, 255, 255, 100), 1))
                painter.setBrush(QBrush(QColor(255, 255, 255, 50)))
                painter.drawRoundedRect(size//4, size//4, size//8, size//8, size//16, size//16)
            
            painter.end()
            
            # 保存文件
            filename = f'icon_{size}x{size}.png'
            pixmap.save(filename, 'PNG')
            print(f'Generated {filename}')
        
        # 显示最大尺寸预览
        self.label.setPixmap(QPixmap('icon_256x256.png'))
        self.label.setAlignment(Qt.AlignCenter)
        
        # 生成 ICO 文件（Windows 图标）
        self.generate_ico()
        
    def generate_ico(self):
        # 创建 ICO 文件，包含多个尺寸
        from PIL import Image
        
        images = []
        icon_sizes = [16, 32, 48, 64, 128, 256]
        
        for size in icon_sizes:
            img = Image.open(f'icon_{size}x{size}.png')
            images.append(img)
        
        # 保存为 ICO 文件
        images[0].save('music_sticker.ico', format='ICO', sizes=[(size, size) for size in icon_sizes])
        print('Generated music_sticker.ico')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    generator = IconGenerator()
    generator.show()
    sys.exit(app.exec_())
