import os
import sys
import platform
import subprocess
from typing import List, Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QStatusBar, QMessageBox, QApplication, QClipboard
)
from PySide6.QtCore import Qt, QTimer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import APP_NAME, APP_VERSION
from database.models import db, Asset
from ui.styles import get_stylesheet
from ui.sidebar import SidebarWidget
from ui.toolbar import ToolbarWidget
from ui.asset_view import AssetViewWidget
from ui.detail_panel import DetailPanel
from ui.dialogs import ImportDialog, ProgressDialog, BatchOrganizeDialog, AssetContextMenu
from workers.scan_worker import ScanWorker
from workers.thumbnail_worker import ThumbnailWorker, ThumbnailQueueWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setMinimumSize(1200, 800)
        
        self._scan_worker: Optional[ScanWorker] = None
        self._thumbnail_worker: Optional[ThumbnailWorker] = None
        self._thumbnail_queue_worker: Optional[ThumbnailQueueWorker] = None
        self._progress_dialog: Optional[ProgressDialog] = None
        self._generate_thumbnails_after_scan: bool = False
        self._pending_thumbnail_folder_id: Optional[int] = None
        
        self._current_filter = {
            'folder_id': None,
            'asset_type': None,
            'favorites_only': False,
            'min_rating': 0,
            'search_query': '',
            'tags': []
        }
        self._current_sort = {
            'field': 'indexed_at',
            'descending': True
        }
        self._current_page = 0
        self._page_size = 500
        
        self._setup_ui()
        self._connect_signals()
        self._apply_stylesheet()
        
        self._load_initial_assets()
    
    def _setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self._toolbar = ToolbarWidget()
        main_layout.addWidget(self._toolbar)
        
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)
        
        self._sidebar = SidebarWidget()
        self._sidebar.setMinimumWidth(200)
        self._sidebar.setMaximumWidth(280)
        splitter.addWidget(self._sidebar)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        self._asset_view = AssetViewWidget()
        content_layout.addWidget(self._asset_view)
        
        splitter.addWidget(content_widget)
        
        self._detail_panel = DetailPanel()
        splitter.addWidget(self._detail_panel)
        
        splitter.setSizes([220, 700, 280])
        
        main_layout.addWidget(splitter, 1)
        
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._update_status()
    
    def _connect_signals(self):
        self._sidebar.import_requested.connect(self._on_import_requested)
        self._sidebar.folder_selected.connect(self._on_folder_selected)
        self._sidebar.type_selected.connect(self._on_type_selected)
        self._sidebar.favorites_selected.connect(self._on_favorites_selected)
        self._sidebar.all_assets_selected.connect(self._on_all_assets_selected)
        self._sidebar.collection_selected.connect(self._on_collection_selected)
        
        self._toolbar.search_changed.connect(self._on_search_changed)
        self._toolbar.sort_changed.connect(self._on_sort_changed)
        self._toolbar.view_changed.connect(self._on_view_changed)
        self._toolbar.rating_filter_changed.connect(self._on_rating_filter_changed)
        
        self._asset_view.asset_selected.connect(self._on_asset_selected)
        self._asset_view.asset_double_clicked.connect(self._on_asset_double_clicked)
        self._asset_view.selection_changed.connect(self._on_selection_changed)
        self._asset_view.favorite_toggled.connect(self._on_favorite_toggled)
        self._asset_view.context_menu_requested.connect(self._show_context_menu)
        self._asset_view.thumbnail_requested.connect(self._on_thumbnail_requested)
        
        self._detail_panel.rating_changed.connect(self._on_detail_rating_changed)
        self._detail_panel.favorite_toggled.connect(self._on_favorite_toggled)
        self._detail_panel.tag_added.connect(self._on_tag_changed)
        self._detail_panel.tag_removed.connect(self._on_tag_changed)
        self._detail_panel.open_external.connect(self._open_file_external)
    
    def _apply_stylesheet(self):
        self.setStyleSheet(get_stylesheet('dark'))
    
    def _load_initial_assets(self):
        self._refresh_assets()
    
    def _refresh_assets(self):
        assets = db.get_assets(
            folder_id=self._current_filter['folder_id'],
            asset_type=self._current_filter['asset_type'],
            favorites_only=self._current_filter['favorites_only'],
            min_rating=self._current_filter['min_rating'],
            search_query=self._current_filter['search_query'],
            tags=self._current_filter['tags'],
            offset=self._current_page * self._page_size,
            limit=self._page_size,
            order_by=self._current_sort['field'],
            order_desc=self._current_sort['descending']
        )
        
        total_count = db.get_asset_count(
            folder_id=self._current_filter['folder_id'],
            asset_type=self._current_filter['asset_type'],
            favorites_only=self._current_filter['favorites_only'],
            min_rating=self._current_filter['min_rating'],
            search_query=self._current_filter['search_query'],
            tags=self._current_filter['tags']
        )
        
        self._asset_view.set_assets(assets)
        self._toolbar.set_asset_count(len(assets), total_count)
        self._update_status()
    
    def _update_status(self):
        stats = db.get_statistics()
        self._status_bar.showMessage(
            f"素材库: {stats['total_assets']} 个文件 | "
            f"收藏: {stats['favorites']} | "
            f"总大小: {self._format_size(stats['total_size'])}"
        )
    
    def _format_size(self, size: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} PB"
    
    def _on_import_requested(self, folder_path: str):
        dialog = ImportDialog(folder_path, self)
        dialog.import_started.connect(self._start_import)
        dialog.exec()
    
    def _start_import(self, folder_path: str, generate_thumbnails: bool):
        self._generate_thumbnails_after_scan = generate_thumbnails
        self._start_scan(folder_path)
    
    def _start_scan(self, folder_path: str):
        self._progress_dialog = ProgressDialog("扫描文件夹", self)
        self._progress_dialog.show()
        
        self._scan_worker = ScanWorker(folder_path)
        self._scan_worker.started_signal.connect(self._on_scan_started)
        self._scan_worker.progress.connect(self._on_scan_progress)
        self._scan_worker.finished_signal.connect(self._on_scan_finished)
        self._scan_worker.error.connect(self._on_scan_error)
        self._scan_worker.start()
    
    def _on_scan_started(self):
        if self._progress_dialog:
            self._progress_dialog.set_status("正在扫描文件夹...")
    
    def _on_scan_progress(self, current: int, total: int, filepath: str):
        if self._progress_dialog:
            self._progress_dialog.set_progress(current, total)
            if filepath:
                self._progress_dialog.set_detail(f"处理: {os.path.basename(filepath)}")
    
    def _on_scan_finished(self, result):
        if self._progress_dialog:
            self._progress_dialog.close()
            self._progress_dialog = None
        
        self._sidebar.refresh()
        self._refresh_assets()
        
        if self._generate_thumbnails_after_scan and result.new_files > 0:
            reply = QMessageBox.question(
                self, "扫描完成",
                f"扫描完成！\n"
                f"发现 {result.total_files} 个文件\n"
                f"新增 {result.new_files} 个\n"
                f"更新 {result.updated_files} 个\n"
                f"移除 {result.removed_files} 个\n\n"
                f"是否为新文件生成缩略图？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self._start_thumbnail_generation()
        else:
            QMessageBox.information(
                self, "扫描完成",
                f"扫描完成！\n"
                f"发现 {result.total_files} 个文件\n"
                f"新增 {result.new_files} 个\n"
                f"更新 {result.updated_files} 个\n"
                f"移除 {result.removed_files} 个"
            )
    
    def _start_thumbnail_generation(self):
        assets = db.get_assets(limit=1000000)
        assets_needing_thumbnails = [a for a in assets if not a.has_thumbnail]
        
        if not assets_needing_thumbnails:
            self._status_bar.showMessage("所有素材已有缩略图", 3000)
            return
        
        if self._thumbnail_queue_worker is None or not self._thumbnail_queue_worker.isRunning():
            self._thumbnail_queue_worker = ThumbnailQueueWorker()
            self._thumbnail_queue_worker.thumbnail_ready.connect(self._on_thumbnail_ready)
            self._thumbnail_queue_worker.progress.connect(self._on_thumbnail_progress)
            self._thumbnail_queue_worker.queue_empty.connect(self._on_thumbnail_queue_empty)
            self._thumbnail_queue_worker.start()
        
        self._thumbnail_queue_worker.add_assets(assets_needing_thumbnails)
        self._status_bar.showMessage(f"正在后台生成缩略图，队列: {len(assets_needing_thumbnails)} 个文件")
    
    def _on_thumbnail_ready(self, asset_id: int, thumbnail_path: str):
        asset = db.get_asset(asset_id)
        if asset:
            self._asset_view.update_asset(asset)
            if self._thumbnail_queue_worker:
                queue_size = self._thumbnail_queue_worker.queue_size()
                self._status_bar.showMessage(f"缩略图生成中，剩余: {queue_size} 个文件")
    
    def _on_thumbnail_progress(self, queue_size: int):
        if queue_size > 0:
            self._status_bar.showMessage(f"缩略图生成中，剩余: {queue_size} 个文件")
    
    def _on_thumbnail_queue_empty(self):
        self._status_bar.showMessage("缩略图生成完成", 3000)
    
    def _on_thumbnail_requested(self, asset_id: int):
        if self._thumbnail_queue_worker is None or not self._thumbnail_queue_worker.isRunning():
            self._thumbnail_queue_worker = ThumbnailQueueWorker()
            self._thumbnail_queue_worker.thumbnail_ready.connect(self._on_thumbnail_ready)
            self._thumbnail_queue_worker.progress.connect(self._on_thumbnail_progress)
            self._thumbnail_queue_worker.queue_empty.connect(self._on_thumbnail_queue_empty)
            self._thumbnail_queue_worker.start()
        
        asset = db.get_asset(asset_id)
        if asset and not asset.has_thumbnail:
            self._thumbnail_queue_worker.add_asset(asset)
    
    def _on_scan_error(self, error: str):
        if self._progress_dialog:
            self._progress_dialog.close()
            self._progress_dialog = None
        
        QMessageBox.warning(self, "扫描错误", f"扫描过程中发生错误:\n{error}")
    
    def _on_folder_selected(self, folder_id: int):
        self._current_filter['folder_id'] = folder_id
        self._current_filter['asset_type'] = None
        self._current_filter['favorites_only'] = False
        self._refresh_assets()
    
    def _on_type_selected(self, asset_type: str):
        self._current_filter['asset_type'] = asset_type
        self._current_filter['folder_id'] = None
        self._current_filter['favorites_only'] = False
        self._refresh_assets()
    
    def _on_favorites_selected(self):
        self._current_filter['favorites_only'] = True
        self._current_filter['folder_id'] = None
        self._current_filter['asset_type'] = None
        self._refresh_assets()
    
    def _on_all_assets_selected(self):
        self._current_filter = {
            'folder_id': None,
            'asset_type': None,
            'favorites_only': False,
            'min_rating': 0,
            'search_query': '',
            'tags': []
        }
        self._refresh_assets()
    
    def _on_collection_selected(self, collection_id: int):
        assets = db.get_collection_assets(collection_id)
        self._asset_view.set_assets(assets)
        self._toolbar.set_asset_count(len(assets))
    
    def _on_search_changed(self, query: str):
        self._current_filter['search_query'] = query
        self._refresh_assets()
    
    def _on_sort_changed(self, field: str, descending: bool):
        self._current_sort['field'] = field
        self._current_sort['descending'] = descending
        self._refresh_assets()
    
    def _on_view_changed(self, view_type: str):
        self._asset_view.set_view(view_type)
    
    def _on_rating_filter_changed(self, min_rating: int):
        self._current_filter['min_rating'] = min_rating
        self._refresh_assets()
    
    def _on_asset_selected(self, asset: Asset):
        self._detail_panel.set_asset(asset)
    
    def _on_asset_double_clicked(self, asset: Asset):
        self._open_file_external(asset.filepath)
    
    def _on_selection_changed(self, asset_ids: List[int]):
        if len(asset_ids) == 1:
            asset = db.get_asset(asset_ids[0])
            self._detail_panel.set_asset(asset)
        elif len(asset_ids) == 0:
            self._detail_panel.clear()
    
    def _on_favorite_toggled(self, asset_id: int, is_favorite: bool):
        db.set_asset_favorite(asset_id, is_favorite)
        asset = db.get_asset(asset_id)
        if asset:
            self._asset_view.update_asset(asset)
            self._detail_panel.update_asset(asset)
        self._update_status()
    
    def _on_detail_rating_changed(self, asset_id: int, rating: int):
        asset = db.get_asset(asset_id)
        if asset:
            self._asset_view.update_asset(asset)
    
    def _on_tag_changed(self, asset_id: int, tag_name: str):
        asset = db.get_asset(asset_id)
        if asset:
            self._asset_view.update_asset(asset)
    
    def _show_context_menu(self, asset_ids: List[int], pos):
        if not asset_ids:
            return
        
        first_asset = db.get_asset(asset_ids[0])
        if not first_asset:
            return
        
        menu = AssetContextMenu(first_asset.is_favorite, self)
        
        menu.open_triggered.connect(lambda: self._open_file_external(first_asset.filepath))
        menu.open_folder_triggered.connect(lambda: self._show_in_explorer(first_asset.filepath))
        menu.copy_path_triggered.connect(lambda: self._copy_path(first_asset.filepath))
        menu.favorite_triggered.connect(lambda f: self._batch_set_favorite(asset_ids, f))
        menu.rate_triggered.connect(lambda r: self._batch_set_rating(asset_ids, r))
        menu.add_to_collection_triggered.connect(lambda: self._show_batch_organize(asset_ids))
        menu.delete_triggered.connect(lambda: self._delete_assets(asset_ids))
        
        menu.exec_(pos)
    
    def _open_file_external(self, filepath: str):
        if platform.system() == "Windows":
            os.startfile(filepath)
        elif platform.system() == "Darwin":
            subprocess.run(["open", filepath])
        else:
            subprocess.run(["xdg-open", filepath])
    
    def _show_in_explorer(self, filepath: str):
        if platform.system() == "Windows":
            subprocess.run(["explorer", "/select,", filepath])
        elif platform.system() == "Darwin":
            subprocess.run(["open", "-R", filepath])
        else:
            subprocess.run(["xdg-open", os.path.dirname(filepath)])
    
    def _copy_path(self, filepath: str):
        clipboard = QApplication.clipboard()
        clipboard.setText(filepath)
        self._status_bar.showMessage("路径已复制到剪贴板", 3000)
    
    def _batch_set_favorite(self, asset_ids: List[int], is_favorite: bool):
        for asset_id in asset_ids:
            db.set_asset_favorite(asset_id, is_favorite)
        self._refresh_assets()
        self._update_status()
    
    def _batch_set_rating(self, asset_ids: List[int], rating: int):
        for asset_id in asset_ids:
            db.set_asset_rating(asset_id, rating)
        self._refresh_assets()
    
    def _show_batch_organize(self, asset_ids: List[int]):
        dialog = BatchOrganizeDialog(asset_ids, self)
        if dialog.exec() == QDialog.Accepted:
            self._refresh_assets()
            self._sidebar.refresh()
    
    def _delete_assets(self, asset_ids: List[int]):
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要从素材库中移除选中的 {len(asset_ids)} 个素材吗？\n"
            "文件不会被删除，只是从索引中移除。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for asset_id in asset_ids:
                db.delete_asset(asset_id, soft_delete=True)
            
            self._refresh_assets()
            self._detail_panel.clear()
            self._update_status()
    
    def closeEvent(self, event):
        if self._scan_worker and self._scan_worker.isRunning():
            self._scan_worker.cancel()
            self._scan_worker.wait()
        
        if self._thumbnail_worker and self._thumbnail_worker.isRunning():
            self._thumbnail_worker.cancel()
            self._thumbnail_worker.wait()
        
        if self._thumbnail_queue_worker and self._thumbnail_queue_worker.isRunning():
            self._thumbnail_queue_worker.stop()
            self._thumbnail_queue_worker.wait()
        
        event.accept()
