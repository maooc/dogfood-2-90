import os
from pathlib import Path
from typing import List, Set, Callable, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from PySide6.QtCore import QObject, Signal, QThread

from app.core.database import Database
from app.core.config import Config
from app.utils.file_utils import get_file_info
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class IndexerWorker(QThread):
    """后台索引工作线程"""
    
    progress = Signal(int, int)  # 当前进度, 总数
    file_found = Signal(dict)    # 发现新文件
    completed = Signal(int)      # 完成，返回处理的文件数
    error = Signal(str)          # 错误信息
    
    def __init__(self, directories: List[str], db: Database, config: Config):
        super().__init__()
        self.directories = directories
        self.db = db
        self.config = config
        self._is_running = True
    
    def run(self):
        """执行扫描"""
        try:
            total_files = 0
            processed = 0
            
            # 首先统计文件总数
            for directory in self.directories:
                if not self._is_running:
                    return
                total_files += self._count_files(directory)
            
            logger.info(f"发现 {total_files} 个文件待索引")
            
            # 扫描并索引文件
            for directory in self.directories:
                if not self._is_running:
                    return
                processed += self._scan_directory(directory, total_files, processed)
            
            self.completed.emit(processed)
            
        except Exception as e:
            logger.error(f"索引错误: {e}")
            self.error.emit(str(e))
    
    def stop(self):
        """停止扫描"""
        self._is_running = False
        self.wait(1000)
    
    def _count_files(self, directory: str) -> int:
        """统计目录中的文件数量"""
        count = 0
        try:
            for root, dirs, files in os.walk(directory):
                if not self._is_running:
                    break
                for file in files:
                    ext = Path(file).suffix.lower()
                    if ext in Config.get_all_extensions():
                        count += 1
        except Exception as e:
            logger.warning(f"统计文件失败 {directory}: {e}")
        return count
    
    def _scan_directory(self, directory: str, total: int, current: int) -> int:
        """扫描单个目录"""
        processed = 0
        extensions = Config.get_all_extensions()
        
        try:
            for root, dirs, files in os.walk(directory):
                if not self._is_running:
                    break
                
                for filename in files:
                    if not self._is_running:
                        break
                    
                    file_path = Path(root) / filename
                    ext = file_path.suffix.lower()
                    
                    if ext not in extensions:
                        continue
                    
                    # 检查是否已存在
                    existing = self.db.get_asset_by_path(str(file_path))
                    if existing:
                        current += 1
                        self.progress.emit(current, total)
                        continue
                    
                    # 获取文件信息
                    try:
                        info = get_file_info(file_path)
                        asset_id = self.db.add_asset(info)
                        info['id'] = asset_id
                        
                        self.file_found.emit(info)
                        processed += 1
                        current += 1
                        
                        if current % 10 == 0:
                            self.progress.emit(current, total)
                            
                    except Exception as e:
                        logger.warning(f"处理文件失败 {file_path}: {e}")
                        current += 1
                        
        except Exception as e:
            logger.error(f"扫描目录失败 {directory}: {e}")
        
        return processed


class IndexerService(QObject):
    """索引服务"""
    
    scan_started = Signal()
    scan_progress = Signal(int, int)
    scan_completed = Signal(int)
    scan_error = Signal(str)
    new_asset_found = Signal(dict)
    
    def __init__(self, db: Database, config: Config):
        super().__init__()
        self.db = db
        self.config = config
        self._worker: Optional[IndexerWorker] = None
        self._is_scanning = False
    
    def start_scan(self, directories: List[str]):
        """开始扫描目录"""
        if self._is_scanning:
            logger.warning("扫描已在进行中")
            return
        
        self._is_scanning = True
        self.scan_started.emit()
        
        self._worker = IndexerWorker(directories, self.db, self.config)
        self._worker.progress.connect(self.scan_progress)
        self._worker.file_found.connect(self.new_asset_found)
        self._worker.completed.connect(self._on_completed)
        self._worker.error.connect(self._on_error)
        self._worker.start()
        
        logger.info(f"开始扫描目录: {directories}")
    
    def stop_scan(self):
        """停止扫描"""
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._is_scanning = False
            logger.info("扫描已停止")
    
    def _on_completed(self, count: int):
        """扫描完成回调"""
        self._is_scanning = False
        self.scan_completed.emit(count)
        logger.info(f"扫描完成，处理了 {count} 个新文件")
    
    def _on_error(self, error_msg: str):
        """扫描错误回调"""
        self._is_scanning = False
        self.scan_error.emit(error_msg)
    
    @property
    def is_scanning(self) -> bool:
        return self._is_scanning
