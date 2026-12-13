"""Responsive PySide6 presentation and controller."""

import os
from pathlib import Path
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
import pandas as pd
from backend import Settings, discover, analyze, unique_path, CLASSES
from theme import label, button, card, stepper, Banner, stylesheet
from preview import Preview


class ResultsModel(C.QAbstractTableModel):
    def __init__(self, data, parent=None):
        super().__init__(parent)
        self._data = data

    def rowCount(self, parent=C.QModelIndex()):
        return 0 if parent.isValid() else len(self._data)

    def columnCount(self, parent=C.QModelIndex()):
        return 0 if parent.isValid() else len(self._data.columns)

    def data(self, index, role=C.Qt.DisplayRole):
        if index.isValid() and role == C.Qt.UserRole:
            value = self._data.iat[index.row(), index.column()]
            return value.item() if hasattr(value, "item") else value
        if index.isValid() and role in (C.Qt.DisplayRole, C.Qt.ToolTipRole):
            value = self._data.iat[index.row(), index.column()]
            return "" if pd.isna(value) else str(value)
        return None

    def headerData(self, section, orientation, role=C.Qt.DisplayRole):
        if role == C.Qt.DisplayRole:
            return (
                {
                    "class": "Species",
                    "start": "Start (s)",
                    "stop": "End (s)",
                    "wavFile": "Recording",
                    "wavPath": "Folder",
                    "TotDuration": "Duration (s)",
                }[self._data.columns[section]]
                if orientation == C.Qt.Horizontal
                else str(section + 1)
            )


class Worker(C.QObject):
    progress = C.Signal(int, int)
    success = C.Signal(object)
    failure = C.Signal(str)
    finished = C.Signal()

    def __init__(self, settings):
        super().__init__()
        self.settings = settings

    @C.Slot()
    def run(self):
        try:
            self.success.emit(analyze(self.settings, self.progress.emit))
        except Exception as exc:
            import traceback

            traceback.print_exc()
            self.failure.emit(str(exc))
        finally:
            self.finished.emit()


