import os
from io import BytesIO
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import THUMBNAIL_DIR, THUMBNAIL_SIZE, THUMBNAIL_QUALITY


def create_image_thumbnail(
    filepath: str, 
    size: Tuple[int, int] = THUMBNAIL_SIZE,
    quality: int = THUMBNAIL_QUALITY
) -> Optional[Image.Image]:
    try:
        with Image.open(filepath) as img:
            img = img.convert('RGB')
            img.thumbnail(size, Image.Resampling.LANCZOS)
            return img
    except Exception:
        return None


def create_video_thumbnail(
    filepath: str,
    size: Tuple[int, int] = THUMBNAIL_SIZE,
    quality: int = THUMBNAIL_QUALITY
) -> Optional[Image.Image]:
    try:
        with Image.open(filepath) as img:
            try:
                img.seek(0)
            except EOFError:
                pass
            img = img.convert('RGB')
            img.thumbnail(size, Image.Resampling.LANCZOS)
            return img
    except Exception:
        return None


def create_audio_thumbnail(
    filepath: str,
    size: Tuple[int, int] = THUMBNAIL_SIZE
) -> Optional[Image.Image]:
    return None


def create_document_thumbnail(
    filepath: str,
    size: Tuple[int, int] = THUMBNAIL_SIZE
) -> Optional[Image.Image]:
    return None


def generate_thumbnail(
    filepath: str,
    asset_type: str,
    size: Tuple[int, int] = THUMBNAIL_SIZE,
    quality: int = THUMBNAIL_QUALITY
) -> Optional[Image.Image]:
    from config import ASSET_TYPE_IMAGE, ASSET_TYPE_VIDEO, ASSET_TYPE_AUDIO, ASSET_TYPE_DOCUMENT
    
    if asset_type == ASSET_TYPE_IMAGE:
        return create_image_thumbnail(filepath, size, quality)
    elif asset_type == ASSET_TYPE_VIDEO:
        return create_video_thumbnail(filepath, size, quality)
    elif asset_type == ASSET_TYPE_AUDIO:
        return create_audio_thumbnail(filepath, size)
    elif asset_type == ASSET_TYPE_DOCUMENT:
        return create_document_thumbnail(filepath, size)
    
    return None


def save_thumbnail(
    thumbnail: Image.Image,
    asset_id: int,
    thumbnail_dir: str = None
) -> Optional[str]:
    if thumbnail is None:
        return None
    
    thumbnail_dir = Path(thumbnail_dir or THUMBNAIL_DIR)
    thumbnail_dir.mkdir(parents=True, exist_ok=True)
    
    thumbnail_path = thumbnail_dir / f"{asset_id}.jpg"
    
    try:
        thumbnail.save(thumbnail_path, 'JPEG', quality=THUMBNAIL_QUALITY, optimize=True)
        return str(thumbnail_path)
    except Exception:
        return None


def get_thumbnail_path(asset_id: int, thumbnail_dir: str = None) -> str:
    thumbnail_dir = Path(thumbnail_dir or THUMBNAIL_DIR)
    return str(thumbnail_dir / f"{asset_id}.jpg")


def thumbnail_exists(asset_id: int, thumbnail_dir: str = None) -> bool:
    thumbnail_path = get_thumbnail_path(asset_id, thumbnail_dir)
    return Path(thumbnail_path).exists()


def load_thumbnail(asset_id: int, thumbnail_dir: str = None) -> Optional[Image.Image]:
    thumbnail_path = get_thumbnail_path(asset_id, thumbnail_dir)
    try:
        if Path(thumbnail_path).exists():
            return Image.open(thumbnail_path)
    except Exception:
        pass
    return None


def create_placeholder_thumbnail(
    size: Tuple[int, int] = THUMBNAIL_SIZE,
    color: Tuple[int, int, int] = (60, 60, 60)
) -> Image.Image:
    img = Image.new('RGB', size, color)
    return img
