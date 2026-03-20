import os
import sys
import shutil
from pathlib import Path
from typing import List, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QComboBox,
    QFileDialog, QMessageBox, QProgressBar, QCheckBox,
    QGroupBox, QRadioButton, QButtonGroup
)
from PySide6.QtCore import Qt, Signal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.models import db, Collection
from utils.file_utils import format_file_size, get_unique_filename


class ImportDialog(QDialog):
    import_started = Signal(str, bool)
    
    def __init__(self, folder_path: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("导入文件夹")
        self.setMinimumWidth(500)
        self._setup_ui(folder_path)
    
    def _setup_ui(self, folder_path: str):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        path_group = QGroupBox("选择文件夹")
        path_layout = QHBoxLayout(path_group)
        
        self._path_input = QLineEdit(folder_path)
        self._path_input.setReadOnly(True)
        path_layout.addWidget(self._path_input)
        
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse_folder)
        path_layout.addWidget(browse_btn)
        
        layout.addWidget(path_group)
        
        options_group = QGroupBox("导入选项")
        options_layout = QVBoxLayout(options_group)
        
        self._recursive_cb = QCheckBox("递归扫描子文件夹")
        self._recursive_cb.setChecked(True)
        options_layout.addWidget(self._recursive_cb)
        
        self._generate_thumbnails_cb = QCheckBox("自动生成缩略图")
        self._generate_thumbnails_cb.setChecked(True)
        options_layout.addWidget(self._generate_thumbnails_cb)
        
        layout.addWidget(options_group)
        
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)
        
        import_btn = QPushButton("导入")
        import_btn.setObjectName("primaryButton")
        import_btn.clicked.connect(self._on_import)
        buttons_layout.addWidget(import_btn)
        
        layout.addLayout(buttons_layout)
    
    def _browse_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "选择文件夹", self._path_input.text()
        )
        if folder:
            self._path_input.setText(folder)
    
    def _on_import(self):
        path = self._path_input.text().strip()
        if not path:
            QMessageBox.warning(self, "提示", "请选择要导入的文件夹")
            return
        
        if not Path(path).exists():
            QMessageBox.warning(self, "提示", "所选文件夹不存在")
            return
        
        existing = db.get_folder_by_path(path)
        if existing:
            reply = QMessageBox.question(
                self, "提示",
                "此文件夹已在素材库中，是否重新扫描？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
        
        self.accept()
        generate_thumbnails = self._generate_thumbnails_cb.isChecked()
        self.import_started.emit(path, generate_thumbnails)
    
    def is_recursive(self) -> bool:
        return self._recursive_cb.isChecked()
    
    def is_generate_thumbnails(self) -> bool:
        return self._generate_thumbnails_cb.isChecked()


class ProgressDialog(QDialog):
    def __init__(self, title: str = "处理中", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowCloseButtonHint)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        self._status_label = QLabel("准备中...")
        layout.addWidget(self._status_label)
        
        self._progress_bar = QProgressBar()
        self._progress_bar.setMinimum(0)
        self._progress_bar.setMaximum(100)
        self._progress_bar.setValue(0)
        layout.addWidget(self._progress_bar)
        
        self._detail_label = QLabel()
        self._detail_label.setObjectName("subtitleLabel")
        layout.addWidget(self._detail_label)
    
    def set_status(self, text: str):
        self._status_label.setText(text)
    
    def set_progress(self, current: int, total: int):
        if total > 0:
            self._progress_bar.setMaximum(total)
            self._progress_bar.setValue(current)
            percent = int(current / total * 100)
            self._detail_label.setText(f"{current} / {total} ({percent}%)")
    
    def set_detail(self, text: str):
        self._detail_label.setText(text)


class BatchOrganizeDialog(QDialog):
    def __init__(self, asset_ids: List[int], parent=None):
        super().__init__(parent)
        self._asset_ids = asset_ids
        self.setWindowTitle("批量整理")
        self.setMinimumWidth(450)
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        count_label = QLabel(f"已选择 {len(self._asset_ids)} 个素材")
        layout.addWidget(count_label)
        
        collection_group = QGroupBox("添加到收藏集")
        collection_layout = QVBoxLayout(collection_group)
        
        collection_row = QHBoxLayout()
        collection_row.addWidget(QLabel("收藏集:"))
        
        self._collection_combo = QComboBox()
        self._load_collections()
        collection_row.addWidget(self._collection_combo)
        
        new_collection_btn = QPushButton("新建")
        new_collection_btn.clicked.connect(self._new_collection)
        collection_row.addWidget(new_collection_btn)
        
        collection_layout.addLayout(collection_row)
        layout.addWidget(collection_group)
        
        tags_group = QGroupBox("标签操作")
        tags_layout = QVBoxLayout(tags_group)
        
        self._add_tags_input = QLineEdit()
        self._add_tags_input.setPlaceholderText("添加标签（用逗号分隔）")
        tags_layout.addWidget(self._add_tags_input)
        
        layout.addWidget(tags_group)
        
        rating_group = QGroupBox("设置评分")
        rating_layout = QHBoxLayout(rating_group)
        
        self._no_rating_btn = QRadioButton("不修改")
        self._no_rating_btn.setChecked(True)
        rating_layout.addWidget(self._no_rating_btn)
        
        self._rating_group = QButtonGroup(self)
        self._rating_group.addButton(self._no_rating_btn, -1)
        
        for i in range(6):
            btn = QRadioButton("★" * i + "☆" * (5 - i) if i > 0 else "清除评分")
            self._rating_group.addButton(btn, i)
            rating_layout.addWidget(btn)
        
        layout.addWidget(rating_group)
        
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_btn)
        
        apply_btn = QPushButton("应用")
        apply_btn.setObjectName("primaryButton")
        apply_btn.clicked.connect(self._apply)
        buttons_layout.addWidget(apply_btn)
        
        layout.addLayout(buttons_layout)
    
    def _load_collections(self):
        self._collection_combo.addItem("选择收藏集...", None)
        collections = db.get_all_collections()
        for collection in collections:
            self._collection_combo.addItem(collection.name, collection.id)
    
    def _new_collection(self):
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "新建收藏集", "收藏集名称:")
        if ok and name:
            collection = Collection(name=name)
            collection.id = db.add_collection(collection)
            self._collection_combo.addItem(collection.name, collection.id)
            self._collection_combo.setCurrentIndex(self._collection_combo.count() - 1)
    
    def _apply(self):
        collection_id = self._collection_combo.currentData()
        
        tags_text = self._add_tags_input.text().strip()
        tags = [t.strip() for t in tags_text.split(",") if t.strip()]
        
        rating = self._rating_group.checkedId()
        
        for asset_id in self._asset_ids:
            if collection_id:
                db.add_asset_to_collection(asset_id, collection_id)
            
            for tag in tags:
                db.add_asset_tag(asset_id, tag)
            
            if rating >= 0:
                db.set_asset_rating(asset_id, rating)
        
        self.accept()


