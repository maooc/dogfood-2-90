import os
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QSplitter, QLineEdit, QComboBox, QPushButton,
                               QProgressBar, QStatusBar, QMenu, QFileDialog,
                               QMessageBox, QDialog, QDialogButtonBox, QGridLayout,
                               QScrollArea, QFrame, QLabel, QApplication, QStackedWidget)
from PySide6.QtGui import QIcon, QAction, QFont, QKeySequence, QShortcut
from PySide6.QtCore import Qt, QSize, QSettings, QTimer, Signal

from .components import CategoryWidget, AssetDetailWidget
from .views import AssetGridView, AssetListView
from ..workers.scan_worker import ScanWorker
from ..workers.thumbnail_worker import ThumbnailWorker
from ..database.models import Asset, Folder, Tag
from ..utils.file_utils import FileUtils

class MainWindow(QMainWindow):
    batch_operation_finished = Signal()
    
    def __init__(self):
        super().__init__()
        self.current_category = ("all", None)
        self.search_keyword = ""
        self.current_view_mode = "grid"
        self.current_assets = []
        
        self.scan_worker = ScanWorker()
        self.thumbnail_worker = ThumbnailWorker()
        self.thumbnail_worker.start()
        
        self.setup_ui()
        self.setup_workers()
        self.setup_shortcuts()
        self.load_settings()
        self.load_assets()
    
    def setup_ui(self):
        self.setWindowTitle("素材库工作台")
        self.setMinimumSize(1200, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self.setup_toolbar(main_layout)
        
        main_splitter = QSplitter(Qt.Horizontal)
        
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 0, 16)
        
        self.category_widget = CategoryWidget()
        self.category_widget.category_changed.connect(self.on_category_changed)
        self.category_widget.tags_updated.connect(self.refresh_categories)
        left_layout.addWidget(self.category_widget)
        
        add_folder_btn = QPushButton("+ 添加素材文件夹")
        add_folder_btn.clicked.connect(self.add_folder)
        left_layout.addWidget(add_folder_btn)
        
        main_splitter.addWidget(left_panel)
        main_splitter.setStretchFactor(0, 1)
        
        middle_panel = QWidget()
        middle_layout = QVBoxLayout(middle_panel)
        middle_layout.setContentsMargins(16, 16, 16, 16)
        middle_layout.setSpacing(12)
        
        filter_layout = QHBoxLayout()
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["名称", "日期", "大小", "类型", "评分"])
        self.sort_combo.currentTextChanged.connect(self.on_sort_changed)
        filter_layout.addWidget(self.sort_combo)
        
        filter_layout.addStretch()
        
        self.batch_btn = QPushButton("批量操作")
        self.batch_btn.clicked.connect(self.show_batch_menu)
        filter_layout.addWidget(self.batch_btn)
        
        self.grid_view_btn = QPushButton("网格")
        self.grid_view_btn.setCheckable(True)
        self.grid_view_btn.setChecked(True)
        self.grid_view_btn.clicked.connect(lambda: self.switch_view("grid"))
        filter_layout.addWidget(self.grid_view_btn)
        
        self.list_view_btn = QPushButton("列表")
        self.list_view_btn.setCheckable(True)
        self.list_view_btn.clicked.connect(lambda: self.switch_view("list"))
        filter_layout.addWidget(self.list_view_btn)
        
        middle_layout.addLayout(filter_layout)
        
        self.view_stack = QStackedWidget()
        
        self.grid_view = AssetGridView()
        self.grid_view.asset_clicked.connect(self.on_asset_clicked)
        self.grid_view.asset_double_clicked.connect(self.on_asset_double_clicked)
        self.grid_view.selection_changed.connect(self.on_selection_changed)
        self.view_stack.addWidget(self.grid_view)
        
        self.list_view = AssetListView()
        self.list_view.asset_clicked.connect(self.on_asset_clicked)
        self.list_view.asset_double_clicked.connect(self.on_asset_double_clicked)
        self.list_view.selection_changed.connect(self.on_selection_changed)
        self.view_stack.addWidget(self.list_view)
        
        middle_layout.addWidget(self.view_stack)
        
        main_splitter.addWidget(middle_panel)
        main_splitter.setStretchFactor(1, 3)
        
        self.detail_widget = AssetDetailWidget()
        self.detail_widget.rating_changed.connect(self.on_rating_changed)
        self.detail_widget.favorite_changed.connect(self.on_favorite_changed)
        self.detail_widget.tags_updated.connect(self.refresh_assets)
        self.detail_widget.description_updated.connect(self.on_description_updated)
        main_splitter.addWidget(self.detail_widget)
        main_splitter.setStretchFactor(2, 1)
        
        main_layout.addWidget(main_splitter)
        
        self.setup_statusbar()
    
    def setup_toolbar(self, layout):
        toolbar = QWidget()
        toolbar.setFixedHeight(64)
        toolbar.setStyleSheet("background-color: #1e1e24; border-bottom: 1px solid #323238;")
        
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(20, 0, 20, 0)
        toolbar_layout.setSpacing(16)
        
        title_label = QLabel("🎨 素材库工作台")
        title_label.setFont(QFont("", 16, QFont.Bold))
        toolbar_layout.addWidget(title_label)
        
        toolbar_layout.addStretch()
        
        self.search_input = QLineEdit()
        self.search_input.setFixedWidth(300)
        self.search_input.setPlaceholderText("搜索素材...")
        self.search_input.textChanged.connect(self.on_search_changed)
        toolbar_layout.addWidget(self.search_input)
        
        self.type_filter = QComboBox()
        self.type_filter.addItems(["全部类型", "图片", "视频", "音频", "文档"])
        self.type_filter.currentTextChanged.connect(self.on_filter_changed)
        toolbar_layout.addWidget(self.type_filter)
        
        self.rating_filter = QComboBox()
        self.rating_filter.addItems(["全部评分", "3星以上", "4星以上", "5星"])
        self.rating_filter.currentTextChanged.connect(self.on_filter_changed)
        toolbar_layout.addWidget(self.rating_filter)
        
        import_btn = QPushButton("导入文件夹")
        import_btn.clicked.connect(self.add_folder)
        toolbar_layout.addWidget(import_btn)
        
        layout.addWidget(toolbar)
    
    def setup_statusbar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.status_progress = QProgressBar()
        self.status_progress.setFixedWidth(200)
        self.status_progress.hide()
        
        self.status_label = QLabel("就绪")
        self.selection_label = QLabel("")
        self.status_bar.addWidget(self.status_label)
        self.status_bar.addPermanentWidget(self.selection_label)
        self.status_bar.addPermanentWidget(self.status_progress)
    
    def setup_shortcuts(self):
        delete_shortcut = QShortcut(QKeySequence.Delete, self)
        delete_shortcut.activated.connect(self.delete_selected_assets)
        
        select_all_shortcut = QShortcut(QKeySequence.SelectAll, self)
        select_all_shortcut.activated.connect(self.select_all_assets)
    
    def setup_workers(self):
        self.scan_worker.scan_started.connect(self.on_scan_started)
        self.scan_worker.scan_progress.connect(self.on_scan_progress)
        self.scan_worker.scan_finished.connect(self.on_scan_finished)
        self.scan_worker.asset_found.connect(self.on_asset_found)
        
        self.thumbnail_worker.thumbnail_started.connect(self.on_thumbnail_started)
        self.thumbnail_worker.thumbnail_progress.connect(self.on_thumbnail_progress)
        self.thumbnail_worker.thumbnail_finished.connect(self.on_thumbnail_finished)
        self.thumbnail_worker.thumbnail_ready.connect(self.on_thumbnail_ready)
    
    def load_settings(self):
        settings = QSettings("AssetManager", "AssetManager")
        geometry = settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
    
    def closeEvent(self, event):
        settings = QSettings("AssetManager", "AssetManager")
        settings.setValue("geometry", self.saveGeometry())
        
        self.thumbnail_worker.stop()
        self.thumbnail_worker.wait(3000)
        
        super().closeEvent(event)
    
    def load_assets(self):
        for i in reversed(range(self.asset_layout.count())):
            item = self.asset_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        
        self.asset_widgets.clear()
        self.selected_assets.clear()
        
        assets = self.get_filtered_assets()
        
        for i, asset in enumerate(assets):
            widget = AssetItemWidget(asset)
            widget.clicked.connect(self.on_asset_clicked)
            widget.double_clicked.connect(self.on_asset_double_clicked)
            
            row = i // 5
            col = i % 5
            self.asset_layout.addWidget(widget, row, col)
            self.asset_widgets.append(widget)
        
        self.status_label.setText(f"共 {len(assets)} 个素材")
    
    def get_filtered_assets(self):
        category_type, category_id = self.current_category
        
        if category_type == "all":
            assets = Asset.get_all()
        elif category_type == "type":
            assets = Asset.get_by_type(category_id)
        elif category_type == "favorite":
            assets = Asset.get_favorites()
        elif category_type == "folder":
            assets = Asset.get_by_folder(category_id)
        elif category_type == "tag":
            assets = Asset.get_by_tag(category_id)
        else:
            assets = Asset.get_all()
        
        if self.search_keyword:
            asset_ids = [a['id'] for a in assets]
            assets = Asset.search(self.search_keyword)
            assets = [a for a in assets if a['id'] in asset_ids]
        
        type_filter = self.type_filter.currentText()
        if type_filter != "全部类型":
            type_map = {"图片": "image", "视频": "video", "音频": "audio", "文档": "document"}
            assets = [a for a in assets if a['file_type'] == type_map.get(type_filter, "")]
        
        rating_filter = self.rating_filter.currentText()
        if rating_filter == "3星以上":
            assets = [a for a in assets if a.get('rating', 0) >= 3]
        elif rating_filter == "4星以上":
            assets = [a for a in assets if a.get('rating', 0) >= 4]
        elif rating_filter == "5星":
            assets = [a for a in assets if a.get('rating', 0) == 5]
        
        sort_text = self.sort_combo.currentText()
        if sort_text == "名称":
            assets.sort(key=lambda x: x['file_name'])
        elif sort_text == "日期":
            assets.sort(key=lambda x: x['created_at'], reverse=True)
        elif sort_text == "大小":
            assets.sort(key=lambda x: x['file_size'], reverse=True)
        elif sort_text == "类型":
            assets.sort(key=lambda x: x['file_type'])
        elif sort_text == "评分":
            assets.sort(key=lambda x: x.get('rating', 0), reverse=True)
        
        return assets
    
    def add_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "选择素材文件夹")
        if folder_path:
            existing = Folder.get_by_path(folder_path)
            if existing:
                QMessageBox.information(self, "提示", "该文件夹已添加")
                return
            
            self.scan_worker.set_folders([folder_path])
            self.scan_worker.start()
    
    def on_scan_started(self, total):
        self.status_progress.setRange(0, total)
        self.status_progress.show()
        self.status_label.setText(f"正在扫描... 0/{total}")
    
    def on_scan_progress(self, current, file_path):
        self.status_progress.setValue(current)
        self.status_label.setText(f"正在扫描... {current}/{self.status_progress.maximum()}")
    
    def on_scan_finished(self, scanned, new_count):
        self.status_progress.hide()
        self.status_label.setText(f"扫描完成: 发现 {scanned} 个文件, 新增 {new_count} 个素材")
        
        self.category_widget.load_categories()
        self.load_assets()
        
        assets = Asset.get_all()
        tasks = [(a['id'], a['file_path']) for a in assets if not a.get('thumbnail_path')]
        if tasks:
            self.thumbnail_worker.add_tasks(tasks)
    
    def on_asset_found(self, asset_data):
        if not asset_data.get('thumbnail_path'):
            self.thumbnail_worker.add_task(asset_data['id'], asset_data['file_path'])
    
    def on_thumbnail_started(self, total):
        pass
    
    def on_thumbnail_progress(self, current, file_path):
        pass
    
    def on_thumbnail_finished(self, count):
        self.load_assets()
    
    def on_thumbnail_ready(self, asset_id, thumb_path):
        self.grid_view.update_asset_thumbnail(asset_id, thumb_path)
        self.list_view.update_asset_thumbnail(asset_id, thumb_path)
    
    def switch_view(self, view_mode):
        self.current_view_mode = view_mode
        if view_mode == "grid":
            self.grid_view_btn.setChecked(True)
            self.list_view_btn.setChecked(False)
            self.view_stack.setCurrentWidget(self.grid_view)
        else:
            self.grid_view_btn.setChecked(False)
            self.list_view_btn.setChecked(True)
            self.view_stack.setCurrentWidget(self.list_view)
        self.refresh_assets()
    
    def load_assets(self):
        assets = self.get_filtered_assets()
        self.current_assets = assets
        
        self.grid_view.clear()
        self.list_view.clear()
        
        self.grid_view.add_assets(assets)
        self.list_view.add_assets(assets)
        
        self.status_label.setText(f"共 {len(assets)} 个素材")
        self.selection_label.setText("")
    
    def refresh_assets(self):
        self.load_assets()
    
    def refresh_categories(self):
        self.category_widget.load_categories()
    
    def on_category_changed(self, category_type, category_id):
        self.current_category = (category_type, category_id)
        self.load_assets()
    
    def on_search_changed(self, text):
        self.search_keyword = text
        self.load_assets()
    
    def on_filter_changed(self):
        self.load_assets()
    
    def on_sort_changed(self):
        self.load_assets()
    
    def on_asset_clicked(self, asset_data):
        self.detail_widget.set_asset(asset_data)
    
    def on_asset_double_clicked(self, asset_data):
        os.startfile(asset_data['file_path'])
    
    def on_selection_changed(self, selected_assets):
        if len(selected_assets) > 0:
            self.selection_label.setText(f"已选择 {len(selected_assets)} 个素材")
            if len(selected_assets) == 1:
                self.detail_widget.set_asset(selected_assets[0])
            else:
                self.detail_widget.show_batch_view(selected_assets)
        else:
            self.selection_label.setText("")
            self.detail_widget.clear()
    
    def on_rating_changed(self, asset_id, rating):
        pass
    
    def on_favorite_changed(self, asset_id, is_favorite):
        pass
    
    def on_description_updated(self, asset_id, description):
        pass
    
    def select_all_assets(self):
        if self.current_view_mode == "grid":
            self.grid_view.selected_assets = self.current_assets.copy()
            for widget in self.grid_view.asset_widgets:
                widget.set_selected(True)
            self.grid_view.selection_changed.emit(self.grid_view.selected_assets)
        else:
            self.list_view.selected_assets = self.current_assets.copy()
            for widget in self.list_view.asset_widgets:
                widget.set_selected(True)
            self.list_view.selection_changed.emit(self.list_view.selected_assets)
    
    def delete_selected_assets(self):
        pass
    
    def get_selected_assets(self):
        if self.current_view_mode == "grid":
            return self.grid_view.selected_assets
        else:
            return self.list_view.selected_assets
    
    def show_batch_menu(self):
        selected_assets = self.get_selected_assets()
        if not selected_assets:
            QMessageBox.information(self, "提示", "请先选择要操作的素材")
            return
        
        menu = QMenu(self)
        
        add_tag_menu = menu.addMenu("添加标签")
        tags = Tag.get_all()
        if tags:
            for tag in tags:
                action = QAction(tag['name'], self)
                action.setData(tag)
                action.triggered.connect(lambda checked, t=tag: self.batch_add_tag(selected_assets, t))
                add_tag_menu.addAction(action)
        else:
            add_tag_menu.addAction("暂无标签")
        
        remove_tag_menu = menu.addMenu("移除标签")
        common_tags = self.get_common_tags(selected_assets)
        if common_tags:
            for tag in common_tags:
                action = QAction(tag['name'], self)
                action.setData(tag)
                action.triggered.connect(lambda checked, t=tag: self.batch_remove_tag(selected_assets, t))
                remove_tag_menu.addAction(action)
        else:
            remove_tag_menu.addAction("无共同标签")
        
        menu.addSeparator()
        
        rating_menu = menu.addMenu("设置评分")
        for i in range(6):
            if i == 0:
                text = "取消评分"
            else:
                text = f"{i} 星"
            action = QAction(text, self)
            action.triggered.connect(lambda checked, r=i: self.batch_set_rating(selected_assets, r))
            rating_menu.addAction(action)
        
        menu.addSeparator()
        
        fav_action = QAction("添加收藏", self)
        fav_action.triggered.connect(lambda: self.batch_set_favorite(selected_assets, True))
        menu.addAction(fav_action)
        
        unfav_action = QAction("取消收藏", self)
        unfav_action.triggered.connect(lambda: self.batch_set_favorite(selected_assets, False))
        menu.addAction(unfav_action)
        
        menu.exec_(self.batch_btn.mapToGlobal(self.batch_btn.rect().bottomLeft()))
    
    def get_common_tags(self, assets):
        if not assets:
            return []
        
        asset_ids = [a['id'] for a in assets]
        all_tags = []
        
        for asset_id in asset_ids:
            tags = Asset.get_tags(asset_id)
            if not all_tags:
                all_tags = tags
            else:
                tag_ids = [t['id'] for t in tags]
                all_tags = [t for t in all_tags if t['id'] in tag_ids]
        
        return all_tags
    
    def batch_add_tag(self, assets, tag):
        for asset in assets:
            Asset.add_tag(asset['id'], tag['id'])
        QMessageBox.information(self, "完成", f"已为 {len(assets)} 个素材添加标签: {tag['name']}")
        self.refresh_assets()
    
    def batch_remove_tag(self, assets, tag):
        for asset in assets:
            Asset.remove_tag(asset['id'], tag['id'])
        QMessageBox.information(self, "完成", f"已为 {len(assets)} 个素材移除标签: {tag['name']}")
        self.refresh_assets()
    
    def batch_set_rating(self, assets, rating):
        for asset in assets:
            Asset.update({'rating': rating}, {'id': asset['id']})
        if rating == 0:
            QMessageBox.information(self, "完成", f"已取消 {len(assets)} 个素材的评分")
        else:
            QMessageBox.information(self, "完成", f"已为 {len(assets)} 个素材设置评分: {rating} 星")
        self.refresh_assets()
    
    def batch_set_favorite(self, assets, is_favorite):
        for asset in assets:
            Asset.update({'is_favorite': 1 if is_favorite else 0}, {'id': asset['id']})
        if is_favorite:
            QMessageBox.information(self, "完成", f"已添加 {len(assets)} 个素材到收藏")
        else:
            QMessageBox.information(self, "完成", f"已取消 {len(assets)} 个素材的收藏")
        self.refresh_assets()
