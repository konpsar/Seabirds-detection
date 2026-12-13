"""Bounded audio previews read directly from the original recording."""

from pathlib import Path
import numpy as np
import soundfile as sf
from PySide6 import QtCore as C, QtWidgets as W
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
import pyqtgraph as pg
from .theme import button, label


class Preview(W.QWidget):
    def __init__(self):
        super().__init__()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        controls = W.QHBoxLayout()
        layout.addLayout(controls)
        self.play = button("Play", self.toggle)
        controls.addWidget(self.play)
        self.info = label("", "muted")
        controls.addWidget(self.info, 1)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.player.playbackStateChanged.connect(
            lambda _: self.play.setText("Pause" if self.player.isPlaying() else "Play")
        )
        self.player.errorOccurred.connect(lambda _, message: self.info.setText(message))
        self.graph = pg.GraphicsLayoutWidget()
        self.graph.setBackground("#0a2942")
        self.wave = self.graph.addPlot(row=0, col=0)
        self.spec = self.graph.addPlot(row=1, col=0)
        self.wave.setXLink(self.spec)
        self.spec.setLabel("left", units="Hz")
        self.spec.setLabel("bottom", "Recording time", units="s")
        self.wave.setLabel("left", "Level")
        layout.addWidget(self.graph, 1)
        self.player.positionChanged.connect(self.check_stop)
        self.stop_ms = 0
        self.clear()

    def clear(self):
        self.player.stop()
        self.play.setEnabled(False)
        self.info.setText("Select a detection to preview its recording.")
        self.graph.hide()
        self.wave.clear()
        self.spec.clear()

    def load(self, row):
        self.clear()
        path = Path(row.wavPath) / row.wavFile
        try:
            rate = sf.info(path).samplerate
            start = float(row.start)
            duration = min(30, float(row.stop) - start)
            samples, _ = sf.read(
                path,
                start=round(start * rate),
                frames=round(rate * duration),
                always_2d=True,
                dtype="float32",
            )
        except (OSError, ValueError, sf.LibsndfileError) as error:
            self.info.setText(str(error))
            return
        if not len(samples):
            return
        signal = samples.mean(axis=1)
        self.start_ms = round(start * 1000)
        self.stop_ms = self.start_ms + round(1000 * duration)
        self.player.setSource(C.QUrl.fromLocalFile(str(path)))
        self.graph.show()
        self.play.setEnabled(True)
        self.info.setText(
            f"{row['class']}   ·   {start:.2f} – {start + duration:.2f} s   ·   {rate / 1000:g} kHz"
        )
        self.wave.plot(
            start + np.arange(len(signal)) / rate,
            signal,
            pen="#7ee4e3",
            autoDownsample=True,
        )
        if len(signal) >= 512:
            hop = max(128, len(signal) // 1600)
            frames = np.lib.stride_tricks.sliding_window_view(signal, 512)[::hop]
            power = np.abs(np.fft.rfft(frames * np.hanning(512)))
            image = pg.ImageItem(20 * np.log10(power + 1e-8), axisOrder="col-major")
            image.setColorMap(pg.colormap.get("viridis"))
            image.setLevels((-80, 20))
            self.spec.addItem(image)
            image.setRect(C.QRectF(start, 0, len(signal) / rate, rate / 2))
        self.spec.autoRange()
        self.wave.autoRange()

    def check_stop(self, position):
        if self.player.isPlaying() and position >= self.stop_ms:
            self.player.pause()
            self.player.setPosition(self.start_ms)

    def toggle(self):
        if self.player.isPlaying():
            self.player.pause()
        else:
            if not self.start_ms <= self.player.position() < self.stop_ms:
                self.player.setPosition(self.start_ms)
            self.player.play()
