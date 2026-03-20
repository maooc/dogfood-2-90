import os
from pathlib import Path
from dataclasses import dataclass


@dataclass
class Config:
    """应用配置"""
    
    # 应用名称
    app_name: str = "Seedance"
    
    # 数据目录
    @property
    def data_dir(self) -> Path:
        """获取数据目录"""
        # 使用用户目录下的 .seedance 文件夹
        data_path = Path.home() / ".seedance"
        return data_path
    
    @property
    def db_path(self) -> Path:
        """数据库文件路径"""
        return self.data_dir / "library.db"
    
    @property
    def thumbnails_dir(self) -> Path:
        """缩略图缓存目录"""
        return self.data_dir / "thumbnails"
    
    @property
    def logs_dir(self) -> Path:
        """日志目录"""
        return self.data_dir / "logs"
    
    # 支持的文件类型
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.svg', '.ico'}
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v', '.webm', '.mpg', '.mpeg'}
    AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'}
    DOCUMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.txt', '.rtf', '.xls', '.xlsx', '.ppt', '.pptx', '.md'}
    
    @classmethod
    def get_all_extensions(cls):
        """获取所有支持的扩展名"""
        return cls.IMAGE_EXTENSIONS | cls.VIDEO_EXTENSIONS | cls.AUDIO_EXTENSIONS | cls.DOCUMENT_EXTENSIONS
    
    @classmethod
    def get_file_type(cls, ext: str) -> str:
        """根据扩展名获取文件类型"""
        ext = ext.lower()
        if ext in cls.IMAGE_EXTENSIONS:
            return "image"
        elif ext in cls.VIDEO_EXTENSIONS:
            return "video"
        elif ext in cls.AUDIO_EXTENSIONS:
            return "audio"
        elif ext in cls.DOCUMENT_EXTENSIONS:
            return "document"
        return "other"
    
    def ensure_directories(self):
        """确保必要的目录存在"""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.thumbnails_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
