import os
import sys
from datetime import datetime
from typing import Optional, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QGridLayout, QLineEdit, QCompleter,
    QSizePolicy, QMenu
)
from PySide6.QtCore import Qt, Signal, QStringListModel
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import THEME_DARK, THUMBNAIL_DIR
from database.models import Asset, db, Tag
from utils.file_utils import format_file_size, format_duration
from utils.image_utils import load_thumbnail, create_placeholder_thumbnail


class StarRatingWidget(QWidget):
    rating_changed = Signal(int)
    
    def __init__(self, rating: int = 0, parent=None):
        super().__init__(parent)
        self._rating = rating
        self._hover_rating = 0
        self._setup_ui()
    
    def _setup_ui(self):
        self.setMouseTracking(True)
        self.setFixedHeight(24)
        self.setMinimumWidth(120)
    
    def rating(self) -> int:
        return self._rating
    
    def set_rating(self, rating: int):
        self._rating = max(0, min(5, rating))
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        colors = THEME_DARK
        star_size = 20
        spacing = 4
        
        for i in range(5):
            x = i * (star_size + spacing)
            rect = self.rect()
            y = (rect.height() - star_size) // 2
            
            if i < self._hover_rating or (self._hover_rating == 0 and i < self._rating):
                color = QColor(colors['star_filled'])
            else:
                color = QColor(colors['star_empty'])
            
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            
            font = QFont()
            font.setPointSize(16)
            painter.setFont(font)
            painter.drawText(x, y + star_size - 4, "★")
    
    def mouseMoveEvent(self, event):
        star_size = 20
        spacing = 4
        x = event.pos().x()
        hover = (x // (star_size + spacing)) + 1
        hover = max(0, min(5, hover))
        
        if hover != self._hover_rating:
            self._hover_rating = hover
            self.update()
    
    def leaveEvent(self, event):
        self._hover_rating = 0
        self.update()
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            new_rating = self._hover_rating
            if new_rating == self._rating:
                new_rating = 0
            self._rating = new_rating
            self.rating_changed.emit(self._rating)
            self.update()


class TagWidget(QWidget):
    tag_removed = Signal(str)
    
    def __init__(self, tag_name: str, removable: bool = True, parent=None):
        super().__init__(parent)
        self._tag_name = tag_name
        self._setup_ui(removable)
    
    def _setup_ui(self, removable: bool):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)
        
        self.setObjectName("tagWidget")
        
        colors = THEME_DARK
        
        self.setStyleSheet(f"""
            TagWidget {{
                background-color: {colors['tag_bg']};
                border-radius: 12px;
            }}
            QLabel {{
                color: {colors['tag_text']};
                background: transparent;
            }}
            QPushButton {{
                background: transparent;
                border: none;
                color: {colors['text_secondary']};
                padding: 0;
                min-width: 16px;
                max-width: 16px;
            }}
            QPushButton:hover {{
                color: {colors['error']};
            }}
        """)
        
        label = QLabel(self._tag_name)
        label.setFont(QFont("Segoe UI", 10))
        layout.addWidget(label)
        
        if removable:
            remove_btn = QPushButton("×")
            remove_btn.setFont(QFont("Segoe UI", 12))
            remove_btn.clicked.connect(lambda: self.tag_removed.emit(self._tag_name))
            layout.addWidget(remove_btn)
    
    def tag_name(self) -> str:
        return self._tag_name


class TagInputWidget(QWidget):
    tag_added = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self._input = QLineEdit()
        self._input.setPlaceholderText("添加标签...")
        self._input.returnPressed.connect(self._on_return_pressed)
        layout.addWidget(self._input)
        
        self._completer = QCompleter()
        self._completer.setCaseSensitivity(Qt.CaseInsensitive)
        self._input.setCompleter(self._completer)
        
        self._update_completer()
    
    def _update_completer(self):
        tags = db.get_all_tags()
        tag_names = [tag.name for tag in tags]
        self._completer.setModel(QStringListModel(tag_names))
    
    def _on_return_pressed(self):
        text = self._input.text().strip()
        if text:
            self.tag_added.emit(text)
            self._input.clear()
            self._update_completer()
    
    def focusInEvent(self, event):
        self._update_completer()
        super().focusInEvent(event)


