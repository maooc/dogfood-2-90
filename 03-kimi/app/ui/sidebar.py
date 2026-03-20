from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTreeWidget, 
    QTreeWidgetItem, QScrollArea, QFrame, QPushButton,
    QInputDialog, QMessageBox, QMenu
)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QFont, QAction

from app.core.database import Database
from app.ui.styles import COLORS


class Sidebar(QWidget):
    """左侧导航边栏"""
    
    filter_changed = Signal(dict)
    create_folder_requested = Signal(str, int)  # name, parent_id
    delete_folder_requested = Signal(int)  # folder_id
    
    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self._current_filters = {}
        self._folder_items = {}  # folder_id -> QTreeWidgetItem
        self._directory_items = {}  # directory_path -> QTreeWidgetItem
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['bg_secondary']};
                border-right: 1px solid {COLORS['border']};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("border: none; background: transparent;")
        
        # 内容容器
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(12, 16, 12, 16)
        container_layout.setSpacing(8)
        
        # ===== 库部分 =====
        library_label = QLabel("库")
        library_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_muted']};
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                padding: 0 8px;
            }}
        """)
        container_layout.addWidget(library_label)
        
        # 库项目树
        self.library_tree = QTreeWidget()
        self.library_tree.setHeaderHidden(True)
        self.library_tree.setRootIsDecorated(False)
        self.library_tree.setIndentation(0)
        self.library_tree.setStyleSheet(self._get_tree_style())
        self.library_tree.itemClicked.connect(self._on_library_item_clicked)
        
        # 添加库项目
        library_items = [
            ("全部素材", "all", "📁", None),
            ("最近添加", "recent", "🕐", 7),
            ("最近30天", "recent_30", "📅", 30),
            ("收藏夹", "favorites", "⭐", None),
            ("未分类", "uncategorized", "📂", None),
        ]
        
        for name, key, icon, days in library_items:
            item = QTreeWidgetItem()
            item.setText(0, f"{icon}  {name}")
            item.setData(0, Qt.UserRole, {"type": "library", "key": key, "days": days})
            self.library_tree.addTopLevelItem(item)
        
        # 默认选中第一个
        self.library_tree.setCurrentItem(self.library_tree.topLevelItem(0))
        container_layout.addWidget(self.library_tree)
        
        container_layout.addSpacing(16)
        
        # ===== 目录部分 =====
        dir_header = QWidget()
        dir_header_layout = QHBoxLayout(dir_header)
        dir_header_layout.setContentsMargins(8, 0, 0, 0)
        dir_header_layout.setSpacing(0)
        
        dir_label = QLabel("导入目录")
        dir_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_muted']};
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
            }}
        """)
        dir_header_layout.addWidget(dir_label)
        dir_header_layout.addStretch()
        
        container_layout.addWidget(dir_header)
        
        # 目录树
        self.directory_tree = QTreeWidget()
        self.directory_tree.setHeaderHidden(True)
        self.directory_tree.setRootIsDecorated(False)
        self.directory_tree.setIndentation(0)
        self.directory_tree.setStyleSheet(self._get_tree_style())
        self.directory_tree.itemClicked.connect(self._on_directory_item_clicked)
        self.directory_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.directory_tree.customContextMenuRequested.connect(self._on_directory_context_menu)
        container_layout.addWidget(self.directory_tree)
        
        container_layout.addSpacing(16)
        
        # ===== 自定义文件夹部分 =====
        folder_header = QWidget()
        folder_header_layout = QHBoxLayout(folder_header)
        folder_header_layout.setContentsMargins(8, 0, 0, 0)
        folder_header_layout.setSpacing(0)
        
        folder_label = QLabel("收藏夹")
        folder_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_muted']};
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
            }}
        """)
        folder_header_layout.addWidget(folder_label)
        folder_header_layout.addStretch()
        
        # 新建文件夹按钮
        new_folder_btn = QPushButton("+")
        new_folder_btn.setFixedSize(24, 24)
        new_folder_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {COLORS['text_muted']};
                border: none;
                font-size: 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                color: {COLORS['primary']};
            }}
        """)
        new_folder_btn.clicked.connect(self._on_new_folder_clicked)
        folder_header_layout.addWidget(new_folder_btn)
        
        container_layout.addWidget(folder_header)
        
        # 文件夹树
        self.folder_tree = QTreeWidget()
        self.folder_tree.setHeaderHidden(True)
        self.folder_tree.setRootIsDecorated(True)
        self.folder_tree.setIndentation(16)
        self.folder_tree.setStyleSheet(self._get_tree_style())
        self.folder_tree.itemClicked.connect(self._on_folder_item_clicked)
        self.folder_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.folder_tree.customContextMenuRequested.connect(self._on_folder_context_menu)
        container_layout.addWidget(self.folder_tree)
        
        container_layout.addSpacing(16)
        
        # ===== 标签部分 =====
        tag_header = QWidget()
        tag_header_layout = QHBoxLayout(tag_header)
        tag_header_layout.setContentsMargins(8, 0, 0, 0)
        tag_header_layout.setSpacing(0)
        
        tag_label = QLabel("标签")
        tag_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_muted']};
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
            }}
        """)
        tag_header_layout.addWidget(tag_label)
        tag_header_layout.addStretch()
        
        container_layout.addWidget(tag_header)
        
        # 标签树
        self.tag_tree = QTreeWidget()
        self.tag_tree.setHeaderHidden(True)
        self.tag_tree.setRootIsDecorated(False)
        self.tag_tree.setIndentation(0)
        self.tag_tree.setStyleSheet(self._get_tree_style())
        self.tag_tree.itemClicked.connect(self._on_tag_item_clicked)
        container_layout.addWidget(self.tag_tree)
        
        container_layout.addSpacing(16)
        
        # ===== 统计部分 =====
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet(f"background-color: {COLORS['border']};")
        separator.setFixedHeight(1)
        container_layout.addWidget(separator)
        
        container_layout.addSpacing(16)
        
        stats_label = QLabel("统计")
        stats_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_muted']};
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
                padding: 0 8px;
            }}
        """)
        container_layout.addWidget(stats_label)
        
        # 统计信息
        self.stats_widget = QWidget()
        self.stats_widget.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['bg_tertiary']};
                border-radius: 8px;
            }}
        """)
        stats_layout = QVBoxLayout(self.stats_widget)
        stats_layout.setContentsMargins(12, 12, 12, 12)
        stats_layout.setSpacing(8)
        
        self.total_label = QLabel("总素材: 0")
        self.total_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        stats_layout.addWidget(self.total_label)
        
        self.favorites_label = QLabel("收藏: 0")
        self.favorites_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        stats_layout.addWidget(self.favorites_label)
        
        self.tags_count_label = QLabel("标签: 0")
        self.tags_count_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        stats_layout.addWidget(self.tags_count_label)
        
        container_layout.addWidget(self.stats_widget)
        
        container_layout.addStretch()
        
        scroll.setWidget(container)
        layout.addWidget(scroll)
    
    def _get_tree_style(self) -> str:
        """获取树形控件样式"""
        return f"""
            QTreeWidget {{
                background-color: transparent;
                border: none;
            }}
            QTreeWidget::item {{
                color: {COLORS['text_secondary']};
                padding: 8px 12px;
                border-radius: 6px;
                margin: 2px 0;
            }}
            QTreeWidget::item:hover {{
                background-color: {COLORS['bg_hover']};
                color: {COLORS['text_primary']};
            }}
            QTreeWidget::item:selected {{
                background-color: {COLORS['primary']};
                color: white;
            }}
            QTreeWidget::branch {{
                background-color: transparent;
            }}
        """
    
    def _on_library_item_clicked(self, item: QTreeWidgetItem):
        """库项目点击"""
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        # 清除其他选择
        self.directory_tree.clearSelection()
        self.folder_tree.clearSelection()
        self.tag_tree.clearSelection()
        
        key = data.get('key')
        
        if key == "all":
            self._current_filters = {}
        elif key == "recent":
            days = data.get('days', 7)
            self._current_filters = {'recent_days': days}
        elif key == "recent_30":
            days = data.get('days', 30)
            self._current_filters = {'recent_days': days}
        elif key == "favorites":
            self._current_filters = {'is_favorite': True}
        elif key == "uncategorized":
            self._current_filters = {'uncategorized': True}
        
        self.filter_changed.emit(self._current_filters)
    
    def _on_directory_item_clicked(self, item: QTreeWidgetItem):
        """目录项目点击"""
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        # 清除其他选择
        self.library_tree.clearSelection()
        self.folder_tree.clearSelection()
        self.tag_tree.clearSelection()
        
        directory = data.get('path')
        self._current_filters = {'directory': directory}
        self.filter_changed.emit(self._current_filters)
    
    def _on_folder_item_clicked(self, item: QTreeWidgetItem):
        """文件夹项目点击"""
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        # 清除其他选择
        self.library_tree.clearSelection()
        self.directory_tree.clearSelection()
        self.tag_tree.clearSelection()
        
        folder_id = data.get('folder_id')
        self._current_filters = {'folder_id': folder_id}
        self.filter_changed.emit(self._current_filters)
    
    def _on_tag_item_clicked(self, item: QTreeWidgetItem):
        """标签项目点击"""
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        # 清除其他选择
        self.library_tree.clearSelection()
        self.directory_tree.clearSelection()
        self.folder_tree.clearSelection()
        
        tag_id = data.get('tag_id')
        self._current_filters = {'tag_id': tag_id}
        self.filter_changed.emit(self._current_filters)
    
    def _on_new_folder_clicked(self):
        """新建文件夹"""
        name, ok = QInputDialog.getText(self, "新建收藏夹", "请输入收藏夹名称:")
        if ok and name.strip():
            self.create_folder_requested.emit(name.strip(), None)
    
    def _on_directory_context_menu(self, position):
        """目录右键菜单"""
        item = self.directory_tree.itemAt(position)
        if not item:
            return
        
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {COLORS['bg_secondary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 6px;
            }}
            QMenu::item {{
                padding: 6px 20px;
                border-radius: 4px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['primary']};
            }}
        """)
        
        refresh_action = QAction("刷新", self)
        refresh_action.triggered.connect(self.refresh_directories)
        menu.addAction(refresh_action)
        
        menu.exec(self.directory_tree.mapToGlobal(position))
    
    def _on_folder_context_menu(self, position):
        """文件夹右键菜单"""
        item = self.folder_tree.itemAt(position)
        if not item:
            return
        
        data = item.data(0, Qt.UserRole)
        if not data:
            return
        
        folder_id = data.get('folder_id')
        
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {COLORS['bg_secondary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 6px;
            }}
            QMenu::item {{
                padding: 6px 20px;
                border-radius: 4px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['primary']};
            }}
        """)
        
        new_action = QAction("新建子文件夹", self)
        new_action.triggered.connect(lambda: self._on_new_subfolder(folder_id))
        menu.addAction(new_action)
        
        menu.addSeparator()
        
        delete_action = QAction("删除", self)
        delete_action.triggered.connect(lambda: self.delete_folder_requested.emit(folder_id))
        menu.addAction(delete_action)
        
        menu.exec(self.folder_tree.mapToGlobal(position))
    
    def _on_new_subfolder(self, parent_id: int):
        """新建子文件夹"""
        name, ok = QInputDialog.getText(self, "新建子文件夹", "请输入文件夹名称:")
        if ok and name.strip():
            self.create_folder_requested.emit(name.strip(), parent_id)
    
    def update_stats(self, stats: dict):
        """更新统计信息"""
        total = stats.get('total', 0)
        favorites = stats.get('favorites', 0)
        tags = stats.get('tags', 0)
        
        self.total_label.setText(f"总素材: {total}")
        self.favorites_label.setText(f"收藏: {favorites}")
        self.tags_count_label.setText(f"标签: {tags}")
    
    def refresh_directories(self, directories: list = None):
        """刷新目录列表"""
        self.directory_tree.clear()
        self._directory_items.clear()
        
        if directories is None:
            directories = self.db.get_all_directories()
        
        for directory in directories:
            from pathlib import Path
            name = Path(directory).name or directory
            item = QTreeWidgetItem()
            item.setText(0, f"📂  {name}")
            item.setData(0, Qt.UserRole, {"type": "directory", "path": directory})
            self.directory_tree.addTopLevelItem(item)
            self._directory_items[directory] = item
    
    def refresh_folders(self, folders: list = None):
        """刷新文件夹列表"""
        self.folder_tree.clear()
        self._folder_items.clear()
        
        if folders is None:
            folders = self.db.get_folders()
        
        # 构建文件夹树
        folder_map = {f['id']: f for f in folders}
        folder_children = {}
        
        for folder in folders:
            parent_id = folder.get('parent_id')
            if parent_id not in folder_children:
                folder_children[parent_id] = []
            folder_children[parent_id].append(folder)
        
        def add_folder_items(parent_item, parent_id):
            children = folder_children.get(parent_id, [])
            for folder in sorted(children, key=lambda x: x['name']):
                item = QTreeWidgetItem(parent_item)
                count = folder.get('count', 0)
                item.setText(0, f"📁  {folder['name']} ({count})")
                item.setData(0, Qt.UserRole, {"type": "folder", "folder_id": folder['id']})
                self._folder_items[folder['id']] = item
                add_folder_items(item, folder['id'])
        
        # 添加根级文件夹
        root_folders = folder_children.get(None, [])
        for folder in sorted(root_folders, key=lambda x: x['name']):
            item = QTreeWidgetItem()
            count = folder.get('count', 0)
            item.setText(0, f"📁  {folder['name']} ({count})")
            item.setData(0, Qt.UserRole, {"type": "folder", "folder_id": folder['id']})
            self.folder_tree.addTopLevelItem(item)
            self._folder_items[folder['id']] = item
            add_folder_items(item, folder['id'])
        
        self.folder_tree.expandAll()
    
    def refresh_tags(self, tags: list = None):
        """刷新标签列表"""
        self.tag_tree.clear()
        
        if tags is None:
            tags = self.db.get_tag_stats()
        
        for tag in tags:
            item = QTreeWidgetItem()
            count = tag.get('count', 0)
            color = tag.get('color', '#6366f1')
            item.setText(0, f"🏷️  {tag['name']} ({count})")
            item.setData(0, Qt.UserRole, {"type": "tag", "tag_id": tag['id']})
            self.tag_tree.addTopLevelItem(item)
    
    def get_current_filters(self) -> dict:
        """获取当前筛选条件"""
        return self._current_filters.copy()
