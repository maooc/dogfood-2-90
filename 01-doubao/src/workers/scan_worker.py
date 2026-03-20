import os
from PySide6.QtCore import QThread, Signal, QMutex, QMutexLocker
from typing import List, Dict, Any
from ..utils.file_utils import FileUtils
from ..database.models import Folder, Asset

class ScanWorker(QThread):
    scan_started = Signal(int)
    scan_progress = Signal(int, str)
    scan_finished = Signal(int, int)
    scan_error = Signal(str)
    asset_found = Signal(dict)
    
    def __init__(self):
        super().__init__()
        self._is_running = False
        self._is_paused = False
        self._mutex = QMutex()
        self._folders_to_scan = []
        self._scanned_count = 0
        self._new_count = 0
    
    def set_folders(self, folders: List[str]):
        self._folders_to_scan = folders
    
    def stop(self):
        with QMutexLocker(self._mutex):
            self._is_running = False
    
    def pause(self):
        with QMutexLocker(self._mutex):
            self._is_paused = True
    
    def resume(self):
        with QMutexLocker(self._mutex):
            self._is_paused = False
    
    def run(self):
        self._is_running = True
        self._scanned_count = 0
        self._new_count = 0
        
        try:
            total_files = self._count_total_files()
            self.scan_started.emit(total_files)
            
            for folder_path in self._folders_to_scan:
                if not self._is_running:
                    break
                
                self._scan_folder(folder_path)
            
            self.scan_finished.emit(self._scanned_count, self._new_count)
            
        except Exception as e:
            self.scan_error.emit(str(e))
        finally:
            self._is_running = False
    
    def _count_total_files(self) -> int:
        total = 0
        for folder_path in self._folders_to_scan:
            for root, _, files in os.walk(folder_path):
                for file in files:
                    if FileUtils.is_supported_file(file):
                        total += 1
        return total
    
    def _scan_folder(self, folder_path: str):
        folder_record = Folder.get_by_path(folder_path)
        if not folder_record:
            folder_id = Folder.create({
                'path': folder_path,
                'name': os.path.basename(folder_path),
                'is_monitored': True
            })
        else:
            folder_id = folder_record['id']
        
        for root, _, files in os.walk(folder_path):
            if not self._is_running:
                break
            
            while self._is_paused and self._is_running:
                self.msleep(100)
            
            for file in files:
                if not self._is_running:
                    break
                
                file_path = os.path.join(root, file)
                
                if not FileUtils.is_supported_file(file_path):
                    continue
                
                self._process_file(file_path, folder_id)
                self._scanned_count += 1
                self.scan_progress.emit(self._scanned_count, file_path)
    
    def _process_file(self, file_path: str, folder_id: int):
        existing_asset = Asset.get_by_path(file_path)
        if existing_asset:
            return
        
        file_info = FileUtils.get_file_info(file_path)
        
        asset_data = {
            'file_path': file_path,
            'file_name': file_info['file_name'],
            'file_size': file_info['file_size'],
            'file_type': file_info['file_type'],
            'mime_type': file_info['mime_type'],
            'width': file_info.get('width'),
            'height': file_info.get('height'),
            'folder_id': folder_id,
            'rating': 0,
            'is_favorite': 0
        }
        
        asset_id = Asset.create(asset_data)
        asset_data['id'] = asset_id
        self._new_count += 1
        self.asset_found.emit(asset_data)
