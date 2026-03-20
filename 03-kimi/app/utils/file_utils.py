import os
import hashlib
from pathlib import Path
from typing import Tuple, Optional

from PIL import Image

from app.core.config import Config


def get_file_hash(file_path: Path) -> str:
    """获取文件MD5哈希（用于缩略图命名）"""
    hash_md5 = hashlib.md5()
    hash_md5.update(str(file_path).encode('utf-8'))
    hash_md5.update(str(file_path.stat().st_mtime).encode('utf-8'))
    return hash_md5.hexdigest()


def get_file_info(file_path: Path) -> dict:
    """获取文件基本信息"""
    stat = file_path.stat()
    ext = file_path.suffix.lower()
    
    info = {
        'path': str(file_path),
        'name': file_path.name,
        'extension': ext,
        'file_type': Config.get_file_type(ext),
        'size': stat.st_size,
    }
    
    # 图片尺寸
    if info['file_type'] == 'image':
        try:
            with Image.open(file_path) as img:
                info['width'] = img.width
                info['height'] = img.height
        except Exception:
            pass
    
    return info


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def format_duration(seconds: int) -> str:
    """格式化时长"""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        return f"{seconds // 60}:{seconds % 60:02d}"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}:{minutes:02d}"
