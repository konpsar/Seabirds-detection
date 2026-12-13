import pandas as pd
from PySide6 import QtCore as C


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
