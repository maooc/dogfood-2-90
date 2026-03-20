import os
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QMenu, QInputDialog, QMessageBox,
    QFileDialog, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QAction

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import ASSET_TYPE_IMAGE, ASSET_TYPE_VIDEO, ASSET_TYPE_AUDIO, ASSET_TYPE_DOCUMENT
from database.models import db, Collection


class SidebarWidget(QWidget):
    folder_selected = Signal(int)
    type_selected = Signal(str)
    collection_selected = Signal(int)
    favorites_selected = Signal()
    all_assets_selected = Signal()
    import_requested = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()
        self._load_data()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 12, 12, 8)
        
        title = QLabel("素材库")
        title.setObjectName("title")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        self.import_btn = QPushButton()
        self.import_btn.setToolTip("导入文件夹")
        self.import_btn.setText("+")
        self.import_btn.setFixedSize(28, 28)
        self.import_btn.setObjectName("iconButton")
        header_layout.addWidget(self.import_btn)
        
        layout.addWidget(header)
        
        self._add_separator(layout)
        
        quick_section = QWidget()
        quick_layout = QVBoxLayout(quick_section)
        quick_layout.setContentsMargins(8, 8, 8, 8)
        quick_layout.setSpacing(4)
        
        quick_label = QLabel("快速访问")
        quick_label.setObjectName("sectionLabel")
        quick_layout.addWidget(quick_label)
        
        self.quick_list = QListWidget()
        self.quick_list.setObjectName("quickList")
        
        all_item = QListWidgetItem("全部素材")
        all_item.setData(Qt.UserRole, "all")
        self.quick_list.addItem(all_item)
        
        favorites_item = QListWidgetItem("收藏")
        favorites_item.setData(Qt.UserRole, "favorites")
        self.quick_list.addItem(favorites_item)
        
        quick_layout.addWidget(self.quick_list)
        layout.addWidget(quick_section)
        
        self._add_separator(layout)
        
        types_section = QWidget()
        types_layout = QVBoxLayout(types_section)
        types_layout.setContentsMargins(8, 8, 8, 8)
        types_layout.setSpacing(4)
        
        types_label = QLabel("素材类型")
        types_label.setObjectName("sectionLabel")
        types_layout.addWidget(types_label)
        
        self.types_list = QListWidget()
        self.types_list.setObjectName("typesList")
        
        type_items = [
            ("图片", ASSET_TYPE_IMAGE),
            ("视频", ASSET_TYPE_VIDEO),
            ("音频", ASSET_TYPE_AUDIO),
            ("文档", ASSET_TYPE_DOCUMENT),
        ]
        
        for name, type_id in type_items:
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, type_id)
            self.types_list.addItem(item)
        
        types_layout.addWidget(self.types_list)
        layout.addWidget(types_section)
        
        self._add_separator(layout)
        
        folders_section = QWidget()
        folders_layout = QVBoxLayout(folders_section)
        folders_layout.setContentsMargins(8, 8, 8, 8)
        folders_layout.setSpacing(4)
        
        folders_header = QHBoxLayout()
        folders_label = QLabel("文件夹")
        folders_label.setObjectName("sectionLabel")
        folders_header.addWidget(folders_label)
        folders_header.addStretch()
        layout.addWidget(folders_section)
        
        self.folders_list = QListWidget()
        self.folders_list.setObjectName("foldersList")
        self.folders_list.setContextMenuPolicy(Qt.CustomContextMenu)
        folders_layout.addWidget(self.folders_list)
        
        self._add_separator(layout)
        
        collections_section = QWidget()
        collections_layout = QVBoxLayout(collections_section)
        collections_layout.setContentsMargins(8, 8, 8, 8)
        collections_layout.setSpacing(4)
        
        collections_header = QHBoxLayout()
        collections_label = QLabel("收藏集")
        collections_label.setObjectName("sectionLabel")
        collections_header.addWidget(collections_label)
        collections_header.addStretch()
        
        self.add_collection_btn = QPushButton()
        self.add_collection_btn.setToolTip("新建收藏集")
        self.add_collection_btn.setText("+")
        self.add_collection_btn.setFixedSize(20, 20)
        self.add_collection_btn.setObjectName("iconButton")
        collections_header.addWidget(self.add_collection_btn)
        
        collections_layout.addLayout(collections_header)
        
        self.collections_list = QListWidget()
        self.collections_list.setObjectName("collectionsList")
        self.collections_list.setContextMenuPolicy(Qt.CustomContextMenu)
        collections_layout.addWidget(self.collections_list)
        
        layout.addWidget(collections_section)
        layout.addStretch()
    
    def _add_separator(self, layout: QVBoxLayout):
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setObjectName("separator")
        layout.addWidget(separator)
    
    def _connect_signals(self):
        self.import_btn.clicked.connect(self._on_import_clicked)
        self.add_collection_btn.clicked.connect(self._on_add_collection)
        
        self.quick_list.currentRowChanged.connect(self._on_quick_selected)
        self.types_list.currentRowChanged.connect(self._on_type_selected)
        self.folders_list.currentRowChanged.connect(self._on_folder_selected)
        self.folders_list.customContextMenuRequested.connect(self._show_folder_context_menu)
        self.collections_list.currentRowChanged.connect(self._on_collection_selected)
        self.collections_list.customContextMenuRequested.connect(self._show_collection_context_menu)
    
    def _load_data(self):
        self._load_folders()
        self._load_collections()
        self._update_statistics()
    
    def _load_folders(self):
        self.folders_list.clear()
        folders = db.get_all_folders()
        for folder in folders:
            item = QListWidgetItem(folder.name)
            item.setData(Qt.UserRole, folder.id)
            item.setToolTip(folder.path)
            self.folders_list.addItem(item)
    
    def _load_collections(self):
        self.collections_list.clear()
        collections = db.get_all_collections()
        for collection in collections:
            item = QListWidgetItem(collection.name)
            item.setData(Qt.UserRole, collection.id)
            self.collections_list.addItem(item)
    
    def _update_statistics(self):
        stats = db.get_statistics()
        
        for i in range(self.types_list.count()):
            item = self.types_list.item(i)
            type_id = item.data(Qt.UserRole)
            count = stats['by_type'].get(type_id, 0)
            item.setText(f"{item.text().split(' (')[0]} ({count})")
    
    def _on_import_clicked(self):
        folder_path = QFileDialog.getExistingDirectory(
            self, "选择要导入的文件夹", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if folder_path:
            self.import_requested.emit(folder_path)
    
    def _on_add_collection(self):
        name, ok = QInputDialog.getText(self, "新建收藏集", "收藏集名称:")
        if ok and name:
            collection = Collection(name=name)
            db.add_collection(collection)
            self._load_collections()
    
    def _on_quick_selected(self, row: int):
        item = self.quick_list.item(row)
        if item:
            data = item.data(Qt.UserRole)
            if data == "all":
                self.all_assets_selected.emit()
            elif data == "favorites":
                self.favorites_selected.emit()
    
    def _on_type_selected(self, row: int):
        item = self.types_list.item(row)
        if item:
            type_id = item.data(Qt.UserRole)
            self.type_selected.emit(type_id)
    
    def _on_folder_selected(self, row: int):
        item = self.folders_list.item(row)
        if item:
            folder_id = item.data(Qt.UserRole)
            self.folder_selected.emit(folder_id)
    
    def _on_collection_selected(self, row: int):
        item = self.collections_list.item(row)
        if item:
            collection_id = item.data(Qt.UserRole)
            self.collection_selected.emit(collection_id)
    
    def _show_folder_context_menu(self, pos):
        item = self.folders_list.itemAt(pos)
        if not item:
            return
        
        folder_id = item.data(Qt.UserRole)
        folder = db.get_folder(folder_id)
        
        menu = QMenu(self)
        menu.setObjectName("contextMenu")
        
        open_action = QAction("在资源管理器中打开", self)
        open_action.triggered.connect(lambda: self._open_in_explorer(folder.path))
        menu.addAction(open_action)
        
        menu.addSeparator()
        
        rescan_action = QAction("重新扫描", self)
        rescan_action.triggered.connect(lambda: self._rescan_folder(folder_id))
        menu.addAction(rescan_action)
        
        menu.addSeparator()
        
        remove_action = QAction("从库中移除", self)
        remove_action.triggered.connect(lambda: self._remove_folder(folder_id))
        menu.addAction(remove_action)
        
        menu.exec_(self.folders_list.mapToGlobal(pos))
    
    def _show_collection_context_menu(self, pos):
        item = self.collections_list.itemAt(pos)
        if not item:
            return
        
        collection_id = item.data(Qt.UserRole)
        
        menu = QMenu(self)
        menu.setObjectName("contextMenu")
        
        rename_action = QAction("重命名", self)
        rename_action.triggered.connect(lambda: self._rename_collection(collection_id))
        menu.addAction(rename_action)
        
        delete_action = QAction("删除", self)
        delete_action.triggered.connect(lambda: self._delete_collection(collection_id))
        menu.addAction(delete_action)
        
        menu.exec_(self.collections_list.mapToGlobal(pos))
    
    def _open_in_explorer(self, path: str):
        import subprocess
        import platform
        
        if platform.system() == "Windows":
            subprocess.run(["explorer", path])
        elif platform.system() == "Darwin":
            subprocess.run(["open", path])
        else:
            subprocess.run(["xdg-open", path])
    
    def _rescan_folder(self, folder_id: int):
        folder = db.get_folder(folder_id)
        if folder:
            self.import_requested.emit(folder.path)
    
    def _remove_folder(self, folder_id: int):
        reply = QMessageBox.question(
            self, "确认移除",
            "确定要从素材库中移除此文件夹吗？\n文件不会被删除，只是从索引中移除。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            db.delete_folder(folder_id)
            self._load_folders()
            self.all_assets_selected.emit()
    
    def _rename_collection(self, collection_id: int):
        collection = db.get_collection(collection_id)
        if collection:
            name, ok = QInputDialog.getText(
                self, "重命名收藏集", "收藏集名称:",
                text=collection.name
            )
            if ok and name:
                collection.name = name
                db.update_collection(collection)
                self._load_collections()
    
    def _delete_collection(self, collection_id: int):
        reply = QMessageBox.question(
            self, "确认删除",
            "确定要删除此收藏集吗？\n素材文件不会被删除。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            db.delete_collection(collection_id)
            self._load_collections()
    
    def refresh(self):
        self._load_folders()
        self._load_collections()
        self._update_statistics()
    
    def clear_selection(self):
        self.quick_list.clearSelection()
        self.types_list.clearSelection()
        self.folders_list.clearSelection()
        self.collections_list.clearSelection()
