import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
                               QPushButton, QGridLayout, QListWidget, QListWidgetItem,
                               QAbstractItemView, QStyledItemDelegate, QStyle, QApplication)
from PySide6.QtGui import QPixmap, QColor, QFont, QBrush, QIcon
from PySide6.QtCore import Qt, QSize, Signal, QRect

from ..database.models import Asset
from ..utils.file_utils import FileUtils

class AssetItemWidget(QFrame):
    clicked = Signal(dict)
    double_clicked = Signal(dict)
    
    def __init__(self, asset_data, parent=None):
        super().__init__(parent)
        self.asset_data = asset_data
        self._is_selected = False
        self.setup_ui()
    
    def setup_ui(self):
        self.setFrameShape(QFrame.StyledPanel)
        self.setFixedSize(160, 180)
        self.setCursor(Qt.PointingHandCursor)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(144, 108)
        self.thumbnail_label.setAlignment(Qt.AlignCenter)
        self.thumbnail_label.setStyleSheet("""
            QLabel {
                background-color: #323238;
                border-radius: 6px;
                border: 1px solid #3a3a42;
            }
        """)
        layout.addWidget(self.thumbnail_label)
        
        self.name_label = QLabel(self.asset_data['file_name'])
        self.name_label.setWordWrap(True)
        self.name_label.setFixedHeight(40)
        self.name_label.setAlignment(Qt.AlignTop)
        layout.addWidget(self.name_label)
        
        info_layout = QHBoxLayout()
        info_layout.setSpacing(4)
        
        self.size_label = QLabel(FileUtils.format_file_size(self.asset_data['file_size']))
        self.size_label.setStyleSheet("color: #888; font-size: 11px;")
        info_layout.addWidget(self.size_label)
        
        info_layout.addStretch()
        
        if self.asset_data.get('is_favorite'):
            fav_label = QLabel("★")
            fav_label.setStyleSheet("color: #fbbf24; font-size: 14px;")
            info_layout.addWidget(fav_label)
        
        if self.asset_data.get('rating', 0) > 0:
            rating_label = QLabel(str(self.asset_data['rating']))
            rating_label.setStyleSheet("color: #fbbf24; font-size: 11px;")
            info_layout.addWidget(rating_label)
        
        layout.addLayout(info_layout)
        
        self.load_thumbnail()
    
    def load_thumbnail(self):
        thumb_path = self.asset_data.get('thumbnail_path')
        if thumb_path and os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    144, 108, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.thumbnail_label.setPixmap(scaled_pixmap)
                return
        
        file_type = self.asset_data['file_type']
        type_icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄'
        }
        self.thumbnail_label.setText(type_icons.get(file_type, '📁'))
        self.thumbnail_label.setStyleSheet("""
            QLabel {
                background-color: #323238;
                border-radius: 6px;
                border: 1px solid #3a3a42;
                font-size: 32px;
            }
        """)
    
    def set_selected(self, selected):
        self._is_selected = selected
        if selected:
            self.setStyleSheet("""
                AssetItemWidget {
                    background-color: rgba(99, 102, 241, 0.2);
                    border: 2px solid #6366f1;
                    border-radius: 8px;
                }
            """)
        else:
            self.setStyleSheet("""
                AssetItemWidget {
                    background-color: transparent;
                    border: 2px solid transparent;
                    border-radius: 8px;
                }
                AssetItemWidget:hover {
                    background-color: rgba(255, 255, 255, 0.05);
                    border: 2px solid rgba(99, 102, 241, 0.3);
                }
            """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.asset_data)
        super().mousePressEvent(event)
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.asset_data)
        super().mouseDoubleClickEvent(event)

