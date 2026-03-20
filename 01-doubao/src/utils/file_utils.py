import os
import mimetypes
from typing import Dict, Any, Optional
from PIL import Image
import magic

class FileUtils:
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.svg', '.heic', '.raw'}
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv', '.webm', '.m4v', '.mpeg', '.mpg'}
    AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a', '.ape', '.alac'}
    DOCUMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.rtf', 
                          '.odt', '.ods', '.odp', '.epub', '.mobi', '.csv', '.json', '.xml', '.html'}
    
    FILE_TYPES = {
        'image': IMAGE_EXTENSIONS,
        'video': VIDEO_EXTENSIONS,
        'audio': AUDIO_EXTENSIONS,
        'document': DOCUMENT_EXTENSIONS
    }
    
    @staticmethod
    def get_file_type(file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        
        for file_type, extensions in FileUtils.FILE_TYPES.items():
            if ext in extensions:
                return file_type
        
        return 'other'
    
    @staticmethod
    def get_mime_type(file_path: str) -> str:
        mime_type, _ = mimetypes.guess_type(file_path)
        if mime_type:
            return mime_type
        
        try:
            return magic.from_file(file_path, mime=True)
        except:
            return 'application/octet-stream'
    
    @staticmethod
    def get_file_info(file_path: str) -> Dict[str, Any]:
        stat = os.stat(file_path)
        file_type = FileUtils.get_file_type(file_path)
        
        info = {
            'file_path': os.path.abspath(file_path),
            'file_name': os.path.basename(file_path),
            'file_size': stat.st_size,
            'file_type': file_type,
            'mime_type': FileUtils.get_mime_type(file_path),
            'created_at': stat.st_ctime,
            'modified_at': stat.st_mtime
        }
        
        if file_type == 'image':
            try:
                with Image.open(file_path) as img:
                    info['width'], info['height'] = img.size
            except:
                info['width'], info['height'] = (None, None)
        
        return info
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
    
    @staticmethod
    def is_supported_file(file_path: str) -> bool:
        return FileUtils.get_file_type(file_path) != 'other'
    
    @staticmethod
    def get_thumbnail_dir() -> str:
        thumb_dir = os.path.join(os.path.expanduser("~"), ".asset_manager", "thumbnails")
        os.makedirs(thumb_dir, exist_ok=True)
        return thumb_dir
