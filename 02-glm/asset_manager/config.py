import os
from pathlib import Path
from dataclasses import dataclass

APP_NAME = "AssetHub"
APP_VERSION = "1.0.0"
APP_AUTHOR = "AssetHub Team"

DATA_DIR = Path.home() / ".assethub"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "assets.db"
THUMBNAIL_DIR = DATA_DIR / "thumbnails"
THUMBNAIL_DIR.mkdir(parents=True, exist_ok=True)

SUPPORTED_IMAGE_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.svg'}
SUPPORTED_VIDEO_FORMATS = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v'}
SUPPORTED_AUDIO_FORMATS = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a'}
SUPPORTED_DOCUMENT_FORMATS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.md'}

ALL_SUPPORTED_FORMATS = SUPPORTED_IMAGE_FORMATS | SUPPORTED_VIDEO_FORMATS | SUPPORTED_AUDIO_FORMATS | SUPPORTED_DOCUMENT_FORMATS

ASSET_TYPE_IMAGE = 'image'
ASSET_TYPE_VIDEO = 'video'
ASSET_TYPE_AUDIO = 'audio'
ASSET_TYPE_DOCUMENT = 'document'
ASSET_TYPE_OTHER = 'other'

THUMBNAIL_SIZE = (256, 256)
THUMBNAIL_QUALITY = 85

MAX_THUMBNAIL_WORKERS = 4
SCAN_BATCH_SIZE = 100

THEME_DARK = {
    'bg_primary': '#1e1e1e',
    'bg_secondary': '#252526',
    'bg_tertiary': '#2d2d30',
    'bg_hover': '#3e3e42',
    'bg_selected': '#094771',
    'text_primary': '#cccccc',
    'text_secondary': '#858585',
    'text_highlight': '#ffffff',
    'accent': '#0078d4',
    'accent_hover': '#1c8cdb',
    'border': '#3c3c3c',
    'scrollbar': '#424242',
    'star_filled': '#f5a623',
    'star_empty': '#555555',
    'tag_bg': '#3e3e42',
    'tag_text': '#cccccc',
    'success': '#4caf50',
    'warning': '#ff9800',
    'error': '#f44336',
}

THEME_LIGHT = {
    'bg_primary': '#ffffff',
    'bg_secondary': '#f3f3f3',
    'bg_tertiary': '#e8e8e8',
    'bg_hover': '#e0e0e0',
    'bg_selected': '#cce5ff',
    'text_primary': '#333333',
    'text_secondary': '#666666',
    'text_highlight': '#000000',
    'accent': '#0078d4',
    'accent_hover': '#1c8cdb',
    'border': '#d0d0d0',
    'scrollbar': '#c0c0c0',
    'star_filled': '#f5a623',
    'star_empty': '#cccccc',
    'tag_bg': '#e0e0e0',
    'tag_text': '#333333',
    'success': '#4caf50',
    'warning': '#ff9800',
    'error': '#f44336',
}

@dataclass
class AppConfig:
    theme: str = 'dark'
    thumbnail_size: tuple = THUMBNAIL_SIZE
    show_hidden_files: bool = False
    auto_generate_thumbnails: bool = True
    max_recent_folders: int = 10
    
    @classmethod
    def load(cls):
        return cls()
    
    def save(self):
        pass

config = AppConfig.load()
