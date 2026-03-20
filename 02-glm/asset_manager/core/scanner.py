import os
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Callable, Dict, Set
from dataclasses import dataclass

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import SCAN_BATCH_SIZE
from database.models import Database, Folder, Asset, db
from utils.file_utils import (
    get_file_info, get_file_hash, is_supported_file,
    get_image_dimensions, get_video_metadata, get_audio_metadata
)


@dataclass
class ScanResult:
    total_files: int = 0
    new_files: int = 0
    updated_files: int = 0
    removed_files: int = 0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class FileScanner:
    def __init__(self, database: Database = None):
        self.db = database or db
        self._stop_flag = False
    
    def stop(self):
        self._stop_flag = True
    
    def scan_directory(
        self,
        directory: str,
        recursive: bool = True,
        progress_callback: Callable[[int, int], None] = None,
        file_callback: Callable[[str], None] = None
    ) -> ScanResult:
        self._stop_flag = False
        result = ScanResult()
        
        directory = str(Path(directory).absolute())
        if not Path(directory).exists():
            result.errors.append(f"Directory does not exist: {directory}")
            return result
        
        folder = self.db.get_folder_by_path(directory)
        if not folder:
            folder = Folder(path=directory)
            folder.id = self.db.add_folder(folder)
        
        all_files = self._collect_files(directory, recursive)
        result.total_files = len(all_files)
        
        existing_paths = self._get_existing_paths(folder.id)
        scanned_paths: Set[str] = set()
        
        for i, filepath in enumerate(all_files):
            if self._stop_flag:
                break
            
            if file_callback:
                file_callback(filepath)
            
            if progress_callback:
                progress_callback(i + 1, result.total_files)
            
            try:
                asset = self._process_file(filepath, folder.id)
                if asset:
                    if filepath not in existing_paths:
                        result.new_files += 1
                    else:
                        result.updated_files += 1
                    scanned_paths.add(filepath)
            except Exception as e:
                result.errors.append(f"Error processing {filepath}: {str(e)}")
        
        removed_paths = existing_paths - scanned_paths
        for filepath in removed_paths:
            try:
                asset = self.db.get_asset_by_path(filepath)
                if asset:
                    self.db.delete_asset(asset.id, soft_delete=True)
                    result.removed_files += 1
            except Exception as e:
                result.errors.append(f"Error removing {filepath}: {str(e)}")
        
        folder.last_scanned = datetime.now().isoformat()
        folder.file_count = result.total_files
        self.db.update_folder(folder)
        
        return result
    
    def _collect_files(self, directory: str, recursive: bool) -> List[str]:
        files = []
        directory = Path(directory)
        
        if recursive:
            for root, _, filenames in os.walk(directory):
                for filename in filenames:
                    filepath = str(Path(root) / filename)
                    if is_supported_file(filepath):
                        files.append(filepath)
        else:
            for item in directory.iterdir():
                if item.is_file() and is_supported_file(str(item)):
                    files.append(str(item))
        
        return files
    
    def _get_existing_paths(self, folder_id: int) -> Set[str]:
        assets = self.db.get_assets(folder_id=folder_id, limit=1000000)
        return {asset.filepath for asset in assets}
    
    def _process_file(self, filepath: str, folder_id: int) -> Optional[Asset]:
        file_info = get_file_info(filepath)
        if not file_info:
            return None
        
        existing = self.db.get_asset_by_path(filepath)
        
        asset = Asset(
            folder_id=folder_id,
            filename=file_info.filename,
            filepath=file_info.path,
            file_size=file_info.file_size,
            asset_type=file_info.asset_type,
            mime_type=file_info.mime_type,
            extension=file_info.extension,
            created_at=file_info.created_time.isoformat(),
            modified_at=file_info.modified_time.isoformat()
        )
        
        self._enrich_metadata(asset, file_info)
        
        if existing:
            asset.id = existing.id
            asset.rating = existing.rating
            asset.is_favorite = existing.is_favorite
            asset.tags = existing.tags
            asset.thumbnail_path = existing.thumbnail_path
            asset.has_thumbnail = existing.has_thumbnail
            self.db.update_asset(asset)
        else:
            asset.id = self.db.add_asset(asset)
        
        return asset
    
    def _enrich_metadata(self, asset: Asset, file_info):
        from config import ASSET_TYPE_IMAGE, ASSET_TYPE_VIDEO, ASSET_TYPE_AUDIO
        
        if asset.asset_type == ASSET_TYPE_IMAGE:
            width, height = get_image_dimensions(asset.filepath)
            asset.width = width
            asset.height = height
        elif asset.asset_type == ASSET_TYPE_VIDEO:
            metadata = get_video_metadata(asset.filepath)
            asset.width = metadata.get('width')
            asset.height = metadata.get('height')
            asset.duration = metadata.get('duration')
        elif asset.asset_type == ASSET_TYPE_AUDIO:
            metadata = get_audio_metadata(asset.filepath)
            asset.duration = metadata.get('duration')
    
    def quick_scan(
        self,
        directory: str,
        progress_callback: Callable[[int, int], None] = None
    ) -> List[str]:
        self._stop_flag = False
        new_files = []
        
        directory = str(Path(directory).absolute())
        folder = self.db.get_folder_by_path(directory)
        
        if not folder:
            return []
        
        existing_paths = self._get_existing_paths(folder.id)
        all_files = self._collect_files(directory, recursive=True)
        
        for i, filepath in enumerate(all_files):
            if self._stop_flag:
                break
            
            if progress_callback:
                progress_callback(i + 1, len(all_files))
            
            if filepath not in existing_paths:
                new_files.append(filepath)
        
        return new_files
    
    def remove_missing_files(self, folder_id: int) -> int:
        assets = self.db.get_assets(folder_id=folder_id, limit=1000000)
        removed_count = 0
        
        for asset in assets:
            if not Path(asset.filepath).exists():
                self.db.delete_asset(asset.id, soft_delete=True)
                removed_count += 1
        
        return removed_count
