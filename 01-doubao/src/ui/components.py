import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
                               QPushButton, QScrollArea, QGridLayout, QListWidget,
                               QListWidgetItem, QTreeWidget, QTreeWidgetItem,
                               QSplitter, QLineEdit, QComboBox, QProgressBar,
                               QTextEdit, QSpinBox, QCheckBox, QButtonGroup, QStyle,
                               QApplication, QMenu, QDialog, QDialogButtonBox, QMessageBox)
from PySide6.QtGui import QPixmap, QIcon, QPainter, QColor, QBrush, QFont, QAction
from PySide6.QtCore import Qt, QSize, Signal, QRect, QPropertyAnimation, QEasingCurve

from ..database.models import Asset, Tag, Folder
from ..utils.file_utils import FileUtils

class CategoryWidget(QWidget):
    category_changed = Signal(str, object)
    tags_updated = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_categories()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        title_label = QLabel("分类")
        title_label.setFont(QFont("", 14, QFont.Bold))
        layout.addWidget(title_label)
        
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setFrameShape(QFrame.NoFrame)
        self.tree.itemClicked.connect(self.on_item_clicked)
        layout.addWidget(self.tree)
    
    def load_categories(self):
        self.tree.clear()
        
        all_item = QTreeWidgetItem(self.tree, ["全部素材"])
        all_item.setData(0, Qt.UserRole, ("all", None))
        all_item.setIcon(0, QApplication.style().standardIcon(QStyle.SP_FileDialogContentsView))
        
        type_item = QTreeWidgetItem(self.tree, ["按类型"])
        type_item.setExpanded(True)
        
        type_icons = {
            'image': QStyle.SP_FileDialogNewFolder,
            'video': QStyle.SP_MediaPlay,
            'audio': QStyle.SP_MediaVolume,
            'document': QStyle.SP_FileDialogContentsView
        }
        
        type_names = {
            'image': '图片',
            'video': '视频',
            'audio': '音频',
            'document': '文档'
        }
        
        for type_id, name in type_names.items():
            item = QTreeWidgetItem(type_item, [name])
            item.setData(0, Qt.UserRole, ("type", type_id))
            item.setIcon(0, QApplication.style().standardIcon(type_icons[type_id]))
        
        favorite_item = QTreeWidgetItem(self.tree, ["收藏夹"])
        favorite_item.setData(0, Qt.UserRole, ("favorite", None))
        favorite_item.setIcon(0, QApplication.style().standardIcon(QStyle.SP_DialogYesButton))
        
        folders_item = QTreeWidgetItem(self.tree, ["文件夹"])
        folders_item.setExpanded(True)
        
        folders = Folder.get_all()
        for folder in folders:
            item = QTreeWidgetItem(folders_item, [folder['name']])
            item.setData(0, Qt.UserRole, ("folder", folder['id']))
            item.setIcon(0, QApplication.style().standardIcon(QStyle.SP_DirIcon))
        
        tags_item = QTreeWidgetItem(self.tree, ["标签"])
        tags_item.setExpanded(True)
        tags_item.setData(0, Qt.UserRole, ("tags_root", None))
        
        tags = Tag.get_all()
        for tag in tags:
            item = QTreeWidgetItem(tags_item, [tag['name']])
            item.setData(0, Qt.UserRole, ("tag", tag['id']))
            item.setForeground(0, QColor(tag['color']))
    
    def on_item_clicked(self, item, column):
        data = item.data(0, Qt.UserRole)
        if data:
            category_type, category_id = data
            if category_type != "tags_root":
                self.category_changed.emit(category_type, category_id)
    
    def contextMenuEvent(self, event):
        item = self.tree.itemAt(event.pos())
        if item:
            data = item.data(0, Qt.UserRole)
            if data:
                category_type, category_id = data
                if category_type == "tags_root":
                    menu = QMenu(self)
                    add_action = QAction("新建标签", self)
                    add_action.triggered.connect(self.create_new_tag)
                    menu.addAction(add_action)
                    menu.exec_(event.globalPos())
                elif category_type == "tag":
                    menu = QMenu(self)
                    delete_action = QAction("删除标签", self)
                    delete_action.triggered.connect(lambda: self.delete_tag(category_id))
                    menu.addAction(delete_action)
                    menu.exec_(event.globalPos())
    
    def create_new_tag(self):
        dialog = NewTagDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            name, color = dialog.get_result()
            if name:
                existing = Tag.get_by_name(name)
                if not existing:
                    Tag.create({'name': name, 'color': color})
                    self.load_categories()
                    self.tags_updated.emit()
    
    def delete_tag(self, tag_id):
        reply = QMessageBox.question(self, "确认", "确定要删除这个标签吗？",
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            Tag.delete({'id': tag_id})
            self.load_categories()
            self.tags_updated.emit()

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
        
        self.type_icon_label = QLabel(self.thumbnail_label)
        self.type_icon_label.setFixedSize(24, 24)
        self.type_icon_label.move(8, 8)
        self.type_icon_label.hide()
        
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

class AssetDetailWidget(QWidget):
    rating_changed = Signal(int, int)
    favorite_changed = Signal(int, bool)
    tags_updated = Signal()
    description_updated = Signal(int, str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_asset = None
        self.selected_assets = []
        self.is_batch_mode = False
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        self.preview_label = QLabel()
        self.preview_label.setFixedHeight(200)
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("""
            QLabel {
                background-color: #323238;
                border-radius: 8px;
            }
        """)
        layout.addWidget(self.preview_label)
        
        self.name_label = QLabel()
        self.name_label.setFont(QFont("", 14, QFont.Bold))
        self.name_label.setWordWrap(True)
        layout.addWidget(self.name_label)
        
        info_frame = QFrame()
        info_frame.setStyleSheet("""
            QFrame {
                background-color: #292930;
                border-radius: 8px;
            }
        """)
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(12, 12, 12, 12)
        info_layout.setSpacing(8)
        
        self.type_label = QLabel()
        self.size_label = QLabel()
        self.path_label = QLabel()
        self.path_label.setWordWrap(True)
        
        info_layout.addWidget(self.type_label)
        info_layout.addWidget(self.size_label)
        info_layout.addWidget(self.path_label)
        
        layout.addWidget(info_frame)
        
        rating_layout = QHBoxLayout()
        rating_layout.addWidget(QLabel("评分:"))
        
        self.rating_buttons = []
        rating_group = QButtonGroup(self)
        for i in range(5):
            btn = QPushButton("☆")
            btn.setFixedSize(28, 28)
            btn.setCheckable(True)
            btn.setStyleSheet("""
                QPushButton {
                    border: none;
                    font-size: 18px;
                    color: #888;
                    background: transparent;
                }
                QPushButton:checked, QPushButton:hover {
                    color: #fbbf24;
                }
            """)
            rating_group.addButton(btn, i + 1)
            self.rating_buttons.append(btn)
            rating_layout.addWidget(btn)
        
        rating_group.buttonClicked.connect(self.on_rating_changed)
        layout.addLayout(rating_layout)
        
        self.favorite_btn = QPushButton("☆ 收藏")
        self.favorite_btn.setCheckable(True)
        self.favorite_btn.clicked.connect(self.on_favorite_toggled)
        layout.addWidget(self.favorite_btn)
        
        tags_layout = QVBoxLayout()
        tags_layout.addWidget(QLabel("标签:"))
        
        self.tags_container = QWidget()
        self.tags_layout = QHBoxLayout(self.tags_container)
        self.tags_layout.setContentsMargins(0, 0, 0, 0)
        self.tags_layout.setSpacing(4)
        
        self.add_tag_btn = QPushButton("+")
        self.add_tag_btn.setFixedSize(24, 24)
        self.add_tag_btn.clicked.connect(self.show_add_tag_menu)
        self.add_tag_btn.setStyleSheet("""
            QPushButton {
                border: 1px dashed #666;
                border-radius: 4px;
                background: transparent;
                color: #888;
                font-size: 14px;
            }
            QPushButton:hover {
                border-color: #6366f1;
                color: #6366f1;
            }
        """)
        self.tags_layout.addWidget(self.add_tag_btn)
        self.tags_layout.addStretch()
        
        tags_layout.addWidget(self.tags_container)
        layout.addLayout(tags_layout)
        
        desc_layout = QVBoxLayout()
        desc_layout.addWidget(QLabel("描述:"))
        
        self.desc_edit = QTextEdit()
        self.desc_edit.setFixedHeight(100)
        self.desc_edit.textChanged.connect(self.on_description_changed)
        desc_layout.addWidget(self.desc_edit)
        
        layout.addLayout(desc_layout)
        
        layout.addStretch()
        
        self.open_btn = QPushButton("打开文件")
        self.open_btn.clicked.connect(self.open_file)
        layout.addWidget(self.open_btn)
        
        self.reveal_btn = QPushButton("在资源管理器中显示")
        self.reveal_btn.clicked.connect(self.reveal_in_explorer)
        layout.addWidget(self.reveal_btn)
        
        self.clear()
    
    def clear(self):
        self.preview_label.setText("选择一个素材查看详情")
        self.name_label.setText("")
        self.type_label.setText("")
        self.size_label.setText("")
        self.path_label.setText("")
        self.favorite_btn.setChecked(False)
        self.favorite_btn.setText("☆ 收藏")
        
        for btn in self.rating_buttons:
            btn.setChecked(False)
        
        for i in reversed(range(self.tags_layout.count())):
            item = self.tags_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        
        self.desc_edit.clear()
        self.current_asset = None
    
    def set_asset(self, asset_data):
        self.current_asset = asset_data
        self.is_batch_mode = False
        self.selected_assets = [asset_data]
        
        thumb_path = asset_data.get('thumbnail_path')
        if thumb_path and os.path.exists(thumb_path):
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    300, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.preview_label.setPixmap(scaled_pixmap)
            else:
                self.preview_label.setText("预览不可用")
        else:
            self.preview_label.setText("暂无预览")
        
        self.name_label.setText(asset_data['file_name'])
        
        type_names = {
            'image': '图片',
            'video': '视频',
            'audio': '音频',
            'document': '文档'
        }
        self.type_label.setText(f"类型: {type_names.get(asset_data['file_type'], '未知')}")
        self.size_label.setText(f"大小: {FileUtils.format_file_size(asset_data['file_size'])}")
        self.path_label.setText(f"路径: {asset_data['file_path']}")
        
        rating = asset_data.get('rating', 0)
        for i, btn in enumerate(self.rating_buttons):
            btn.setChecked(i < rating)
        
        is_favorite = asset_data.get('is_favorite', False)
        self.favorite_btn.setChecked(is_favorite)
        self.favorite_btn.setText("★ 已收藏" if is_favorite else "☆ 收藏")
        
        self._update_tags_display(asset_data['id'])
        
        self.desc_edit.blockSignals(True)
        self.desc_edit.setPlainText(asset_data.get('description', ''))
        self.desc_edit.blockSignals(False)
        
        self.open_btn.show()
        self.reveal_btn.show()
    
    def show_batch_view(self, assets):
        self.selected_assets = assets
        self.is_batch_mode = True
        self.current_asset = None
        
        self.preview_label.setText(f"已选择 {len(assets)} 个素材")
        self.name_label.setText("批量操作模式")
        self.type_label.setText("")
        self.size_label.setText("")
        self.path_label.setText("")
        
        for btn in self.rating_buttons:
            btn.setChecked(False)
        
        self.favorite_btn.setChecked(False)
        self.favorite_btn.setText("☆ 收藏")
        
        self._clear_tags()
        
        self.desc_edit.clear()
        
        self.open_btn.hide()
        self.reveal_btn.hide()
    
    def _clear_tags(self):
        for i in reversed(range(self.tags_layout.count() - 2)):
            item = self.tags_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
    
    def _update_tags_display(self, asset_id):
        self._clear_tags()
        tags = Asset.get_tags(asset_id)
        for tag in tags:
            tag_widget = TagLabelWidget(tag, asset_id, self)
            tag_widget.tag_removed.connect(self._on_tag_removed)
            self.tags_layout.insertWidget(self.tags_layout.count() - 2, tag_widget)
    
    def _on_tag_removed(self, asset_id, tag_id):
        Asset.remove_tag(asset_id, tag_id)
        if not self.is_batch_mode:
            self._update_tags_display(asset_id)
        self.tags_updated.emit()
    
    def on_rating_changed(self, btn):
        if self.is_batch_mode:
            rating = self.rating_buttons.index(btn) + 1
            for asset in self.selected_assets:
                Asset.update({'rating': rating}, {'id': asset['id']})
            QMessageBox.information(self, "完成", f"已为 {len(self.selected_assets)} 个素材设置评分")
        elif self.current_asset:
            rating = self.rating_buttons.index(btn) + 1
            Asset.update({'rating': rating}, {'id': self.current_asset['id']})
            self.rating_changed.emit(self.current_asset['id'], rating)
    
    def on_favorite_toggled(self, checked):
        if self.is_batch_mode:
            for asset in self.selected_assets:
                Asset.update({'is_favorite': 1 if checked else 0}, {'id': asset['id']})
            if checked:
                QMessageBox.information(self, "完成", f"已添加 {len(self.selected_assets)} 个素材到收藏")
            else:
                QMessageBox.information(self, "完成", f"已取消 {len(self.selected_assets)} 个素材的收藏")
        elif self.current_asset:
            Asset.update({'is_favorite': 1 if checked else 0}, {'id': self.current_asset['id']})
            self.favorite_btn.setText("★ 已收藏" if checked else "☆ 收藏")
            self.favorite_changed.emit(self.current_asset['id'], checked)
    
    def show_add_tag_menu(self):
        if not self.current_asset and not self.is_batch_mode:
            return
        
        menu = QMenu(self)
        tags = Tag.get_all()
        
        if tags:
            current_tags = []
            if self.current_asset:
                current_tags = [t['id'] for t in Asset.get_tags(self.current_asset['id'])]
            
            for tag in tags:
                action = QAction(tag['name'], self)
                action.setData(tag)
                if tag['id'] in current_tags:
                    action.setIcon(QApplication.style().standardIcon(QStyle.SP_DialogYesButton))
                action.triggered.connect(lambda checked, t=tag: self.add_tag_to_asset(t))
                menu.addAction(action)
        else:
            menu.addAction("暂无标签，请在左侧分类中创建")
        
        menu.exec_(self.add_tag_btn.mapToGlobal(self.add_tag_btn.rect().bottomLeft()))
    
    def add_tag_to_asset(self, tag):
        if self.is_batch_mode:
            for asset in self.selected_assets:
                Asset.add_tag(asset['id'], tag['id'])
            QMessageBox.information(self, "完成", f"已为 {len(self.selected_assets)} 个素材添加标签: {tag['name']}")
        elif self.current_asset:
            Asset.add_tag(self.current_asset['id'], tag['id'])
            self._update_tags_display(self.current_asset['id'])
        self.tags_updated.emit()
    
    def on_description_changed(self):
        if self.current_asset:
            description = self.desc_edit.toPlainText()
            Asset.update({'description': description}, {'id': self.current_asset['id']})
            self.description_updated.emit(self.current_asset['id'], description)
    
    def open_file(self):
        if self.current_asset:
            os.startfile(self.current_asset['file_path'])
    
    def reveal_in_explorer(self):
        if self.current_asset:
            import subprocess
            subprocess.run(['explorer', '/select,', self.current_asset['file_path']])


class TagLabelWidget(QWidget):
    tag_removed = Signal(int, int)
    
    def __init__(self, tag, asset_id, parent=None):
        super().__init__(parent)
        self.tag = tag
        self.asset_id = asset_id
        self.setup_ui()
    
    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        
        label = QLabel(self.tag['name'])
        label.setStyleSheet(f"""
            QLabel {{
                background-color: {self.tag['color']}40;
                color: {self.tag['color']};
                padding: 2px 6px;
                border-top-left-radius: 4px;
                border-bottom-left-radius: 4px;
                font-size: 12px;
            }}
        """)
        layout.addWidget(label)
        
        close_btn = QPushButton("×")
        close_btn.setFixedSize(18, 18)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.tag['color']}40;
                color: {self.tag['color']};
                border: none;
                border-top-right-radius: 4px;
                border-bottom-right-radius: 4px;
                font-size: 12px;
                padding: 0;
                margin: 0;
            }}
            QPushButton:hover {{
                background-color: {self.tag['color']}60;
            }}
        """)
        close_btn.clicked.connect(self.remove_tag)
        layout.addWidget(close_btn)
    
    def remove_tag(self):
        self.tag_removed.emit(self.asset_id, self.tag['id'])


class NewTagDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.tag_name = ""
        self.tag_color = "#6366f1"
        self.setup_ui()
    
    def setup_ui(self):
        self.setWindowTitle("新建标签")
        self.setFixedSize(300, 150)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        form_layout = QVBoxLayout()
        
        name_label = QLabel("标签名称:")
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("输入标签名称")
        form_layout.addWidget(name_label)
        form_layout.addWidget(self.name_input)
        
        color_label = QLabel("标签颜色:")
        self.color_combo = QComboBox()
        colors = [
            ("#6366f1", "靛蓝"),
            ("#ec4899", "粉红"),
            ("#f43f5e", "玫瑰"),
            ("#f97316", "橙色"),
            ("#eab308", "黄色"),
            ("#22c55e", "绿色"),
            ("#06b6d4", "青色"),
            ("#8b5cf6", "紫色"),
            ("#ef4444", "红色"),
        ]
        for color, name in colors:
            self.color_combo.addItem(name, color)
            self.color_combo.setItemData(self.color_combo.count() - 1, QColor(color), Qt.DecorationRole)
        form_layout.addWidget(color_label)
        form_layout.addWidget(self.color_combo)
        
        layout.addLayout(form_layout)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def get_result(self):
        return (self.name_input.text().strip(), self.color_combo.currentData())