class DetailPanel(QWidget):
    rating_changed = Signal(int, int)
    favorite_toggled = Signal(int, bool)
    tag_added = Signal(int, str)
    tag_removed = Signal(int, str)
    open_external = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_asset: Optional[Asset] = None
        self._setup_ui()
    
    def _setup_ui(self):
        self.setMinimumWidth(280)
        self.setMaximumWidth(360)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(16, 16, 16, 16)
        self._content_layout.setSpacing(16)
        
        self._setup_preview_section()
        self._setup_actions_section()
        self._setup_info_section()
        self._setup_rating_section()
        self._setup_tags_section()
        
        self._content_layout.addStretch()
        
        self._scroll_area.setWidget(self._content)
        main_layout.addWidget(self._scroll_area)
        
        self._setup_empty_state(main_layout)
        
        self._show_empty_state()
    
    def _setup_preview_section(self):
        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setMinimumHeight(200)
        self._preview_label.setMaximumHeight(280)
        self._preview_label.setScaledContents(False)
        self._content_layout.addWidget(self._preview_label)
    
    def _setup_actions_section(self):
        actions_widget = QWidget()
        actions_layout = QHBoxLayout(actions_widget)
        actions_layout.setContentsMargins(0, 0, 0, 0)
        actions_layout.setSpacing(8)
        
        self._favorite_btn = QPushButton("☆ 收藏")
        self._favorite_btn.setCheckable(True)
        self._favorite_btn.clicked.connect(self._on_favorite_clicked)
        actions_layout.addWidget(self._favorite_btn)
        
        self._open_btn = QPushButton("打开")
        self._open_btn.clicked.connect(self._on_open_clicked)
        actions_layout.addWidget(self._open_btn)
        
        self._content_layout.addWidget(actions_widget)
    
    def _setup_info_section(self):
        info_frame = QFrame()
        info_frame.setObjectName("card")
        info_layout = QGridLayout(info_frame)
        info_layout.setContentsMargins(12, 12, 12, 12)
        info_layout.setSpacing(8)
        info_layout.setColumnStretch(1, 1)
        
        self._info_labels = {}
        info_items = [
            ("filename", "文件名"),
            ("type", "类型"),
            ("size", "大小"),
            ("dimensions", "尺寸"),
            ("duration", "时长"),
            ("created", "创建时间"),
            ("modified", "修改时间"),
            ("path", "路径"),
        ]
        
        for row, (key, label) in enumerate(info_items):
            label_widget = QLabel(f"{label}:")
            label_widget.setObjectName("subtitleLabel")
            info_layout.addWidget(label_widget, row, 0, Qt.AlignTop)
            
            value_widget = QLabel()
            value_widget.setWordWrap(True)
            value_widget.setTextInteractionFlags(Qt.TextSelectableByMouse)
            info_layout.addWidget(value_widget, row, 1, Qt.AlignTop)
            
            self._info_labels[key] = value_widget
        
        self._content_layout.addWidget(info_frame)
    
    def _setup_rating_section(self):
        rating_widget = QWidget()
        rating_layout = QHBoxLayout(rating_widget)
        rating_layout.setContentsMargins(0, 0, 0, 0)
        
        rating_label = QLabel("评分:")
        rating_layout.addWidget(rating_label)
        
        self._star_rating = StarRatingWidget()
        self._star_rating.rating_changed.connect(self._on_rating_changed)
        rating_layout.addWidget(self._star_rating)
        
        rating_layout.addStretch()
        
        self._content_layout.addWidget(rating_widget)
    
    def _setup_tags_section(self):
        tags_frame = QFrame()
        tags_frame.setObjectName("card")
        tags_layout = QVBoxLayout(tags_frame)
        tags_layout.setContentsMargins(12, 12, 12, 12)
        tags_layout.setSpacing(8)
        
        tags_label = QLabel("标签")
        tags_label.setObjectName("sectionLabel")
        tags_layout.addWidget(tags_label)
        
        self._tags_container = QWidget()
        self._tags_layout = QHBoxLayout(self._tags_container)
        self._tags_layout.setContentsMargins(0, 0, 0, 0)
        self._tags_layout.setSpacing(4)
        self._tags_layout.addStretch()
        tags_layout.addWidget(self._tags_container)
        
        self._tag_input = TagInputWidget()
        self._tag_input.tag_added.connect(self._on_tag_added)
        tags_layout.addWidget(self._tag_input)
        
        self._content_layout.addWidget(tags_frame)
    
    def _setup_empty_state(self, main_layout: QVBoxLayout):
        self._empty_widget = QWidget()
        empty_layout = QVBoxLayout(self._empty_widget)
        empty_layout.setAlignment(Qt.AlignCenter)
        
        empty_label = QLabel("选择素材查看详情")
        empty_label.setAlignment(Qt.AlignCenter)
        empty_label.setObjectName("subtitleLabel")
        empty_layout.addWidget(empty_label)
        
        main_layout.addWidget(self._empty_widget)
    
    def _show_empty_state(self):
        self._scroll_area.hide()
        self._empty_widget.show()
    
    def _show_content(self):
        self._empty_widget.hide()
        self._scroll_area.show()
    
    def set_asset(self, asset: Asset):
        self._current_asset = asset
        if asset is None:
            self._show_empty_state()
            return
        
        self._show_content()
        self._update_preview()
        self._update_info()
        self._update_rating()
        self._update_favorite()
        self._update_tags()
    
    def _update_preview(self):
        if not self._current_asset:
            return
        
        thumbnail = None
        if self._current_asset.has_thumbnail and self._current_asset.thumbnail_path:
            thumbnail = load_thumbnail(self._current_asset.id)
        
        if thumbnail is None:
            thumbnail = create_placeholder_thumbnail((200, 200), (50, 50, 50))
        
        from PIL.ImageQt import ImageQt
        pixmap = QPixmap.fromImage(ImageQt(thumbnail))
        
        max_width = self._preview_label.width() - 16
        max_height = self._preview_label.maximumHeight()
        
        scaled = pixmap.scaled(
            max_width, max_height,
            Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self._preview_label.setPixmap(scaled)
    
    def _update_info(self):
        if not self._current_asset:
            return
        
        asset = self._current_asset
        
        self._info_labels["filename"].setText(asset.filename)
        
        type_names = {
            'image': '图片',
            'video': '视频',
            'audio': '音频',
            'document': '文档',
            'other': '其他'
        }
        self._info_labels["type"].setText(type_names.get(asset.asset_type, '未知'))
        
        self._info_labels["size"].setText(format_file_size(asset.file_size))
        
        if asset.width and asset.height:
            self._info_labels["dimensions"].setText(f"{asset.width} × {asset.height}")
            self._info_labels["dimensions"].parentWidget().show()
        else:
            self._info_labels["dimensions"].parentWidget().hide()
        
        if asset.duration:
            self._info_labels["duration"].setText(format_duration(asset.duration))
            self._info_labels["duration"].parentWidget().show()
        else:
            self._info_labels["duration"].parentWidget().hide()
        
        if asset.created_at:
            try:
                dt = datetime.fromisoformat(asset.created_at)
                self._info_labels["created"].setText(dt.strftime("%Y-%m-%d %H:%M"))
            except:
                self._info_labels["created"].setText(asset.created_at)
        
        if asset.modified_at:
            try:
                dt = datetime.fromisoformat(asset.modified_at)
                self._info_labels["modified"].setText(dt.strftime("%Y-%m-%d %H:%M"))
            except:
                self._info_labels["modified"].setText(asset.modified_at)
        
        self._info_labels["path"].setText(asset.filepath)
        self._info_labels["path"].setToolTip(asset.filepath)
    
    def _update_rating(self):
        if self._current_asset:
            self._star_rating.set_rating(self._current_asset.rating)
    
    def _update_favorite(self):
        if self._current_asset:
            is_favorite = self._current_asset.is_favorite
            self._favorite_btn.setChecked(is_favorite)
            self._favorite_btn.setText("★ 已收藏" if is_favorite else "☆ 收藏")
    
    def _update_tags(self):
        while self._tags_layout.count() > 1:
            item = self._tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        if self._current_asset:
            for tag_name in self._current_asset.tags:
                tag_widget = TagWidget(tag_name)
                tag_widget.tag_removed.connect(self._on_tag_removed)
                self._tags_layout.insertWidget(self._tags_layout.count() - 1, tag_widget)
    
    def _on_rating_changed(self, rating: int):
        if self._current_asset:
            self._current_asset.rating = rating
            db.set_asset_rating(self._current_asset.id, rating)
            self.rating_changed.emit(self._current_asset.id, rating)
    
    def _on_favorite_clicked(self):
        if self._current_asset:
            is_favorite = self._favorite_btn.isChecked()
            self._current_asset.is_favorite = is_favorite
            db.set_asset_favorite(self._current_asset.id, is_favorite)
            self._update_favorite()
            self.favorite_toggled.emit(self._current_asset.id, is_favorite)
    
    def _on_open_clicked(self):
        if self._current_asset:
            self.open_external.emit(self._current_asset.filepath)
    
    def _on_tag_added(self, tag_name: str):
        if self._current_asset:
            if tag_name not in self._current_asset.tags:
                self._current_asset.tags.append(tag_name)
                db.add_asset_tag(self._current_asset.id, tag_name)
                self._update_tags()
                self.tag_added.emit(self._current_asset.id, tag_name)
    
    def _on_tag_removed(self, tag_name: str):
        if self._current_asset:
            if tag_name in self._current_asset.tags:
                self._current_asset.tags.remove(tag_name)
                db.remove_asset_tag(self._current_asset.id, tag_name)
                self._update_tags()
                self.tag_removed.emit(self._current_asset.id, tag_name)
    
    def update_asset(self, asset: Asset):
        if self._current_asset and self._current_asset.id == asset.id:
            self._current_asset = asset
            self._update_info()
            self._update_rating()
            self._update_favorite()
            self._update_tags()
    
    def clear(self):
        self._current_asset = None
        self._show_empty_state()
