from typing import Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QFileDialog, QMessageBox, QProgressDialog
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence

from app.core.database import Database
from app.core.config import Config
from app.services.indexer import IndexerService
from app.services.thumbnail import ThumbnailService
from app.ui.styles import get_full_stylesheet, COLORS
from app.ui.sidebar import Sidebar
from app.ui.content_view import ContentView
from app.ui.detail_panel import DetailPanel
from app.ui.toolbar import Toolbar
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self, db: Database, config: Config, 
                 indexer: IndexerService, thumbnail_service: ThumbnailService):
        super().__init__()
        self.db = db
        self.config = config
        self.indexer = indexer
        self.thumbnail_service = thumbnail_service
        
        self._setup_ui()
        self._setup_menu()
        self._connect_signals()
        self._load_initial_data()
    
    def _setup_ui(self):
        """设置UI"""
        self.setWindowTitle("Seedance 素材库")
        self.setMinimumSize(1400, 900)
        self.resize(1600, 1000)
        
        # 应用样式
        self.setStyleSheet(get_full_stylesheet())
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 工具栏
        self.toolbar = Toolbar(self)
        main_layout.addWidget(self.toolbar)
        
        # 分割器（左中右三栏）
        self.splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(self.splitter, 1)
        
        # 左侧边栏
        self.sidebar = Sidebar(self.db, self)
        self.sidebar.setMinimumWidth(200)
        self.sidebar.setMaximumWidth(300)
        self.splitter.addWidget(self.sidebar)
        
        # 中间内容区
        self.content_view = ContentView(self.db, self.thumbnail_service, self)
        self.splitter.addWidget(self.content_view)
        
        # 右侧详情面板
        self.detail_panel = DetailPanel(self.db, self)
        self.detail_panel.setMinimumWidth(280)
        self.detail_panel.setMaximumWidth(380)
        self.splitter.addWidget(self.detail_panel)
        
        # 设置分割器比例
        self.splitter.setSizes([240, 900, 320])
        self.splitter.setHandleWidth(1)
        self.splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: {COLORS['border']};
            }}
        """)
        
        # 状态栏
        self.statusBar().showMessage("就绪")
        self.statusBar().setStyleSheet(f"""
            QStatusBar {{
                background-color: {COLORS['bg_secondary']};
                color: {COLORS['text_secondary']};
                border-top: 1px solid {COLORS['border']};
            }}
        """)
    
    def _setup_menu(self):
        """设置菜单栏"""
        menubar = self.menuBar()
        menubar.setStyleSheet(f"""
            QMenuBar {{
                background-color: {COLORS['bg_secondary']};
                color: {COLORS['text_primary']};
                border-bottom: 1px solid {COLORS['border']};
                padding: 4px;
            }}
            QMenuBar::item {{
                background-color: transparent;
                padding: 4px 12px;
                border-radius: 4px;
            }}
            QMenuBar::item:selected {{
                background-color: {COLORS['bg_hover']};
            }}
            QMenu {{
                background-color: {COLORS['bg_secondary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 6px;
            }}
            QMenu::item {{
                padding: 6px 24px;
                border-radius: 4px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['primary']};
            }}
        """)
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        import_action = QAction("导入文件夹...", self)
        import_action.setShortcut(QKeySequence.Open)
        import_action.triggered.connect(self._on_import_folder)
        file_menu.addAction(import_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图")
        
        refresh_action = QAction("刷新", self)
        refresh_action.setShortcut(QKeySequence.Refresh)
        refresh_action.triggered.connect(self._on_refresh)
        view_menu.addAction(refresh_action)
        
        # 工具菜单
        tools_menu = menubar.addMenu("工具")
        
        rebuild_thumbs_action = QAction("重建缩略图", self)
        rebuild_thumbs_action.triggered.connect(self._on_rebuild_thumbnails)
        tools_menu.addAction(rebuild_thumbs_action)
    
    def _connect_signals(self):
        """连接信号"""
        # 侧边栏筛选
        self.sidebar.filter_changed.connect(self._on_filter_changed)
        self.sidebar.create_folder_requested.connect(self._on_create_folder)
        self.sidebar.delete_folder_requested.connect(self._on_delete_folder)
        
        # 工具栏操作
        self.toolbar.search_changed.connect(self._on_search)
        self.toolbar.sort_changed.connect(self._on_sort_changed)
        self.toolbar.view_mode_changed.connect(self._on_view_mode_changed)
        self.toolbar.import_clicked.connect(self._on_import_folder)
        self.toolbar.filter_changed.connect(self._on_toolbar_filter_changed)
        self.toolbar.batch_mode_toggled.connect(self._on_batch_mode_toggled)
        
        # 内容区选择
        self.content_view.asset_selected.connect(self._on_asset_selected)
        self.content_view.asset_double_clicked.connect(self._on_asset_open)
        self.content_view.selection_changed.connect(self._on_selection_changed)
        self.content_view.batch_operation_completed.connect(self._on_batch_operation_completed)
        
        # 详情面板更新
        self.detail_panel.asset_updated.connect(self._on_asset_updated)
        
        # 索引服务
        self.indexer.scan_started.connect(self._on_scan_started)
        self.indexer.scan_progress.connect(self._on_scan_progress)
        self.indexer.scan_completed.connect(self._on_scan_completed)
        self.indexer.scan_error.connect(self._on_scan_error)
        self.indexer.new_asset_found.connect(self._on_new_asset)
        
        # 缩略图服务
        self.thumbnail_service.thumbnail_ready.connect(self._on_thumbnail_ready)
    
    def _load_initial_data(self):
        """加载初始数据"""
        # 刷新侧边栏所有内容
        self._refresh_sidebar()
        
        # 加载所有素材
        self._refresh_content()
    
    def _refresh_content(self):
        """刷新内容区 - 使用高级搜索整合所有筛选条件"""
        # 获取工具栏筛选条件
        toolbar_filters = self.toolbar.get_filters()
        search_text = self.toolbar.get_search_text()
        sort_by, sort_order = self.toolbar.get_sort_settings()
        
        # 获取侧边栏筛选条件
        sidebar_filters = self.sidebar.get_current_filters()
        
        # 合并筛选条件
        filters = {}
        
        # 搜索文本
        if search_text:
            filters['query'] = search_text
        
        # 工具栏筛选
        if 'file_type' in toolbar_filters:
            filters['file_type'] = toolbar_filters['file_type']
        if 'rating' in toolbar_filters:
            filters['rating'] = toolbar_filters['rating']
        if 'rating_min' in toolbar_filters:
            filters['rating_min'] = toolbar_filters['rating_min']
        if 'date_from' in toolbar_filters:
            filters['date_from'] = toolbar_filters['date_from']
        if 'tag_id' in toolbar_filters:
            filters['tag_ids'] = [toolbar_filters['tag_id']]
        
        # 侧边栏筛选
        if 'is_favorite' in sidebar_filters:
            filters['is_favorite'] = sidebar_filters['is_favorite']
        if 'recent_days' in sidebar_filters:
            # 最近添加使用高级搜索的日期筛选
            from datetime import datetime, timedelta
            days = sidebar_filters['recent_days']
            filters['date_from'] = (datetime.now() - timedelta(days=days)).isoformat()
        if 'directory' in sidebar_filters:
            # 目录筛选 - 使用路径前缀匹配
            directory = sidebar_filters['directory']
            assets = self.db.get_assets_by_directory(directory)
            self.content_view.set_assets(assets)
            self._update_status(len(assets))
            return
        if 'folder_id' in sidebar_filters:
            filters['folder_id'] = sidebar_filters['folder_id']
        if 'tag_id' in sidebar_filters:
            if 'tag_ids' not in filters:
                filters['tag_ids'] = []
            filters['tag_ids'].append(sidebar_filters['tag_id'])
        if 'uncategorized' in sidebar_filters:
            # 未分类素材 - 没有标签的素材
            # 这里简化处理，实际应该查询没有标签关联的素材
            pass
        
        # 使用高级搜索
        assets = self.db.search_assets_advanced(
            query=filters.get('query', ''),
            file_type=filters.get('file_type'),
            tag_ids=filters.get('tag_ids'),
            rating_min=filters.get('rating_min'),
            rating_max=filters.get('rating'),  # rating 参数映射到 rating_max
            is_favorite=filters.get('is_favorite'),
            date_from=filters.get('date_from'),
            folder_id=filters.get('folder_id'),
            sort_by=sort_by,
            sort_order=sort_order,
            limit=5000
        )
        
        self.content_view.set_assets(assets)
        self._update_status(len(assets))
    
    def _update_status(self, count: int):
        """更新状态栏"""
        self.statusBar().showMessage(f"共 {count} 个素材")
    
    # ==================== 事件处理 ====================
    
    def _on_import_folder(self):
        """导入文件夹"""
        folder = QFileDialog.getExistingDirectory(
            self, "选择要导入的文件夹", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if folder:
            self.indexer.start_scan([folder])
    
    def _on_refresh(self):
        """刷新"""
        self._refresh_sidebar()
        self._refresh_content()
    
    def _on_filter_changed(self, filters: dict):
        """侧边栏筛选条件改变"""
        self._refresh_content()
    
    def _on_toolbar_filter_changed(self, filters: dict):
        """工具栏筛选条件改变"""
        self._refresh_content()
    
    def _on_search(self, text: str):
        """搜索文本改变"""
        self._refresh_content()
    
    def _on_sort_changed(self, sort_by: str, sort_order: str):
        """排序改变"""
        self._refresh_content()
    
    def _on_batch_mode_toggled(self, enabled: bool):
        """批量模式切换"""
        self.content_view.set_batch_mode(enabled)
    
    def _on_selection_changed(self, selected_assets: list):
        """选中项改变"""
        # 更新详情面板
        if selected_assets:
            self.detail_panel.set_asset(selected_assets[0])
    
    def _on_batch_operation_completed(self, operation_type: str):
        """批量操作完成"""
        # 刷新内容区
        self._refresh_content()
        
        # 根据操作类型刷新相关区域
        if operation_type == "tag":
            # 刷新标签列表
            tags = self.db.get_tag_stats()
            self.sidebar.refresh_tags(tags)
            self.toolbar.update_tag_menu(tags)
            self.statusBar().showMessage("批量标签操作完成")
        elif operation_type == "favorite":
            # 刷新统计
            stats = self.db.get_stats()
            self.sidebar.update_stats(stats)
            self.statusBar().showMessage("批量收藏操作完成")
        elif operation_type == "folder":
            # 刷新收藏夹列表
            folders = self.db.get_folder_stats()
            self.sidebar.refresh_folders(folders)
            self.statusBar().showMessage("批量归类操作完成")
        elif operation_type == "rating":
            self.statusBar().showMessage("批量评分操作完成")
    
    def _on_create_folder(self, name: str, parent_id: int):
        """创建收藏夹"""
        folder_id = self.db.add_folder(name, parent_id=parent_id)
        if folder_id:
            self._refresh_sidebar()
            self.statusBar().showMessage(f"已创建收藏夹: {name}")
    
    def _on_delete_folder(self, folder_id: int):
        """删除收藏夹"""
        # 确认删除
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除这个收藏夹吗？\n收藏夹内的素材不会被删除。",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.db.delete_folder(folder_id)
            self._refresh_sidebar()
            self._refresh_content()
            self.statusBar().showMessage("收藏夹已删除")
    
    def _refresh_sidebar(self):
        """刷新侧边栏"""
        # 刷新统计
        stats = self.db.get_stats()
        self.sidebar.update_stats(stats)
        
        # 刷新目录
        directories = self.db.get_all_directories()
        self.sidebar.refresh_directories(directories)
        
        # 刷新收藏夹
        folders = self.db.get_folder_stats()
        self.sidebar.refresh_folders(folders)
        
        # 刷新标签
        tags = self.db.get_tag_stats()
        self.sidebar.refresh_tags(tags)
        
        # 更新工具栏标签菜单
        self.toolbar.update_tag_menu(tags)
    
    def _on_view_mode_changed(self, mode: str):
        """视图模式改变"""
        self.content_view.set_view_mode(mode)
    
    def _on_asset_selected(self, asset: dict):
        """素材被选中"""
        self.detail_panel.set_asset(asset)
    
    def _on_asset_open(self, asset: dict):
        """双击打开素材"""
        import os
        import platform
        
        file_path = asset.get('path')
        if file_path and os.path.exists(file_path):
            if platform.system() == 'Windows':
                os.startfile(file_path)
            elif platform.system() == 'Darwin':
                os.system(f'open "{file_path}"')
            else:
                os.system(f'xdg-open "{file_path}"')
    
    def _on_asset_updated(self, asset_id: int, updates: dict):
        """素材信息更新"""
        self.db.update_asset(asset_id, updates)
        self._refresh_content()
    
    def _on_rebuild_thumbnails(self):
        """重建缩略图"""
        assets = self.db.search_assets(limit=10000)
        assets_without_thumbs = [a for a in assets if not a.get('thumbnail_path')]
        
        if assets_without_thumbs:
            self.thumbnail_service.start_generation(assets_without_thumbs)
            QMessageBox.information(
                self, "重建缩略图",
                f"开始为 {len(assets_without_thumbs)} 个素材生成缩略图"
            )
        else:
            QMessageBox.information(self, "重建缩略图", "所有素材都已有缩略图")
    
    # ==================== 索引服务回调 ====================
    
    def _on_scan_started(self):
        """扫描开始"""
        self.statusBar().showMessage("正在扫描文件...")
        self.toolbar.set_import_button_enabled(False)
    
    def _on_scan_progress(self, current: int, total: int):
        """扫描进度"""
        if total > 0:
            percent = int(current / total * 100)
            self.statusBar().showMessage(f"扫描中... {current}/{total} ({percent}%)")
    
    def _on_scan_completed(self, count: int):
        """扫描完成"""
        self.statusBar().showMessage(f"扫描完成，新增 {count} 个素材")
        self.toolbar.set_import_button_enabled(True)
        
        # 刷新数据
        self._refresh_sidebar()
        self._refresh_content()
        
        # 开始生成缩略图
        assets = self.db.search_assets(limit=1000)
        assets_without_thumbs = [a for a in assets if not a.get('thumbnail_path')]
        if assets_without_thumbs:
            self.thumbnail_service.start_generation(assets_without_thumbs)
    
    def _on_scan_error(self, error_msg: str):
        """扫描错误"""
        self.statusBar().showMessage(f"扫描出错: {error_msg}")
        self.toolbar.set_import_button_enabled(True)
        QMessageBox.critical(self, "扫描错误", error_msg)
    
    def _on_new_asset(self, asset: dict):
        """发现新素材"""
        # 可以在这里实时更新UI
        pass
    
    def _on_thumbnail_ready(self, asset_id: int, path: str):
        """缩略图生成完成"""
        self.content_view.update_thumbnail(asset_id, path)
    
    def closeEvent(self, event):
        """关闭事件"""
        # 停止后台服务
        self.indexer.stop_scan()
        self.thumbnail_service.stop_generation()
        event.accept()
