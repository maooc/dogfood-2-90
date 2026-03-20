import os
import sys
from typing import List, Optional, Dict

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QGridLayout, QListView, QAbstractItemView,
    QStyledItemDelegate, QStyle, QApplication, QSizePolicy
)
from PySide6.QtCore import (
    Qt, Signal, QSize, QRect, QPoint, QModelIndex, 
    QAbstractListModel, QEvent, QTimer
)
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QPen, QBrush

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import THUMBNAIL_SIZE, THEME_DARK
from database.models import Asset
from utils.image_utils import load_thumbnail, create_placeholder_thumbnail
from utils.file_utils import format_file_size


class AssetItemWidget(QWidget):
    clicked = Signal(int)
    double_clicked = Signal(int)
    favorite_toggled = Signal(int, bool)
    context_menu_requested = Signal(int, QPoint)
    thumbnail_requested = Signal(int)
    
    def __init__(self, asset: Asset, thumbnail_size: int = 180, parent=None):
        super().__init__(parent)
        self.asset = asset
        self.thumbnail_size = thumbnail_size
        self._is_selected = False
        self._is_hovered = False
        self._thumbnail_loaded = False
        
        self._setup_ui()
        self._load_thumbnail_async()
    
    def _setup_ui(self):
        self.setFixedSize(self.thumbnail_size + 16, self.thumbnail_size + 60)
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        self.thumbnail_frame = QFrame()
        self.thumbnail_frame.setFixedSize(self.thumbnail_size, self.thumbnail_size)
        self.thumbnail_frame.setObjectName("thumbnailFrame")
        thumbnail_layout = QVBoxLayout(self.thumbnail_frame)
        thumbnail_layout.setContentsMargins(0, 0, 0, 0)
        
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setAlignment(Qt.AlignCenter)
        self.thumbnail_label.setScaledContents(True)
        thumbnail_layout.addWidget(self.thumbnail_label)
        
        layout.addWidget(self.thumbnail_frame, 0, Qt.AlignHCenter)
        
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        self.name_label = QLabel(self.asset.filename)
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        self.name_label.setMaximumHeight(32)
        font = self.name_label.font()
        font.setPointSize(10)
        self.name_label.setFont(font)
        info_layout.addWidget(self.name_label)
        
        size_text = format_file_size(self.asset.file_size)
        self.size_label = QLabel(size_text)
        self.size_label.setAlignment(Qt.AlignCenter)
        self.size_label.setObjectName("subtitleLabel")
        font = self.size_label.font()
        font.setPointSize(9)
        self.size_label.setFont(font)
        info_layout.addWidget(self.size_label)
        
        layout.addLayout(info_layout)
        
        self.favorite_btn = QPushButton()
        self.favorite_btn.setFixedSize(24, 24)
        self.favorite_btn.setText("★" if self.asset.is_favorite else "☆")
        self.favorite_btn.setToolTip("收藏" if not self.asset.is_favorite else "取消收藏")
        self.favorite_btn.setParent(self)
        self.favorite_btn.move(self.width() - 32, 8)
        self.favorite_btn.clicked.connect(self._on_favorite_clicked)
        self.favorite_btn.hide()
    
    def _load_thumbnail_async(self):
        QTimer.singleShot(10, self._load_thumbnail)
    
    def _load_thumbnail(self):
        if self._thumbnail_loaded:
            return
        
        thumbnail = None
        if self.asset.has_thumbnail and self.asset.thumbnail_path:
            thumbnail = load_thumbnail(self.asset.id)
        
        if thumbnail is None:
            if not self.asset.has_thumbnail:
                self.thumbnail_requested.emit(self.asset.id)
            
            placeholder = create_placeholder_thumbnail(
                (self.thumbnail_size, self.thumbnail_size),
                (50, 50, 50)
            )
            type_icons = {
                'image': '🖼',
                'video': '🎬',
                'audio': '🎵',
                'document': '📄',
                'other': '📁'
            }
            icon = type_icons.get(self.asset.asset_type, '📁')
            
            painter = QPainter(placeholder)
            painter.setPen(QColor(120, 120, 120))
            font = QFont()
            font.setPointSize(48)
            painter.setFont(font)
            painter.drawText(placeholder.rect(), Qt.AlignCenter, icon)
            painter.end()
            
            thumbnail = placeholder
        
        if thumbnail:
            pixmap = self._pixmap_from_image(thumbnail)
            scaled = pixmap.scaled(
                self.thumbnail_size, self.thumbnail_size,
                Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.thumbnail_label.setPixmap(scaled)
            self._thumbnail_loaded = True
    
    def _pixmap_from_image(self, image) -> QPixmap:
        from PIL.ImageQt import ImageQt
        return QPixmap.fromImage(ImageQt(image))
    
    def set_selected(self, selected: bool):
        self._is_selected = selected
        self.update()
    
    def is_selected(self) -> bool:
        return self._is_selected
    
    def enterEvent(self, event):
        self._is_hovered = True
        self.favorite_btn.show()
        self.update()
    
    def leaveEvent(self, event):
        self._is_hovered = False
        if not self.asset.is_favorite:
            self.favorite_btn.hide()
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        colors = THEME_DARK
        
        if self._is_selected:
            painter.setBrush(QBrush(QColor(colors['bg_selected'])))
            painter.setPen(QPen(QColor(colors['accent']), 2))
        elif self._is_hovered:
            painter.setBrush(QBrush(QColor(colors['bg_hover'])))
            painter.setPen(Qt.NoPen)
        else:
            painter.setBrush(QBrush(QColor(colors['bg_secondary'])))
            painter.setPen(Qt.NoPen)
        
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 8, 8)
        
        super().paintEvent(event)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.asset.id)
        elif event.button() == Qt.RightButton:
            self.context_menu_requested.emit(self.asset.id, event.globalPos())
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self.asset.id)
    
    def _on_favorite_clicked(self):
        self.asset.is_favorite = not self.asset.is_favorite
        self.favorite_btn.setText("★" if self.asset.is_favorite else "☆")
        self.favorite_btn.setToolTip("取消收藏" if self.asset.is_favorite else "收藏")
        self.favorite_toggled.emit(self.asset.id, self.asset.is_favorite)
    
    def update_asset(self, asset: Asset):
        self.asset = asset
        self.favorite_btn.setText("★" if self.asset.is_favorite else "☆")
        self.favorite_btn.setToolTip("取消收藏" if self.asset.is_favorite else "收藏")
        if self.asset.is_favorite:
            self.favorite_btn.show()
        self.update()


