from math import sin

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath, QLinearGradient
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QHBoxLayout,
    QLabel,
    QFrame,
    QVBoxLayout,
    QPushButton,
    QWidget,
)


def label(text, name=""):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(name)
    return widget


def button(text, callback, name=""):
    widget = QPushButton(text)
    widget.setCursor(Qt.PointingHandCursor)
    widget.setObjectName(name)
    widget.clicked.connect(callback)
    return widget


def stepper(name, field):
    field.setButtonSymbols(QAbstractSpinBox.NoButtons)
    field.setAlignment(Qt.AlignCenter)
    field.setAccessibleName(name)
    row = QHBoxLayout()
    row.setSpacing(6)
    minus = button("−", field.stepDown, "step")
    plus = button("+", field.stepUp, "step")
    for control, action in ((minus, "Decrease"), (plus, "Increase")):
        control.setFixedSize(36, 36)
        control.setAutoRepeat(True)
        control.setAccessibleName(f"{action} {name}")
    row.addWidget(minus)
    row.addWidget(field, 1)
    row.addWidget(plus)

    def update_limits(value):
        minus.setEnabled(value > field.minimum())
        plus.setEnabled(value < field.maximum())

    field.valueChanged.connect(update_limits)
    update_limits(field.value())
    return row


def card(title):
    frame = QFrame(objectName="card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(22, 20, 22, 20)
    layout.setSpacing(14)
    layout.addWidget(label(title, "section"))
    return frame, layout


class Banner(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(118)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 21, 28, 21)
        layout.addWidget(label("S P L    /    F O R T H – I C S", "brand"))
        layout.addWidget(label("Seabird Detector", "title"))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        width = self.width()
        sea = QLinearGradient(0, 0, width, 0)
        sea.setColorAt(0, QColor("#0a2942"))
        sea.setColorAt(1, QColor("#116c80"))
        painter.setBrush(sea)
        painter.setPen(Qt.NoPen)
        clip = QPainterPath()
        clip.addRoundedRect(self.rect(), 16, 16)
        painter.fillPath(clip, sea)
        painter.setClipPath(clip)
        painter.setBrush(QColor("#ffce93"))
        painter.drawEllipse(int(0.82 * width), 23, 54, 54)
        painter.setBrush(Qt.NoBrush)
        for i in range(12):
            wave = QPainterPath()
            for x in range(int(0.36 * width), width + 4, 3):
                t = x / width
                y = 124 - 55 * t + 5 * i + (t - 0.36) * 13 * sin(x / 44 + i * 0.27)
                if wave.isEmpty() and x == int(0.36 * width):
                    wave.moveTo(x, y)
                else:
                    wave.lineTo(x, y)
            painter.setPen(QPen(QColor("#6bc8cf"), 1))
            painter.drawPath(wave)
        painter.setBrush(Qt.NoBrush)
        for t, y, scale in [(0.58, 47, 1.1), (0.67, 31, 0.64), (0.72, 56, 0.48)]:
            painter.save()
            painter.translate(width * t, y)
            painter.scale(scale, scale)
            bird = QPainterPath()
            bird.moveTo(-26, -6)
            bird.quadTo(-10, -8, 0, 4)
            bird.quadTo(6, -8, 23, -12)
            painter.setPen(QPen(QColor("#efffff"), 2.5))
            painter.drawPath(bird)
            painter.restore()


def stylesheet(dark):
    bg, panel, text, dim, line, tint, accent = (
        ("#0c1925", "#132738", "#edf6ff", "#aac3d7", "#354e62", "#18384c", "#72e1e4")
        if dark
        else (
            "#f1f6fa",
            "#ffffff",
            "#122f47",
            "#4d687e",
            "#d4e1ea",
            "#eaf7fa",
            "#086878",
        )
    )
    return f"""
    QWidget {{color:{text};font-size:14px;}}
    QCheckBox::indicator {{width:15px;height:15px;}}
    QMainWindow, QStackedWidget {{background:{bg};}}
    QMessageBox, QMessageBox QLabel {{background:{panel};color:{text};}}
    QFrame#card {{background:{panel};border:1px solid {line};border-radius:14px;}}
    QLabel#title {{font-size:33px;font-weight:700;color:white;}}
    QLabel#brand {{font-size:12px;font-weight:700;color:#91d9e2;}}
    QLabel#section {{font-size:19px;font-weight:650;}}
    QLabel#muted {{color:{dim};font-size:13px;}}
    QPushButton, QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{
        background:{panel};border:1px solid {line};border-radius:7px;padding:8px 12px;}}
    QPushButton {{font-weight:600;}}
    QPushButton:hover, QLineEdit:focus {{border-color:{accent};color:{accent};}}
    QPushButton#step {{padding:0;font-size:21px;color:{accent};background:{tint};}}
    QPushButton#step:pressed {{background:{accent};color:{panel};}}
    QPushButton#step:disabled {{background:{line};color:{dim};}}
    QPushButton#drop {{background:{tint};border:1px dashed {accent};color:{accent};
        border-radius:12px;font-size:16px;min-height:82px;}}
    QPushButton#primary {{background:#046c80;color:white;border:0;padding:13px;}}
    QPushButton#primary:hover {{background:#074c65;}}
    QPushButton:disabled, QPushButton#primary:disabled {{background:{line};color:{dim};}}
    QListWidget, QTableView, QPlainTextEdit, QComboBox QAbstractItemView {{
        background:{panel};border:1px solid {line};border-radius:8px;
        selection-background-color:#086878;selection-color:white;}}
    QListWidget::item {{padding:7px;}}
    QHeaderView, QTableCornerButton::section {{background:{tint};}}
    QHeaderView::section {{background:{tint};color:{accent};border:0;padding:6px;}}
    QProgressBar {{border:0;background:{line};border-radius:5px;max-height:10px;}}
    QProgressBar::chunk {{background:#22aeb8;border-radius:5px;}}
    """
