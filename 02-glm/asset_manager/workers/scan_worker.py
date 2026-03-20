import os
import sys
from typing import Optional

from PySide6.QtCore import QThread, Signal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.scanner import FileScanner, ScanResult
from database.models import db


class ScanWorker(QThread):
    started_signal = Signal()
    progress = Signal(int, int, str)
    file_processed = Signal(str)
    finished_signal = Signal(object)
    error = Signal(str)
    
    def __init__(self, directory: str, recursive: bool = True, parent=None):
        super().__init__(parent)
        self.directory = directory
        self.recursive = recursive
        self.scanner = FileScanner(db)
        self._is_cancelled = False
    
    def run(self):
        self.started_signal.emit()
        
        try:
            result = self.scanner.scan_directory(
                self.directory,
                recursive=self.recursive,
                progress_callback=self._on_progress,
                file_callback=self._on_file
            )
            
            if not self._is_cancelled:
                self.finished_signal.emit(result)
        except Exception as e:
            self.error.emit(str(e))
    
    def _on_progress(self, current: int, total: int):
        if self._is_cancelled:
            self.scanner.stop()
        self.progress.emit(current, total, "")
    
    def _on_file(self, filepath: str):
        self.file_processed.emit(filepath)
    
    def cancel(self):
        self._is_cancelled = True
        self.scanner.stop()


class QuickScanWorker(QThread):
    started_signal = Signal()
    progress = Signal(int, int)
    finished_signal = Signal(list)
    error = Signal(str)
    
    def __init__(self, directory: str, parent=None):
        super().__init__(parent)
        self.directory = directory
        self.scanner = FileScanner(db)
        self._is_cancelled = False
    
    def run(self):
        self.started_signal.emit()
        
        try:
            new_files = self.scanner.quick_scan(
                self.directory,
                progress_callback=self._on_progress
            )
            
            if not self._is_cancelled:
                self.finished_signal.emit(new_files)
        except Exception as e:
            self.error.emit(str(e))
    
    def _on_progress(self, current: int, total: int):
        if self._is_cancelled:
            self.scanner.stop()
        self.progress.emit(current, total)
    
    def cancel(self):
        self._is_cancelled = True
        self.scanner.stop()
