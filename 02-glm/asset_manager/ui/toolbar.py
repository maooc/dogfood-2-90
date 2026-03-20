import os
import sys

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QFrame, QSpinBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class ToolbarWidget(QWidget):
    search_changed = Signal(str)
    sort_changed = Signal(str, bool)
    view_changed = Signal(str)
    rating_filter_changed = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)
        
        main_row = QHBoxLayout()
        main_row.setSpacing(12)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索素材...")
        self.search_input.setMinimumWidth(280)
        self.search_input.setMaximumWidth(400)
        main_row.addWidget(self.search_input)
        
        main_row.addStretch()
        
        self.view_btn_group = QWidget()
        view_layout = QHBoxLayout(self.view_btn_group)
        view_layout.setContentsMargins(0, 0, 0, 0)
        view_layout.setSpacing(4)
        
        self.grid_view_btn = QPushButton()
        self.grid_view_btn.setToolTip("网格视图")
        self.grid_view_btn.setText("▦")
        self.grid_view_btn.setCheckable(True)
        self.grid_view_btn.setChecked(True)
        self.grid_view_btn.setFixedSize(32, 32)
        view_layout.addWidget(self.grid_view_btn)
        
        self.list_view_btn = QPushButton()
        self.list_view_btn.setToolTip("列表视图")
        self.list_view_btn.setText("☰")
        self.list_view_btn.setCheckable(True)
        self.list_view_btn.setFixedSize(32, 32)
        view_layout.addWidget(self.list_view_btn)
        
        main_row.addWidget(self.view_btn_group)
        
        layout.addLayout(main_row)
        
        filter_row = QHBoxLayout()
        filter_row.setSpacing(12)
        
        sort_label = QLabel("排序:")
        filter_row.addWidget(sort_label)
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "导入时间", "文件名", "文件大小", "修改时间", "评分"
        ])
        self.sort_combo.setMinimumWidth(120)
        filter_row.addWidget(self.sort_combo)
        
        self.sort_order_btn = QPushButton()
        self.sort_order_btn.setToolTip("降序")
        self.sort_order_btn.setText("↓")
        self.sort_order_btn.setCheckable(True)
        self.sort_order_btn.setChecked(True)
        self.sort_order_btn.setFixedSize(32, 32)
        filter_row.addWidget(self.sort_order_btn)
        
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        filter_row.addWidget(separator)
        
        rating_label = QLabel("最低评分:")
        filter_row.addWidget(rating_label)
        
        self.rating_filter = QSpinBox()
        self.rating_filter.setRange(0, 5)
        self.rating_filter.setValue(0)
        self.rating_filter.setSpecialValueText("全部")
        self.rating_filter.setMinimumWidth(80)
        filter_row.addWidget(self.rating_filter)
        
        filter_row.addStretch()
        
        self.asset_count_label = QLabel("共 0 个素材")
        self.asset_count_label.setObjectName("subtitleLabel")
        filter_row.addWidget(self.asset_count_label)
        
        layout.addLayout(filter_row)
        
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        layout.addWidget(separator)
    
    def _connect_signals(self):
        self.search_input.textChanged.connect(self.search_changed.emit)
        
        self.sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        self.sort_order_btn.clicked.connect(self._on_sort_order_changed)
        
        self.grid_view_btn.clicked.connect(lambda: self._set_view("grid"))
        self.list_view_btn.clicked.connect(lambda: self._set_view("list"))
        
        self.rating_filter.valueChanged.connect(self.rating_filter_changed.emit)
    
    def _on_sort_changed(self, index: int):
        sort_fields = ["indexed_at", "filename", "file_size", "modified_at", "rating"]
        if 0 <= index < len(sort_fields):
            self._emit_sort_changed(sort_fields[index])
    
    def _on_sort_order_changed(self):
        descending = self.sort_order_btn.isChecked()
        self.sort_order_btn.setText("↓" if descending else "↑")
        self.sort_order_btn.setToolTip("降序" if descending else "升序")
        
        sort_fields = ["indexed_at", "filename", "file_size", "modified_at", "rating"]
        index = self.sort_combo.currentIndex()
        if 0 <= index < len(sort_fields):
            self._emit_sort_changed(sort_fields[index])
    
    def _emit_sort_changed(self, field: str):
        descending = self.sort_order_btn.isChecked()
        self.sort_changed.emit(field, descending)
    
    def _set_view(self, view_type: str):
        self.grid_view_btn.setChecked(view_type == "grid")
        self.list_view_btn.setChecked(view_type == "list")
        self.view_changed.emit(view_type)
    
    def set_asset_count(self, count: int, total: int = None):
        if total is not None and total != count:
            self.asset_count_label.setText(f"显示 {count} / 共 {total} 个素材")
        else:
            self.asset_count_label.setText(f"共 {count} 个素材")
    
    def get_current_view(self) -> str:
        return "grid" if self.grid_view_btn.isChecked() else "list"
    
    def get_search_text(self) -> str:
        return self.search_input.text().strip()
    
    def clear_search(self):
        self.search_input.clear()