class AssetGridView(QWidget):
    asset_selected = Signal(int)
    asset_double_clicked = Signal(int)
    selection_changed = Signal(list)
    favorite_toggled = Signal(int, bool)
    context_menu_requested = Signal(list, QPoint)
    thumbnail_requested = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._assets: List[Asset] = []
        self._item_widgets: Dict[int, AssetItemWidget] = {}
        self._selected_ids: set = set()
        self._thumbnail_size = 180
        self._columns = 4
        
        self._setup_ui()
    
    def _setup_ui(self):
        self.setObjectName("assetGridView")
        
        self._main_layout = QVBoxLayout(self)
        self._main_layout.setContentsMargins(0, 0, 0, 0)
        self._main_layout.setSpacing(0)
        
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._scroll_area.setObjectName("gridScrollArea")
        
        self._container = QWidget()
        self._container.setObjectName("gridContainer")
        
        self._grid_layout = QGridLayout(self._container)
        self._grid_layout.setContentsMargins(12, 12, 12, 12)
        self._grid_layout.setSpacing(12)
        self._grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        self._scroll_area.setWidget(self._container)
        self._main_layout.addWidget(self._scroll_area)
        
        self._empty_label = QLabel("暂无素材\n点击左侧「+」导入文件夹")
        self._empty_label.setAlignment(Qt.AlignCenter)
        self._empty_label.setObjectName("emptyLabel")
        self._empty_label.hide()
        self._main_layout.addWidget(self._empty_label)
    
    def set_assets(self, assets: List[Asset]):
        self._clear_grid()
        self._assets = assets
        self._selected_ids.clear()
        
        if not assets:
            self._scroll_area.hide()
            self._empty_label.show()
            return
        
        self._scroll_area.show()
        self._empty_label.hide()
        
        self._update_columns()
        self._populate_grid()
    
    def _clear_grid(self):
        for widget in self._item_widgets.values():
            widget.deleteLater()
        self._item_widgets.clear()
        
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def _update_columns(self):
        available_width = self._scroll_area.viewport().width() - 24
        self._columns = max(1, available_width // (self._thumbnail_size + 28))
    
    def _populate_grid(self):
        for i, asset in enumerate(self._assets):
            row = i // self._columns
            col = i % self._columns
            
            item_widget = AssetItemWidget(asset, self._thumbnail_size)
            item_widget.clicked.connect(self._on_item_clicked)
            item_widget.double_clicked.connect(self._on_item_double_clicked)
            item_widget.favorite_toggled.connect(self._on_favorite_toggled)
            item_widget.context_menu_requested.connect(self._on_context_menu)
            item_widget.thumbnail_requested.connect(self.thumbnail_requested.emit)
            
            self._grid_layout.addWidget(item_widget, row, col)
            self._item_widgets[asset.id] = item_widget
    
    def _on_item_clicked(self, asset_id: int):
        modifiers = QApplication.keyboardModifiers()
        
        if modifiers & Qt.ControlModifier:
            if asset_id in self._selected_ids:
                self._selected_ids.remove(asset_id)
            else:
                self._selected_ids.add(asset_id)
        elif modifiers & Qt.ShiftModifier and self._selected_ids:
            pass
        else:
            self._selected_ids = {asset_id}
        
        self._update_selection()
        self.asset_selected.emit(asset_id)
        self.selection_changed.emit(list(self._selected_ids))
    
    def _on_item_double_clicked(self, asset_id: int):
        self.asset_double_clicked.emit(asset_id)
    
    def _on_favorite_toggled(self, asset_id: int, is_favorite: bool):
        self.favorite_toggled.emit(asset_id, is_favorite)
    
    def _on_context_menu(self, asset_id: int, pos: QPoint):
        if asset_id not in self._selected_ids:
            self._selected_ids = {asset_id}
            self._update_selection()
        self.context_menu_requested.emit(list(self._selected_ids), pos)
    
    def _update_selection(self):
        for asset_id, widget in self._item_widgets.items():
            widget.set_selected(asset_id in self._selected_ids)
    
    def get_selected_assets(self) -> List[int]:
        return list(self._selected_ids)
    
    def clear_selection(self):
        self._selected_ids.clear()
        self._update_selection()
        self.selection_changed.emit([])
    
    def select_all(self):
        self._selected_ids = {asset.id for asset in self._assets}
        self._update_selection()
        self.selection_changed.emit(list(self._selected_ids))
    
    def update_asset(self, asset: Asset):
        if asset.id in self._item_widgets:
            self._item_widgets[asset.id].update_asset(asset)
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._assets:
            old_columns = self._columns
            self._update_columns()
            if old_columns != self._columns:
                self._clear_grid()
                self._populate_grid()
    
    def set_thumbnail_size(self, size: int):
        self._thumbnail_size = size
        self._clear_grid()
        self._populate_grid()


class AssetListView(QWidget):
    asset_selected = Signal(int)
    asset_double_clicked = Signal(int)
    selection_changed = Signal(list)
    favorite_toggled = Signal(int, bool)
    context_menu_requested = Signal(list, QPoint)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._assets: List[Asset] = []
        self._selected_ids: set = set()
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self._list_widget = QListView()
        self._list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self._list_widget.setAlternatingRowColors(True)
        self._list_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        
        self._model = AssetListModel()
        self._list_widget.setModel(self._model)
        
        self._delegate = AssetListDelegate()
        self._list_widget.setItemDelegate(self._delegate)
        
        layout.addWidget(self._list_widget)
        
        self._list_widget.clicked.connect(self._on_clicked)
        self._list_widget.doubleClicked.connect(self._on_double_clicked)
        self._list_widget.customContextMenuRequested.connect(self._on_context_menu)
        self._list_widget.selectionModel().selectionChanged.connect(self._on_selection_changed)
    
    def set_assets(self, assets: List[Asset]):
        self._assets = assets
        self._model.set_assets(assets)
        self._selected_ids.clear()
    
    def _on_clicked(self, index: QModelIndex):
        asset_id = index.data(Qt.UserRole)
        self.asset_selected.emit(asset_id)
    
    def _on_double_clicked(self, index: QModelIndex):
        asset_id = index.data(Qt.UserRole)
        self.asset_double_clicked.emit(asset_id)
    
    def _on_selection_changed(self, selected, deselected):
        self._selected_ids = {
            self._list_widget.model().index(i, 0).data(Qt.UserRole)
            for i in range(self._list_widget.model().rowCount())
            if self._list_widget.selectionModel().isRowSelected(i, QModelIndex())
        }
        self.selection_changed.emit(list(self._selected_ids))
    
    def _on_context_menu(self, pos: QPoint):
        index = self._list_widget.indexAt(pos)
        if index.isValid():
            asset_id = index.data(Qt.UserRole)
            if asset_id not in self._selected_ids:
                self._selected_ids = {asset_id}
            self.context_menu_requested.emit(list(self._selected_ids), self._list_widget.mapToGlobal(pos))
    
    def get_selected_assets(self) -> List[int]:
        return list(self._selected_ids)
    
    def clear_selection(self):
        self._list_widget.clearSelection()
        self._selected_ids.clear()
        self.selection_changed.emit([])
    
    def select_all(self):
        self._list_widget.selectAll()
    
    def update_asset(self, asset: Asset):
        self._model.update_asset(asset)


class AssetListModel(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._assets: List[Asset] = []
    
    def set_assets(self, assets: List[Asset]):
        self.beginResetModel()
        self._assets = assets
        self.endResetModel()
    
    def rowCount(self, parent=QModelIndex()):
        return len(self._assets)
    
    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid() or index.row() >= len(self._assets):
            return None
        
        asset = self._assets[index.row()]
        
        if role == Qt.DisplayRole:
            return asset.filename
        elif role == Qt.UserRole:
            return asset.id
        elif role == Qt.UserRole + 1:
            return asset
        elif role == Qt.ToolTipRole:
            return f"{asset.filename}\n{format_file_size(asset.file_size)}"
        
        return None
    
    def update_asset(self, asset: Asset):
        for i, a in enumerate(self._assets):
            if a.id == asset.id:
                self._assets[i] = asset
                index = self.index(i, 0)
                self.dataChanged.emit(index, index)
                break


class AssetListDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._row_height = 48
    
    def sizeHint(self, option, index):
        return QSize(option.rect.width(), self._row_height)
    
    def paint(self, painter: QPainter, option, index: QModelIndex):
        asset: Asset = index.data(Qt.UserRole + 1)
        if not asset:
            return
        
        colors = THEME_DARK
        
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        
        if option.state & QStyle.State_Selected:
            painter.setBrush(QBrush(QColor(colors['bg_selected'])))
        elif option.state & QStyle.State_MouseOver:
            painter.setBrush(QBrush(QColor(colors['bg_hover'])))
        else:
            painter.setBrush(QBrush(Qt.transparent))
        
        painter.setPen(Qt.NoPen)
        painter.drawRect(option.rect)
        
        icon_rect = QRect(option.rect.left() + 8, option.rect.top() + 4, 40, 40)
        type_icons = {
            'image': '🖼',
            'video': '🎬',
            'audio': '🎵',
            'document': '📄',
            'other': '📁'
        }
        icon = type_icons.get(asset.asset_type, '📁')
        painter.setFont(QFont("Segoe UI", 20))
        painter.setPen(QColor(colors['text_secondary']))
        painter.drawText(icon_rect, Qt.AlignCenter, icon)
        
        name_rect = QRect(icon_rect.right() + 12, option.rect.top() + 8, 
                         option.rect.width() - 200, 20)
        painter.setFont(QFont("Segoe UI", 11))
        painter.setPen(QColor(colors['text_primary']))
        painter.drawText(name_rect, Qt.AlignLeft | Qt.AlignVCenter, asset.filename)
        
        size_rect = QRect(icon_rect.right() + 12, option.rect.top() + 28,
                         100, 16)
        painter.setFont(QFont("Segoe UI", 9))
        painter.setPen(QColor(colors['text_secondary']))
        painter.drawText(size_rect, Qt.AlignLeft | Qt.AlignVCenter, 
                        format_file_size(asset.file_size))
        
        if asset.is_favorite:
            star_rect = QRect(option.rect.right() - 40, option.rect.top() + 14, 24, 24)
            painter.setFont(QFont("Segoe UI", 14))
            painter.setPen(QColor(colors['star_filled']))
            painter.drawText(star_rect, Qt.AlignCenter, "★")
        
        if asset.rating > 0:
            rating_rect = QRect(option.rect.right() - 120, option.rect.top() + 16, 60, 16)
            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor(colors['text_secondary']))
            painter.drawText(rating_rect, Qt.AlignRight | Qt.AlignVCenter,
                           "★" * asset.rating + "☆" * (5 - asset.rating))
        
        painter.restore()


class AssetViewWidget(QWidget):
    asset_selected = Signal(object)
    asset_double_clicked = Signal(object)
    selection_changed = Signal(list)
    favorite_toggled = Signal(int, bool)
    thumbnail_requested = Signal(int)
    context_menu_requested = Signal(list, QPoint)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_view = "grid"
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self._stack = QWidget()
        self._stack_layout = QVBoxLayout(self._stack)
        self._stack_layout.setContentsMargins(0, 0, 0, 0)
        
        self._grid_view = AssetGridView()
        self._list_view = AssetListView()
        
        self._list_view.hide()
        
        self._stack_layout.addWidget(self._grid_view)
        self._stack_layout.addWidget(self._list_view)
        
        layout.addWidget(self._stack)
        
        self._connect_signals()
    
    def _connect_signals(self):
        for view in [self._grid_view, self._list_view]:
            view.asset_selected.connect(self._forward_asset_selected)
            view.asset_double_clicked.connect(self._forward_asset_double_clicked)
            view.selection_changed.connect(self.selection_changed.emit)
            view.favorite_toggled.connect(self.favorite_toggled.emit)
            view.context_menu_requested.connect(self.context_menu_requested.emit)
        
        self._grid_view.thumbnail_requested.connect(self.thumbnail_requested.emit)
    
    def _forward_asset_selected(self, asset_id: int):
        asset = self._get_asset_by_id(asset_id)
        if asset:
            self.asset_selected.emit(asset)
    
    def _forward_asset_double_clicked(self, asset_id: int):
        asset = self._get_asset_by_id(asset_id)
        if asset:
            self.asset_double_clicked.emit(asset)
    
    def _get_asset_by_id(self, asset_id: int) -> Optional[Asset]:
        from database.models import db
        return db.get_asset(asset_id)
    
    def set_assets(self, assets: List[Asset]):
        self._grid_view.set_assets(assets)
        self._list_view.set_assets(assets)
    
    def set_view(self, view_type: str):
        self._current_view = view_type
        if view_type == "grid":
            self._grid_view.show()
            self._list_view.hide()
        else:
            self._grid_view.hide()
            self._list_view.show()
    
    def get_selected_assets(self) -> List[int]:
        if self._current_view == "grid":
            return self._grid_view.get_selected_assets()
        return self._list_view.get_selected_assets()
    
    def clear_selection(self):
        self._grid_view.clear_selection()
        self._list_view.clear_selection()
    
    def select_all(self):
        if self._current_view == "grid":
            self._grid_view.select_all()
        else:
            self._list_view.select_all()
    
    def update_asset(self, asset: Asset):
        self._grid_view.update_asset(asset)
        self._list_view.update_asset(asset)
