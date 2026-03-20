import os
import sys
from typing import List, Optional
from queue import Queue
from threading import Lock

from PySide6.QtCore import QThread, Signal
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import THUMBNAIL_SIZE, MAX_THUMBNAIL_WORKERS
from database.models import Database, Asset, db
from utils.image_utils import generate_thumbnail, save_thumbnail, thumbnail_exists


class ThumbnailWorker(QThread):
    started_signal = Signal()
    progress = Signal(int, int, int)
    thumbnail_ready = Signal(int, str)
    finished_signal = Signal(int, int)
    error = Signal(int, str)
    
    def __init__(self, assets: List[Asset], parent=None):
        super().__init__(parent)
        self.assets = assets
        self._is_cancelled = False
    
    def run(self):
        self.started_signal.emit()
        
        total = len(self.assets)
        generated = 0
        failed = 0
        
        for i, asset in enumerate(self.assets):
            if self._is_cancelled:
                break
            
            self.progress.emit(i + 1, total, asset.id)
            
            if thumbnail_exists(asset.id):
                self.thumbnail_ready.emit(asset.id, "")
                continue
            
            try:
                thumbnail = generate_thumbnail(
                    asset.filepath,
                    asset.asset_type,
                    THUMBNAIL_SIZE
                )
                
                if thumbnail:
                    thumbnail_path = save_thumbnail(thumbnail, asset.id)
                    if thumbnail_path:
                        asset.thumbnail_path = thumbnail_path
                        asset.has_thumbnail = True
                        db.update_asset(asset)
                        self.thumbnail_ready.emit(asset.id, thumbnail_path)
                        generated += 1
                    else:
                        failed += 1
                        self.error.emit(asset.id, "Failed to save thumbnail")
                else:
                    failed += 1
                    self.error.emit(asset.id, "Could not generate thumbnail")
            except Exception as e:
                failed += 1
                self.error.emit(asset.id, str(e))
        
        self.finished_signal.emit(generated, failed)
    
    def cancel(self):
        self._is_cancelled = True


class ThumbnailQueueWorker(QThread):
    started_signal = Signal()
    progress = Signal(int)
    thumbnail_ready = Signal(int, str)
    queue_empty = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._queue = Queue()
        self._lock = Lock()
        self._is_running = False
        self._is_cancelled = False
    
    def add_asset(self, asset: Asset):
        with self._lock:
            self._queue.put(asset)
    
    def add_assets(self, assets: List[Asset]):
        with self._lock:
            for asset in assets:
                self._queue.put(asset)
    
    def run(self):
        self.started_signal.emit()
        self._is_running = True
        
        while self._is_running and not self._is_cancelled:
            try:
                asset = self._queue.get(timeout=1)
            except:
                if self._queue.empty():
                    self.queue_empty.emit()
                continue
            
            if thumbnail_exists(asset.id):
                self.thumbnail_ready.emit(asset.id, "")
                continue
            
            try:
                thumbnail = generate_thumbnail(
                    asset.filepath,
                    asset.asset_type,
                    THUMBNAIL_SIZE
                )
                
                if thumbnail:
                    thumbnail_path = save_thumbnail(thumbnail, asset.id)
                    if thumbnail_path:
                        asset.thumbnail_path = thumbnail_path
                        asset.has_thumbnail = True
                        db.update_asset(asset)
                        self.thumbnail_ready.emit(asset.id, thumbnail_path)
            except Exception:
                pass
            
            self.progress.emit(self._queue.qsize())
    
    def stop(self):
        self._is_running = False
        self._is_cancelled = True
    
    def queue_size(self) -> int:
        return self._queue.qsize()


class BatchThumbnailManager:
    def __init__(self, database: Database = None, max_workers: int = MAX_THUMBNAIL_WORKERS):
        self.db = database or db
        self.max_workers = max_workers
        self._workers: List[ThumbnailWorker] = []
    
    def generate_for_folder(self, folder_id: int, callback=None) -> ThumbnailWorker:
        assets = self.db.get_assets(folder_id=folder_id, limit=1000000)
        assets_needing_thumbnails = [a for a in assets if not a.has_thumbnail]
        
        worker = ThumbnailWorker(assets_needing_thumbnails)
        if callback:
            worker.finished_signal.connect(callback)
        self._workers.append(worker)
        worker.start()
        return worker
    
    def generate_for_assets(self, assets: List[Asset], callback=None) -> ThumbnailWorker:
        assets_needing_thumbnails = [a for a in assets if not a.has_thumbnail]
        
        worker = ThumbnailWorker(assets_needing_thumbnails)
        if callback:
            worker.finished_signal.connect(callback)
        self._workers.append(worker)
        worker.start()
        return worker
    
    def cancel_all(self):
        for worker in self._workers:
            worker.cancel()
        self._workers.clear()
