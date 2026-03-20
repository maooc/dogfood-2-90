from typing import List, Dict, Any, Optional, Set
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGridLayout, QListWidget, 
    QListWidgetItem, QLabel, QScrollArea, QFrame,
    QAbstractItemView, QHBoxLayout, QPushButton, QMenu
)
from PySide6.QtCore import Signal, Qt, QSize
from PySide6.QtGui import QPixmap, QImage, QFont, QFontMetrics, QAction, QCursor

from app.core.database import Database
from app.services.thumbnail import ThumbnailService
from app.ui.styles import COLORS
from app.utils.file_utils import format_file_size


class AssetItemWidget(QWidget):
    """素材项控件（网格视图）"""
    
    def __init__(self, asset: dict, parent=None):
        super().__init__(parent)
        self.asset = asset
        self._selected = False
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        self.setFixedSize(180, 200)
        self._update_style()
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        # 缩略图区域
        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(164, 140)
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS['bg_secondary']};
                border-radius: 6px;
            }}
        """)
        layout.addWidget(self.thumb_label)
        
        # 文件名
        name = self.asset.get('name', 'Unknown')
        if len(name) > 20:
            name = name[:17] + "..."
        
        self.name_label = QLabel(name)
        self.name_label.setFont(QFont("Inter", 10))
        self.name_label.setStyleSheet(f"color: {COLORS['text_primary']};")
        self.name_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.name_label)
        
        # 文件信息
        size = format_file_size(self.asset.get('size', 0))
        self.info_label = QLabel(size)
        self.info_label.setFont(QFont("Inter", 9))
        self.info_label.setStyleSheet(f"color: {COLORS['text_muted']};")
        self.info_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.info_label)
        
        # 选中标记
        self.check_label = QLabel("✓")
        self.check_label.setFixedSize(24, 24)
        self.check_label.setAlignment(Qt.AlignCenter)
        self.check_label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS['primary']};
                color: white;
                border-radius: 12px;
                font-weight: bold;
            }}
        """)
        self.check_label.move(8, 8)
        self.check_label.hide()
    
    def _update_style(self):
        """更新样式"""
        if self._selected:
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {COLORS['primary_light']};
                    border: 2px solid {COLORS['primary']};
                    border-radius: 8px;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: {COLORS['bg_tertiary']};
                    border-radius: 8px;
                }}
                QWidget:hover {{
                    background-color: {COLORS['bg_hover']};
                }}
            """)
    
    def set_selected(self, selected: bool):
        """设置选中状态"""
        self._selected = selected
        self._update_style()
        if selected:
            self.check_label.show()
        else:
            self.check_label.hide()
    
    def is_selected(self) -> bool:
        """是否选中"""
        return self._selected
    
    def set_thumbnail(self, pixmap: QPixmap):
        """设置缩略图"""
        scaled = pixmap.scaled(
            164, 140,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        self.thumb_label.setPixmap(scaled)


class BatchOperationBar(QWidget):
    """批量操作栏"""
    
    batch_tag = Signal()
    batch_rating = Signal()
    batch_favorite = Signal()
    batch_folder = Signal()
    batch_delete = Signal()
    clear_selection = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.hide()
    
    def _setup_ui(self):
        """设置UI"""
        self.setFixedHeight(48)
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['primary']};
                border-bottom: 1px solid {COLORS['border']};
            }}
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(12)
        
        # 选中数量
        self.count_label = QLabel("已选择 0 项")
        self.count_label.setStyleSheet("color: white; font-weight: 600;")
        layout.addWidget(self.count_label)
        
        layout.addStretch()
        
        # 批量操作按钮
        btn_style = """
            QPushButton {
                background-color: rgba(255, 255, 255, 0.2);
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.3);
            }
        """
        
        tag_btn = QPushButton("🏷️ 标签")
        tag_btn.setStyleSheet(btn_style)
        tag_btn.clicked.connect(self.batch_tag.emit)
        layout.addWidget(tag_btn)
        
        rating_btn = QPushButton("⭐ 评分")
        rating_btn.setStyleSheet(btn_style)
        rating_btn.clicked.connect(self.batch_rating.emit)
        layout.addWidget(rating_btn)
        
        favorite_btn = QPushButton("❤️ 收藏")
        favorite_btn.setStyleSheet(btn_style)
        favorite_btn.clicked.connect(self.batch_favorite.emit)
        layout.addWidget(favorite_btn)
        
        folder_btn = QPushButton("📁 归类")
        folder_btn.setStyleSheet(btn_style)
        folder_btn.clicked.connect(self.batch_folder.emit)
        layout.addWidget(folder_btn)
        
        layout.addSpacing(16)
        
        # 分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setStyleSheet("background-color: rgba(255, 255, 255, 0.3);")
        separator.setFixedWidth(1)
        separator.setFixedHeight(24)
        layout.addWidget(separator)
        
        layout.addSpacing(16)
        
        clear_btn = QPushButton("清除选择")
        clear_btn.setStyleSheet(btn_style)
        clear_btn.clicked.connect(self.clear_selection.emit)
        layout.addWidget(clear_btn)
    
    def update_count(self, count: int):
        """更新选中数量"""
        self.count_label.setText(f"已选择 {count} 项")
        if count > 0:
            self.show()
        else:
            self.hide()


class ContentView(QWidget):
    """内容展示区"""
    
    asset_selected = Signal(dict)
    asset_double_clicked = Signal(dict)
    selection_changed = Signal(list)  # 选中项改变，返回选中素材列表
    batch_operation_completed = Signal(str)  # 批量操作完成，返回操作类型
    
    def __init__(self, db: Database, thumbnail_service: ThumbnailService, parent=None):
        super().__init__(parent)
        self.db = db
        self.thumbnail_service = thumbnail_service
        self._assets: List[dict] = []
        self._current_view_mode = 'grid'
        self._selected_asset = None
        self._selected_assets: Set[int] = set()  # 多选模式下的选中ID集合
        self._asset_widgets: Dict[int, AssetItemWidget] = {}  # asset_id -> widget
        self._batch_mode = False
        self._last_clicked_index = -1
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['bg_primary']};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 批量操作栏
        self.batch_bar = BatchOperationBar(self)
        self.batch_bar.batch_tag.connect(self._on_batch_tag)
        self.batch_bar.batch_rating.connect(self._on_batch_rating)
        self.batch_bar.batch_favorite.connect(self._on_batch_favorite)
        self.batch_bar.batch_folder.connect(self._on_batch_folder)
        self.batch_bar.clear_selection.connect(self.clear_selection)
        layout.addWidget(self.batch_bar)
        
        # 内容区域
        content_container = QWidget()
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(16, 16, 16, 16)
        content_layout.setSpacing(0)
        
        # 滚动区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)
        
        # 网格视图容器
        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(12)
        self.grid_layout.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        
        # 列表视图
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                background-color: transparent;
                border: none;
                outline: none;
            }}
            QListWidget::item {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border-radius: 6px;
                padding: 12px;
                margin: 4px 0;
            }}
            QListWidget::item:hover {{
                background-color: {COLORS['bg_hover']};
            }}
            QListWidget::item:selected {{
                background-color: {COLORS['primary']};
            }}
        """)
        self.list_widget.setSpacing(4)
        self.list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list_widget.itemClicked.connect(self._on_list_item_clicked)
        self.list_widget.itemDoubleClicked.connect(self._on_list_item_double_clicked)
        
        # 默认显示网格视图
        self.scroll_area.setWidget(self.grid_container)
        content_layout.addWidget(self.scroll_area)
        
        # 空状态提示
        self.empty_label = QLabel("暂无素材\n点击右上角导入文件夹")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_muted']};
                font-size: 14px;
            }}
        """)
        self.empty_label.hide()
        content_layout.addWidget(self.empty_label)
        
        layout.addWidget(content_container)
    
    def set_batch_mode(self, enabled: bool):
        """设置批量模式"""
        self._batch_mode = enabled
        if not enabled:
            self.clear_selection()
        else:
            # 更新批量操作栏显示
            self.batch_bar.update_count(len(self._selected_assets))
    
    def clear_selection(self):
        """清除所有选择"""
        self._selected_assets.clear()
        for widget in self._asset_widgets.values():
            widget.set_selected(False)
        self.list_widget.clearSelection()
        self.batch_bar.update_count(0)
        self.selection_changed.emit([])
    
    def set_assets(self, assets: List[dict]):
        """设置素材列表"""
        self._assets = assets
        self._asset_widgets.clear()
        self._selected_assets.clear()
        self.batch_bar.update_count(0)
        
        # 清空现有内容
        self._clear_grid()
        self.list_widget.clear()
        
        if not assets:
            self.empty_label.show()
            self.scroll_area.hide()
            return
        
        self.empty_label.hide()
        self.scroll_area.show()
        
        # 根据视图模式显示
        if self._current_view_mode == 'grid':
            self._show_grid_view()
        else:
            self._show_list_view()
    
    def _clear_grid(self):
        """清空网格"""
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def _show_grid_view(self):
        """显示网格视图"""
        self.scroll_area.takeWidget()
        self.scroll_area.setWidget(self.grid_container)
        
        self._clear_grid()
        
        # 计算每行显示的列数
        container_width = self.scroll_area.viewport().width() - 32
        item_width = 180 + 12  # 宽度 + 间距
        columns = max(1, container_width // item_width)
        
        for i, asset in enumerate(self._assets):
            widget = AssetItemWidget(asset)
            widget.mousePressEvent = lambda e, idx=i, a=asset: self._on_asset_click(e, idx, a)
            widget.mouseDoubleClickEvent = lambda e, a=asset: self._on_asset_double_click(a)
            
            self._asset_widgets[asset['id']] = widget
            self.grid_layout.addWidget(widget, i // columns, i % columns)
            
            # 恢复选中状态
            if asset['id'] in self._selected_assets:
                widget.set_selected(True)
            
            # 加载缩略图
            self._load_thumbnail(asset, widget)
    
    def _show_list_view(self):
        """显示列表视图"""
        self.scroll_area.takeWidget()
        self.scroll_area.setWidget(self.list_widget)
        
        self.list_widget.clear()
        
        for asset in self._assets:
            name = asset.get('name', 'Unknown')
            size = format_file_size(asset.get('size', 0))
            file_type = asset.get('file_type', 'other')
            rating = "⭐" * asset.get('rating', 0)
            favorite = "❤️" if asset.get('is_favorite') else ""
            
            item_text = f"{name}  |  {size}  |  {file_type}  {rating}  {favorite}"
            
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, asset)
            item.setSizeHint(QSize(0, 48))
            self.list_widget.addItem(item)
    
    def _load_thumbnail(self, asset: dict, widget: AssetItemWidget):
        """加载缩略图"""
        pixmap = self.thumbnail_service.get_thumbnail_pixmap(
            asset, (164, 140)
        )
        if pixmap:
            widget.set_thumbnail(pixmap)
    
    def update_thumbnail(self, asset_id: int, path: str):
        """更新缩略图"""
        if asset_id in self._asset_widgets:
            widget = self._asset_widgets[asset_id]
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                widget.set_thumbnail(pixmap)
    
    def set_view_mode(self, mode: str):
        """设置视图模式"""
        if mode != self._current_view_mode:
            self._current_view_mode = mode
            self.set_assets(self._assets)
    
    def _on_asset_click(self, event, index: int, asset: dict):
        """素材点击"""
        if self._batch_mode or event.modifiers() & Qt.ControlModifier:
            # 批量模式或Ctrl点击 - 切换选中
            self._toggle_selection(asset['id'], index)
        elif event.modifiers() & Qt.ShiftModifier and self._last_clicked_index >= 0:
            # Shift点击 - 范围选择
            self._range_selection(self._last_clicked_index, index)
        else:
            # 普通点击 - 单选
            self.clear_selection()
            self._selected_assets.add(asset['id'])
            if asset['id'] in self._asset_widgets:
                self._asset_widgets[asset['id']].set_selected(True)
            self._last_clicked_index = index
            self.asset_selected.emit(asset)
        
        self.batch_bar.update_count(len(self._selected_assets))
        self._emit_selection_changed()
    
    def _on_asset_double_click(self, asset: dict):
        """素材双击"""
        self.asset_double_clicked.emit(asset)
    
    def _toggle_selection(self, asset_id: int, index: int):
        """切换选中状态"""
        if asset_id in self._selected_assets:
            self._selected_assets.discard(asset_id)
            if asset_id in self._asset_widgets:
                self._asset_widgets[asset_id].set_selected(False)
        else:
            self._selected_assets.add(asset_id)
            if asset_id in self._asset_widgets:
                self._asset_widgets[asset_id].set_selected(True)
        self._last_clicked_index = index
    
    def _range_selection(self, start: int, end: int):
        """范围选择"""
        min_idx = min(start, end)
        max_idx = max(start, end)
        
        for i in range(min_idx, max_idx + 1):
            if i < len(self._assets):
                asset_id = self._assets[i]['id']
                self._selected_assets.add(asset_id)
                if asset_id in self._asset_widgets:
                    self._asset_widgets[asset_id].set_selected(True)
    
    def _on_list_item_clicked(self, item: QListWidgetItem):
        """列表项点击"""
        asset = item.data(Qt.UserRole)
        self.asset_selected.emit(asset)
    
    def _on_list_item_double_clicked(self, item: QListWidgetItem):
        """列表项双击"""
        asset = item.data(Qt.UserRole)
        self.asset_double_clicked.emit(asset)
    
    def _emit_selection_changed(self):
        """发送选择改变信号"""
        selected_assets = [a for a in self._assets if a['id'] in self._selected_assets]
        self.selection_changed.emit(selected_assets)
    
    def get_selected_assets(self) -> List[dict]:
        """获取选中的素材"""
        return [a for a in self._assets if a['id'] in self._selected_assets]
    
    # ==================== 批量操作 ====================
    
    def _on_batch_tag(self):
        """批量添加标签"""
        selected = self.get_selected_assets()
        if not selected:
            return
        
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QListWidget, QLineEdit, QPushButton, QHBoxLayout
        
        dialog = QDialog(self)
        dialog.setWindowTitle("批量添加标签")
        dialog.setFixedSize(300, 400)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['bg_secondary']};
            }}
            QLabel {{
                color: {COLORS['text_primary']};
            }}
            QListWidget {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
            }}
            QLineEdit {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 8px;
            }}
        """)
        
        layout = QVBoxLayout(dialog)
        
        # 现有标签
        layout.addWidget(QLabel("选择或输入标签:"))
        
        tag_list = QListWidget()
        tag_list.setSelectionMode(QAbstractItemView.MultiSelection)
        existing_tags = self.db.get_tags()
        for tag in existing_tags:
            item = QListWidgetItem(tag['name'])
            item.setData(Qt.UserRole, tag['id'])
            tag_list.addItem(item)
        layout.addWidget(tag_list)
        
        # 新标签输入
        layout.addWidget(QLabel("或创建新标签:"))
        new_tag_input = QLineEdit()
        new_tag_input.setPlaceholderText("输入新标签名称")
        layout.addWidget(new_tag_input)
        
        # 按钮
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
            }}
        """)
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 8px 16px;
            }}
        """)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        
        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)
        
        if dialog.exec() == QDialog.Accepted:
            asset_ids = [a['id'] for a in selected]
            tag_ids = []
            
            # 获取选中的现有标签
            for item in tag_list.selectedItems():
                tag_ids.append(item.data(Qt.UserRole))
            
            # 创建新标签
            new_tag_name = new_tag_input.text().strip()
            if new_tag_name:
                tag_id = self.db.add_tag(new_tag_name)
                tag_ids.append(tag_id)
            
            # 批量添加标签关联
            if tag_ids:
                self.db.batch_add_tags_to_assets(asset_ids, tag_ids)
                # 同时更新素材的tags字段
                for asset_id in asset_ids:
                    asset = self.db.get_asset(asset_id)
                    if asset:
                        current_tags = set(asset.get('tags', []))
                        for tag_id in tag_ids:
                            tag = next((t for t in existing_tags if t['id'] == tag_id), None)
                            if tag:
                                current_tags.add(tag['name'])
                        self.db.update_asset(asset_id, {'tags': list(current_tags)})
                
                # 发送操作完成信号
                self.batch_operation_completed.emit("tag")
    
    def _on_batch_rating(self):
        """批量评分"""
        selected = self.get_selected_assets()
        if not selected:
            return
        
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
        
        dialog = QDialog(self)
        dialog.setWindowTitle("批量评分")
        dialog.setFixedSize(300, 150)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['bg_secondary']};
            }}
            QLabel {{
                color: {COLORS['text_primary']};
            }}
        """)
        
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("选择评分:"))
        
        rating_layout = QHBoxLayout()
        for rating in range(6):
            btn = QPushButton("⭐" * rating if rating > 0 else "清除")
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['bg_tertiary']};
                    color: {COLORS['text_primary']};
                    border: 1px solid {COLORS['border']};
                    border-radius: 6px;
                    padding: 8px;
                }}
            """)
            btn.clicked.connect(lambda checked, r=rating: self._apply_batch_rating(r, selected, dialog))
            rating_layout.addWidget(btn)
        
        layout.addLayout(rating_layout)
        dialog.exec()
    
    def _apply_batch_rating(self, rating: int, assets: List[dict], dialog):
        """应用批量评分"""
        asset_ids = [a['id'] for a in assets]
        self.db.batch_update_assets(asset_ids, {'rating': rating})
        dialog.accept()
        # 发送操作完成信号
        self.batch_operation_completed.emit("rating")
    
    def _on_batch_favorite(self):
        """批量收藏"""
        selected = self.get_selected_assets()
        if not selected:
            return
        
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
        
        dialog = QDialog(self)
        dialog.setWindowTitle("批量收藏")
        dialog.setFixedSize(250, 120)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['bg_secondary']};
            }}
            QLabel {{
                color: {COLORS['text_primary']};
            }}
        """)
        
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("选择操作:"))
        
        btn_layout = QHBoxLayout()
        
        add_btn = QPushButton("❤️ 添加到收藏")
        add_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
            }}
        """)
        add_btn.clicked.connect(lambda: self._apply_batch_favorite(True, selected, dialog))
        
        remove_btn = QPushButton("🤍 取消收藏")
        remove_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 8px 16px;
            }}
        """)
        remove_btn.clicked.connect(lambda: self._apply_batch_favorite(False, selected, dialog))
        
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(remove_btn)
        layout.addLayout(btn_layout)
        
        dialog.exec()
    
    def _apply_batch_favorite(self, is_favorite: bool, assets: List[dict], dialog):
        """应用批量收藏"""
        asset_ids = [a['id'] for a in assets]
        self.db.batch_update_assets(asset_ids, {'is_favorite': is_favorite})
        dialog.accept()
        # 发送操作完成信号
        self.batch_operation_completed.emit("favorite")
    
    def _on_batch_folder(self):
        """批量归类"""
        selected = self.get_selected_assets()
        if not selected:
            return
        
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QListWidget, QPushButton, QHBoxLayout, QLabel
        
        dialog = QDialog(self)
        dialog.setWindowTitle("批量归类")
        dialog.setFixedSize(300, 350)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['bg_secondary']};
            }}
            QLabel {{
                color: {COLORS['text_primary']};
            }}
            QListWidget {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
            }}
        """)
        
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("选择目标收藏夹:"))
        
        folder_list = QListWidget()
        folders = self.db.get_folders()
        for folder in folders:
            item = QListWidgetItem(f"📁 {folder['name']}")
            item.setData(Qt.UserRole, folder['id'])
            folder_list.addItem(item)
        layout.addWidget(folder_list)
        
        # 按钮
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
            }}
        """)
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 8px 16px;
            }}
        """)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        
        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)
        
        if dialog.exec() == QDialog.Accepted:
            item = folder_list.currentItem()
            if item:
                folder_id = item.data(Qt.UserRole)
                asset_ids = [a['id'] for a in selected]
                self.db.batch_add_assets_to_folder(asset_ids, folder_id)
                # 发送操作完成信号
                self.batch_operation_completed.emit("folder")
    
    def resizeEvent(self, event):
        """窗口大小改变时重新布局"""
        super().resizeEvent(event)
        if self._current_view_mode == 'grid' and self._assets:
            # 重新计算列数
            self._show_grid_view()
