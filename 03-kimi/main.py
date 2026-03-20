import sys
import os
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QDir
from PySide6.QtGui import QFont, QFontDatabase

from app.core.config import Config
from app.core.database import Database
from app.services.indexer import IndexerService
from app.services.thumbnail import ThumbnailService
from app.ui.main_window import MainWindow
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


def setup_application():
    """配置应用程序"""
    # 启用高DPI支持
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    
    app = QApplication(sys.argv)
    app.setApplicationName("Seedance")
    app.setApplicationDisplayName("Seedance 素材库")
    app.setOrganizationName("seedance")
    
    # 设置全局字体
    font = QFont("Inter", 10)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    app.setFont(font)
    
    # 设置样式
    app.setStyle("Fusion")
    
    return app


def main():
    try:
        # 初始化配置
        config = Config()
        config.ensure_directories()
        
        # 初始化数据库
        db = Database(config.db_path)
        db.init_tables()
        
        # 创建应用
        app = setup_application()
        
        # 初始化服务
        indexer = IndexerService(db, config)
        thumbnail_service = ThumbnailService(db, config)
        
        # 创建主窗口
        window = MainWindow(db, config, indexer, thumbnail_service)
        window.show()
        
        logger.info("应用启动成功")
        
        # 启动事件循环
        sys.exit(app.exec())
        
    except Exception as e:
        logger.error(f"应用启动失败: {e}")
        raise


if __name__ == "__main__":
    main()
