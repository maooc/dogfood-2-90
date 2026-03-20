from PySide6.QtCore import QThread, Signal, QMutex, QMutexLocker, QWaitCondition
from typing import List, Dict, Any
from ..utils.thumbnail_generator import ThumbnailGenerator
from ..database.models import Asset

class ThumbnailWorker(QThread):
    thumbnail_started = Signal(int)
    thumbnail_progress = Signal(int, str)
    thumbnail_finished = Signal(int)
    thumbnail_error = Signal(str)
    thumbnail_ready = Signal(int, str)
    
    def __init__(self):
        super().__init__()
        self._is_running = False
        self._is_paused = False
        self._mutex = QMutex()
        self._wait_condition = QWaitCondition()
        self._task_queue = []
        self._processed_count = 0
    
    def add_task(self, asset_id: int, file_path: str):
        with QMutexLocker(self._mutex):
            self._task_queue.append((asset_id, file_path))
            self._wait_condition.wakeOne()
    
    def add_tasks(self, tasks: List[tuple]):
        with QMutexLocker(self._mutex):
            self._task_queue.extend(tasks)
            self._wait_condition.wakeOne()
    
    def stop(self):
        with QMutexLocker(self._mutex):
            self._is_running = False
            self._task_queue.clear()
            self._wait_condition.wakeAll()
    
    def pause(self):
        with QMutexLocker(self._mutex):
            self._is_paused = True
    
    def resume(self):
        with QMutexLocker(self._mutex):
            self._is_paused = False
            self._wait_condition.wakeOne()
    
    def clear_queue(self):
        with QMutexLocker(self._mutex):
            self._task_queue.clear()
    
    def run(self):
        self._is_running = True
        self._processed_count = 0
        
        while self._is_running:
            with QMutexLocker(self._mutex):
                while (not self._task_queue or self._is_paused) and self._is_running:
                    self._wait_condition.wait(self._mutex)
                
                if not self._is_running or not self._task_queue:
                    break
                
                asset_id, file_path = self._task_queue.pop(0)
            
            try:
                thumb_path = ThumbnailGenerator.generate_thumbnail(file_path)
                
                if thumb_path:
                    Asset.update(
                        {'thumbnail_path': thumb_path},
                        {'id': asset_id}
                    )
                    self.thumbnail_ready.emit(asset_id, thumb_path)
                
                self._processed_count += 1
                self.thumbnail_progress.emit(self._processed_count, file_path)
                
            except Exception as e:
                self.thumbnail_error.emit(f"Error processing {file_path}: {str(e)}")
            
            self.msleep(10)
        
        self.thumbnail_finished.emit(self._processed_count)
