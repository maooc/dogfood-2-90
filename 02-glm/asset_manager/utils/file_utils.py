import os
import hashlib
import mimetypes
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Tuple, Callable
from dataclasses import dataclass

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    SUPPORTED_IMAGE_FORMATS, SUPPORTED_VIDEO_FORMATS, 
    SUPPORTED_AUDIO_FORMATS, SUPPORTED_DOCUMENT_FORMATS,
    ALL_SUPPORTED_FORMATS, ASSET_TYPE_IMAGE, ASSET_TYPE_VIDEO,
    ASSET_TYPE_AUDIO, ASSET_TYPE_DOCUMENT, ASSET_TYPE_OTHER
)


@dataclass
class FileInfo:
    path: str
    filename: str
    extension: str
    file_size: int
    created_time: datetime
    modified_time: datetime
    asset_type: str
    mime_type: str
    
    def to_dict(self) -> dict:
        return {
            'path': self.path,
            'filename': self.filename,
            'extension': self.extension,
            'file_size': self.file_size,
            'created_time': self.created_time.isoformat(),
            'modified_time': self.modified_time.isoformat(),
            'asset_type': self.asset_type,
            'mime_type': self.mime_type
        }


def get_file_hash(filepath: str, chunk_size: int = 8192) -> str:
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            while chunk := f.read(chunk_size):
                hasher.update(chunk)
        return hasher.hexdigest()
    except (IOError, OSError):
        return ""


def get_asset_type(extension: str) -> str:
    ext = extension.lower()
    if ext in SUPPORTED_IMAGE_FORMATS:
        return ASSET_TYPE_IMAGE
    elif ext in SUPPORTED_VIDEO_FORMATS:
        return ASSET_TYPE_VIDEO
    elif ext in SUPPORTED_AUDIO_FORMATS:
        return ASSET_TYPE_AUDIO
    elif ext in SUPPORTED_DOCUMENT_FORMATS:
        return ASSET_TYPE_DOCUMENT
    return ASSET_TYPE_OTHER


def get_mime_type(filepath: str) -> str:
    mime_type, _ = mimetypes.guess_type(filepath)
    return mime_type or "application/octet-stream"


def is_supported_file(filepath: str) -> bool:
    ext = Path(filepath).suffix.lower()
    return ext in ALL_SUPPORTED_FORMATS


def get_file_info(filepath: str) -> Optional[FileInfo]:
    try:
        path = Path(filepath)
        if not path.exists() or not path.is_file():
            return None
        
        stat = path.stat()
        return FileInfo(
            path=str(path.absolute()),
            filename=path.name,
            extension=path.suffix.lower(),
            file_size=stat.st_size,
            created_time=datetime.fromtimestamp(stat.st_ctime),
            modified_time=datetime.fromtimestamp(stat.st_mtime),
            asset_type=get_asset_type(path.suffix),
            mime_type=get_mime_type(str(path))
        )
    except (IOError, OSError, PermissionError):
        return None


def format_file_size(size_bytes: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def format_duration(seconds: float) -> str:
    if seconds is None or seconds < 0:
        return "00:00"
    
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def get_image_dimensions(filepath: str) -> Tuple[Optional[int], Optional[int]]:
    try:
        from PIL import Image
        with Image.open(filepath) as img:
            return img.size
    except Exception:
        return None, None


def get_video_metadata(filepath: str) -> Dict:
    metadata = {'width': None, 'height': None, 'duration': None}
    try:
        from PIL import Image
        with Image.open(filepath) as img:
            if hasattr(img, 'n_frames') and img.n_frames > 1:
                metadata['duration'] = img.n_frames * 0.1
    except Exception:
        pass
    return metadata


def get_audio_metadata(filepath: str) -> Dict:
    metadata = {'duration': None}
    return metadata


def get_unique_filename(directory: str, filename: str) -> str:
    path = Path(directory) / filename
    if not path.exists():
        return filename
    
    stem = path.stem
    suffix = path.suffix
    counter = 1
    
    while path.exists():
        new_filename = f"{stem}_{counter}{suffix}"
        path = Path(directory) / new_filename
        counter += 1
    
    return new_filename


def ensure_directory(path: str) -> bool:
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception:
        return False