class AssetListItemWidget(QFrame):
    clicked = Signal(dict)
    double_clicked = Signal(dict)
    
    def __init__(self, asset_data, parent=None):
        super().__init__(parent)
        self.asset_data = asset_data
        self._is_selected = False
        self.setup_ui()
    
    def setup_ui(self):
        self.setFrameShape(QFrame.StyledPanel)
        self.setFixedHeight(60)
        self.setCursor(Qt.PointingHandCursor)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)
        
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(80, 45)
        self.thumbnail_label.setAlignment(Qt.AlignCenter)
        self.thumbnail_label.setStyleSheet("""
            QLabel {
                background-color: #323238;
                border-radius: 4px;
                border: 1px solid #3a3a42;
            }
        """)
        layout.addWidget(self.thumbnail_label)
        
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        self.name_label = QLabel(self.asset_data['file_name'])
        self.name_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        info_layout.addWidget(self.name_label)
        
        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(16)
        
        type_names = {
            'image': '图片',
            'video': '视频',
            'audio': '音频',
            'document': '文档'
        }
        self.type_label = QLabel(type_names.get(self.asset_data['file_type'], '未知'))
        self.type_label.setStyleSheet("color: #888; font-size: 11px;")
        meta_layout.addWidget(self.type_label)
        
        self.size_label = QLabel(FileUtils.format_file_size(self.asset_data['file_size']))
        self.size_label.setStyleSheet("color: #888; font-size: 11px;")
        meta_layout.addWidget(self.size_label)
        
        meta_layout.addStretch()
        
        if self.asset_data.get('is_favorite'):
            fav_label = QLabel("★")
            fav_label.setStyleSheet("color: #fbbf24; font-size: 14px;")
            meta_layout.addWidget(fav_label)
        
        if self.asset_data.get('rating', 0) > 0:
            rating_label = QLabel("★" * self.asset_data['rating'])
            rating_label.setStyleSheet("color: #fbbf24; font-size: 12px;")
            meta_layout.addWidget(rating_label)
        
        info_layout.addLayout(meta_layout)
        layout.addLayout(info_layout, 1)
        
        self.load_thumbnail()
    
    def load_thumbnail(self):
        thumb_path = self.asset_data.get('thumbnail_path')
        if thumb_path and os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    80, 45, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.thumbnail_label.setPixmap(scaled_pixmap)
                return
        
        file_type = self.asset_data['file_type']
        type_icons = {
            'image': '🖼️',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄'
        }
        self.thumbnail_label.setText(type_icons.get(file_type, '📁'))
        self.thumbnail_label.setStyleSheet("""
            QLabel {
                background-color: #323238;
                border-radius: 4px;
                border: 1px solid #3a3a42;
                font-size: 20px;
            }
        """)
    
    def set_selected(self, selected):
        self._is_selected = selected
        if selected:
            self.setStyleSheet("""
                AssetListItemWidget {
                    background-color: rgba(99, 102, 241, 0.2);
                    border: 1px solid #6366f1;
                    border-radius: 6px;
                }
            """)
        else:
            self.setStyleSheet("""
                AssetListItemWidget {
                    background-color: transparent;
                    border: 1px solid transparent;
                    border-radius: 6px;
                }
                AssetListItemWidget:hover {
                    background-color: rgba(255, 255, 255, 0.05);
                    border: 1px solid rgba(99, 102, 241, 0.3);
                }
            """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.asset_data)
        super().mousePressEvent(event)
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.asset_data)
        super().mouseDoubleClickEvent(event)

class AssetGridView(QWidget):
    asset_clicked = Signal(dict)
    asset_double_clicked = Signal(dict)
    selection_changed = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.asset_widgets = []
        self.selected_assets = []
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        self.container = QWidget()
        self.grid_layout = QGridLayout(self.container)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(12)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        scroll_area.setWidget(self.container)
        layout.addWidget(scroll_area)
    
    def clear(self):
        for i in reversed(range(self.grid_layout.count())):
            item = self.grid_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        self.asset_widgets.clear()
        self.selected_assets.clear()
    
    def add_assets(self, assets):
        for i, asset in enumerate(assets):
            widget = AssetItemWidget(asset)
            widget.clicked.connect(self.on_asset_clicked)
            widget.double_clicked.connect(self.asset_double_clicked)
            
            row = i // 5
            col = i % 5
            self.grid_layout.addWidget(widget, row, col)
            self.asset_widgets.append(widget)
    
    def on_asset_clicked(self, asset_data):
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers & Qt.ControlModifier:
            if asset_data in self.selected_assets:
                self.selected_assets.remove(asset_data)
            else:
                self.selected_assets.append(asset_data)
        elif modifiers & Qt.ShiftModifier:
            pass
        else:
            self.selected_assets = [asset_data]
        
        for widget in self.asset_widgets:
            widget.set_selected(widget.asset_data in self.selected_assets)
        
        self.asset_clicked.emit(asset_data)
        self.selection_changed.emit(self.selected_assets)
    
    def update_asset_thumbnail(self, asset_id, thumb_path):
        for widget in self.asset_widgets:
            if widget.asset_data['id'] == asset_id:
                widget.asset_data['thumbnail_path'] = thumb_path
                widget.load_thumbnail()
                break

class AssetListView(QWidget):
    asset_clicked = Signal(dict)
    asset_double_clicked = Signal(dict)
    selection_changed = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.asset_widgets = []
        self.selected_assets = []
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        self.container = QWidget()
        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.setAlignment(Qt.AlignTop)
        
        scroll_area.setWidget(self.container)
        layout.addWidget(scroll_area)
    
    def clear(self):
        for i in reversed(range(self.list_layout.count())):
            item = self.list_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        self.asset_widgets.clear()
        self.selected_assets.clear()
    
    def add_assets(self, assets):
        for asset in assets:
            widget = AssetListItemWidget(asset)
            widget.clicked.connect(self.on_asset_clicked)
            widget.double_clicked.connect(self.asset_double_clicked)
            
            self.list_layout.addWidget(widget)
            self.asset_widgets.append(widget)
    
    def on_asset_clicked(self, asset_data):
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers & Qt.ControlModifier:
            if asset_data in self.selected_assets:
                self.selected_assets.remove(asset_data)
            else:
                self.selected_assets.append(asset_data)
        else:
            self.selected_assets = [asset_data]
        
        for widget in self.asset_widgets:
            widget.set_selected(widget.asset_data in self.selected_assets)
        
        self.asset_clicked.emit(asset_data)
        self.selection_changed.emit(self.selected_assets)
    
    def update_asset_thumbnail(self, asset_id, thumb_path):
        for widget in self.asset_widgets:
            if widget.asset_data['id'] == asset_id:
                widget.asset_data['thumbnail_path'] = thumb_path
                widget.load_thumbnail()
                break