class MyWin(W.QMainWindow):
    def __init__(self, root=None):
        super().__init__()
        base = Path(__file__).resolve().parent
        self.root = Path(root or base).resolve()
        self.prefs = C.QSettings("FORTH-ICS", "Seabird Detector")
        self.setAcceptDrops(True)
        self.files = []
        self.df_orig = pd.DataFrame(
            columns=["class", "wavFile", "wavPath", "start", "stop"]
        )
        self.df = pd.DataFrame()
        self.thread = None
        self.duration_mode = False
        self.run_output = None
        self.setWindowTitle("Seabird Detector")
        self.resize(1040, 820)
        self.setMinimumSize(680, 550)

        icon = self.root / "resources/gui_icons/forth_disk.png"
        if icon.exists():
            self.setWindowIcon(G.QIcon(str(icon)))
        base = W.QWidget()
        self.setCentralWidget(base)
        layout = W.QVBoxLayout(base)
        layout.setContentsMargins(26, 18, 26, 18)
        layout.setSpacing(16)
        layout.addWidget(Banner())
        self.stackedWidget = W.QStackedWidget()
        layout.addWidget(self.stackedWidget, 1)
        self.build_setup()
        self.build_results()
        footer = W.QHBoxLayout()
        footer.addWidget(
            label("Scopoli’s and Yelkouan shearwaters    /    SPL · FORTH-ICS", "muted")
        )
        footer.addStretch()
        footer.addWidget(
            button(
                "Project & model",
                lambda: G.QDesktopServices.openUrl(
                    C.QUrl("https://github.com/SPL-FORTH-ICS/Seabirds-detection")
                ),
            )
        )
        self.dark = W.QCheckBox("Dark mode")
        self.dark.setChecked(self.prefs.value("dark", False, type=bool))
        self.dark.toggled.connect(self.apply_theme)
        footer.addWidget(self.dark)
        layout.addLayout(footer)
        self.apply_theme()
        self.refresh_files()

    def path_row(self, placeholder, action):
        edit = W.QLineEdit()
        edit.setReadOnly(True)
        edit.setPlaceholderText(placeholder)
        button = W.QPushButton("Browse…")
        button.clicked.connect(lambda: self.choose(edit))
        row = W.QHBoxLayout()
        row.addWidget(edit, 1)
        row.addWidget(button)
        edit.setAccessibleName(action)
        return row, edit, button

    def build_setup(self):
        self.MainPage = W.QWidget()
        self.stackedWidget.addWidget(self.MainPage)
        columns = W.QHBoxLayout(self.MainPage)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(16)
        source, left = card("Recordings")
        columns.addWidget(source, 5)
        self.pathIN = W.QLineEdit(readOnly=True, placeholderText="No folder selected")
        self.pathIN.setAccessibleName("Input directory")
        left.addWidget(
            button(
                "Drop a WAV folder here  or  browse…",
                lambda: self.choose(self.pathIN),
                "drop",
            )
        )
        left.addWidget(self.pathIN)
        self.include_sub = W.QCheckBox("Include subfolders")
        self.exclude_timestamps = W.QCheckBox("Exclude timestamped files")
        self.exclude_timestamps.setToolTip(
            "Skip file names containing timestamps such as 01h23m45s."
        )
        options = W.QHBoxLayout()
        for item in (self.include_sub, self.exclude_timestamps):
            options.addWidget(item)
            item.toggled.connect(self.refresh_files)
        left.addLayout(options)
        self.wavs = W.QListWidget()
        self.wavs.setSelectionMode(W.QAbstractItemView.NoSelection)
        left.addWidget(self.wavs, 1)
        self.file_count = label("", "muted")
        left.addWidget(self.file_count)

        settings, right = card("Analysis settings")
        columns.addWidget(settings, 4)
        right.addWidget(label("Output folder", "muted"))
        row, self.pathOUT, _ = self.path_row("Choose a folder", "Output directory")
        right.addLayout(row)
        self.extract_wav = W.QCheckBox("Save WAV clips for each detection")
        self.extract_tg = W.QCheckBox("Save a TextGrid for each recording")
        right.addWidget(self.extract_wav)
        right.addWidget(self.extract_tg)
        self.advanced = button("▸   Advanced settings", self.expand)
        right.addWidget(self.advanced)
        self.fields = W.QWidget()
        form = W.QFormLayout(self.fields)
        form.setContentsMargins(0, 0, 0, 0)
        self.prob_spinbox = W.QDoubleSpinBox(
            minimum=0.01, maximum=0.99, singleStep=0.01
        )
        self.prob_spinbox.setValue(self.prefs.value("threshold", 0.75, type=float))
        self.prob_spinbox.valueChanged.connect(
            lambda v: self.prefs.setValue("threshold", v)
        )
        form.addRow("Probability", stepper("Probability threshold", self.prob_spinbox))
        self.cpu = W.QComboBox()
        n = os.cpu_count() or 1
        for text, count in [("Off", 1), ("Half", max(1, n // 2)), ("Full", n)]:
            self.cpu.addItem(
                f"{text} · {count} CPU" + ("s" if count > 1 else ""), count
            )
        self.cpu.setCurrentIndex(self.prefs.value("parallel", 0, type=int))
        self.cpu.currentIndexChanged.connect(
            lambda v: self.prefs.setValue("parallel", v)
        )
        form.addRow("Parallel processing", self.cpu)
        right.addWidget(self.fields)
        self.fields.hide()
        right.addStretch()
        self.status = label("", "muted")
        self.status.setWordWrap(True)
        right.addWidget(self.status)
        self.progress = W.QProgressBar(textVisible=False)
        self.progress.hide()
        right.addWidget(self.progress)
        self.btn_run = button("Start analysis   →", self.run_main, "primary")
        right.addWidget(self.btn_run)

    def expand(self):
        show = self.fields.isHidden()
        self.fields.setVisible(show)
        self.advanced.setText(("▾" if show else "▸") + "   Advanced settings")

    def apply_theme(self):
        self.prefs.setValue("dark", self.dark.isChecked())
        self.setStyleSheet(stylesheet(self.dark.isChecked()))

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if (
            self.thread is None
            and self.MainPage.isVisible()
            and len(urls) == 1
            and urls[0].isLocalFile()
            and Path(urls[0].toLocalFile()).is_dir()
        ):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.pathIN.setText(event.mimeData().urls()[0].toLocalFile())
        self.refresh_files()
        event.acceptProposedAction()

    def build_results(self):
        self.DetectionsPage = W.QWidget()
        self.stackedWidget.addWidget(self.DetectionsPage)
        layout = W.QVBoxLayout(self.DetectionsPage)
        layout.setContentsMargins(0, 0, 0, 0)
        top = W.QHBoxLayout()
        self.title_det = label("Detections", "section")
        top.addWidget(self.title_det, 1)
        top.addWidget(
            button(
                "Open folder",
                lambda: G.QDesktopServices.openUrl(
                    C.QUrl.fromLocalFile(str(self.run_output))
                ),
            )
        )
        self.btn_txt = button("Export TXT", lambda: self.export("txt"))
        self.btn_xlsx = button("Export Excel", lambda: self.export("xlsx"))
        top.addWidget(self.btn_txt)
        top.addWidget(self.btn_xlsx)
        top.addWidget(button("New analysis", self.back, "primary"))
        layout.addLayout(top)
        self.pathIN_2 = label("", "muted")
        layout.addWidget(self.pathIN_2)
        filters = W.QHBoxLayout()
        self.search = W.QLineEdit(placeholderText="Filter by recording name")
        filters.addWidget(self.search, 1)
        self.checkBox_sc = W.QCheckBox("Scopoli")
        self.checkBox_yel = W.QCheckBox("Yelkouan")
        for field in (self.checkBox_sc, self.checkBox_yel):
            field.setChecked(True)
            field.toggled.connect(self.update_df)
            filters.addWidget(field)
        self.btn_change_view = button("Duration per recording", self.change_view)
        filters.addWidget(self.btn_change_view)
        layout.addLayout(filters)
        self.view = W.QTableView()
        self.view.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        self.view.setSelectionMode(W.QAbstractItemView.SingleSelection)
        self.view.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        self.view.verticalHeader().hide()
        self.view.setShowGrid(False)
        self.view.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        self.proxy = C.QSortFilterProxyModel(self)
        self.proxy.setSortRole(C.Qt.UserRole)
        self.view.setModel(self.proxy)
        self.view.setSortingEnabled(True)
        self.view.sortByColumn(0, C.Qt.AscendingOrder)
        layout.addWidget(self.view, 1)
        self.results = label("No detections found.", "muted")
        layout.addWidget(self.results)
        self.preview = Preview()
        layout.addWidget(self.preview, 1)
        self.view.selectionModel().currentRowChanged.connect(self.preview_row)
        self.search.textChanged.connect(self.update_df)

    def preview_row(self, index):
        if not self.duration_mode and index.isValid():
            self.preview.load(self.df.iloc[self.proxy.mapToSource(index).row()])

    def back(self):
        self.preview.clear()
        self.stackedWidget.setCurrentWidget(self.MainPage)
        self.refresh_files()

    def choose(self, edit):
        folder = W.QFileDialog.getExistingDirectory(
            self, "Select directory", edit.text()
        )
        if folder:
            edit.setText(folder)
            self.refresh_files()

    def refresh_files(self):
        try:
            self.files = discover(
                self.pathIN.text(),
                self.include_sub.isChecked(),
                self.exclude_timestamps.isChecked(),
            )
        except OSError as exc:
            self.files = []
            self.status.setText(str(exc))
            self.btn_run.setEnabled(False)
            return
        self.file_count.setText(
            "1 WAV recording selected"
            if len(self.files) == 1
            else f"{len(self.files):,} WAV recordings selected"
        )
        self.wavs.clear()
        self.wavs.addItems([os.path.relpath(f, self.pathIN.text()) for f in self.files])
        ready = bool(
            self.files and self.pathOUT.text() and Path(self.pathOUT.text()).is_dir()
        )
        if (
            not (self.root / "src/lib.py").is_file()
            or not (self.root / "model/model2run.hdf5").is_file()
        ):
            self.status.setText(
                "Detector files missing. Follow the setup instructions in README.md."
            )
            self.btn_run.setEnabled(False)
            return
        self.btn_run.setEnabled(ready and self.thread is None)
        self.status.setText(
            "Ready to analyze" if ready else "Select recordings and an output directory"
        )

    def run_main(self):
        if self.thread is not None:
            return
        from datetime import datetime

        folder = Path(self.pathOUT.text()) / datetime.now().strftime(
            "Seabird_%Y%m%d_%H%M%S_%f"
        )
        s = Settings(
            Path(self.pathIN.text()),
            folder,
            tuple(self.files),
            self.include_sub.isChecked(),
            self.extract_wav.isChecked(),
            self.extract_tg.isChecked(),
            self.prob_spinbox.value(),
            self.cpu.currentData(),
            self.root,
        )
        self.run_output = s.output
        self.run_source = s.source
        self.thread = C.QThread(self)
        self.worker = Worker(s)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.on_progress)
        self.worker.success.connect(self.on_success)
        self.worker.failure.connect(self.on_failure)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.on_finished)
        self.MainPage.setEnabled(False)
        self.progress.setRange(0, len(s.files))
        self.progress.setValue(0)
        self.progress.show()
        self.status.setText("Starting detector…")
        self.thread.start()

    def on_progress(self, done, total):
        self.progress.setValue(done)
        self.status.setText(f"Processed {done:,} of {total:,} recordings")

    def on_success(self, data):
        self.search.clear()
        self.checkBox_sc.setChecked(True)
        self.checkBox_yel.setChecked(True)
        self.df_orig = data
        self.duration_mode = False
        self.pathIN_2.setText(
            f"{len(self.files)} recording{'s' if len(self.files) != 1 else ''}   ·   "
            + "   ·   ".join(
                f"{name}  {(data['class'] == name).sum()}" for name in CLASSES
            )
        )
        self.update_df()
        self.stackedWidget.setCurrentWidget(self.DetectionsPage)

    def on_failure(self, error):
        W.QMessageBox.critical(self, "Analysis failed", error)

    def on_finished(self):
        self.thread.deleteLater()
        self.thread = None
        self.worker = None
        self.MainPage.setEnabled(True)
        self.progress.hide()
        self.refresh_files()

    def update_df(self):
        selected = [
            name
            for name, w in zip(CLASSES, (self.checkBox_sc, self.checkBox_yel))
            if w.isChecked()
        ]
        if self.df_orig.empty:
            self.df = self.df_orig.copy()
        elif self.duration_mode:
            data = self.df_orig.assign(
                TotDuration=self.df_orig["stop"] - self.df_orig["start"]
            )
            self.df = (
                data.groupby(["class", "wavFile", "wavPath"], as_index=False)[
                    "TotDuration"
                ]
                .sum()
                .round(3)
            )
        elif len(selected) == 2:
            self.df = self.df_orig.copy()
        else:
            self.df = self.df_orig.loc[self.df_orig["class"].isin(selected)].copy()
        self.df = self.df.loc[
            self.df.wavFile.astype(str).str.contains(
                self.search.text(), case=False, regex=False
            )
        ]
        self.preview.clear()
        self.preview.setVisible(not self.duration_mode and not self.df.empty)
        old = self.proxy.sourceModel()
        self.proxy.setSourceModel(ResultsModel(self.df, self.proxy))
        if not self.duration_mode and not self.df.empty:
            self.view.selectRow(0)
        if old is not None:
            old.deleteLater()
        self.title_det.setText(
            "Total duration per recording"
            if self.duration_mode
            else f"Detections ({len(self.df):,})"
        )
        self.results.setVisible(self.df.empty)
        self.btn_txt.setEnabled(not self.df.empty)
        self.btn_xlsx.setEnabled(not self.df.empty)
        self.btn_change_view.setText(
            "Individual detections"
            if self.duration_mode
            else "Total duration per recording"
        )
        for w in (self.checkBox_sc, self.checkBox_yel):
            w.setVisible(not self.duration_mode)

    def change_view(self):
        self.duration_mode = not self.duration_mode
        self.update_df()

    def export(self, ext):
        try:
            path = unique_path(self.run_output, f"Detections_table.{ext}")
            if ext == "xlsx":
                with pd.ExcelWriter(path, engine="openpyxl") as writer:
                    self.df.to_excel(writer, index=False)
                    for row in writer.sheets["Sheet1"].iter_rows(min_row=2):
                        for cell in row:
                            if cell.data_type == "f":
                                cell.data_type = "s"
            else:
                self.df.to_csv(path, index=False, sep="\t")
            W.QMessageBox.information(self, "Export complete", str(path))
        except Exception as exc:
            W.QMessageBox.critical(self, "Export failed", str(exc))

    def closeEvent(self, event):
        if self.thread is not None:
            W.QMessageBox.information(
                self,
                "Analysis running",
                "Wait for the current analysis to finish before closing.",
            )
            event.ignore()
            return
        event.accept()