class AssetContextMenu(QMenu):
    open_triggered = Signal()
    open_folder_triggered = Signal()
    copy_path_triggered = Signal()
    favorite_triggered = Signal(bool)
    rate_triggered = Signal(int)
    add_to_collection_triggered = Signal()
    add_tags_triggered = Signal()
    delete_triggered = Signal()
    
    def __init__(self, is_favorite: bool = False, parent=None):
        super().__init__(parent)
        self._setup_ui(is_favorite)
    
    def _setup_ui(self, is_favorite: bool):
        open_action = self.addAction("打开")
        open_action.triggered.connect(self.open_triggered.emit)
        
        open_folder_action = self.addAction("在资源管理器中显示")
        open_folder_action.triggered.connect(self.open_folder_triggered.emit)
        
        self.addSeparator()
        
        copy_path_action = self.addAction("复制路径")
        copy_path_action.triggered.connect(self.copy_path_triggered.emit)
        
        self.addSeparator()
        
        favorite_text = "取消收藏" if is_favorite else "添加到收藏"
        favorite_action = self.addAction(favorite_text)
        favorite_action.triggered.connect(lambda: self.favorite_triggered.emit(not is_favorite))
        
        rate_menu = self.addMenu("设置评分")
        for i in range(6):
            stars = "★" * i + "☆" * (5 - i) if i > 0 else "清除评分"
            action = rate_menu.addAction(stars)
            action.triggered.connect(lambda checked, r=i: self.rate_triggered.emit(r))
        
        self.addSeparator()
        
        collection_action = self.addAction("添加到收藏集...")
        collection_action.triggered.connect(self.add_to_collection_triggered.emit)
        
        tags_action = self.addAction("编辑标签...")
        tags_action.triggered.connect(self.add_tags_triggered.emit)
        
        self.addSeparator()
        
        delete_action = self.addAction("删除")
        delete_action.triggered.connect(self.delete_triggered.emit)
