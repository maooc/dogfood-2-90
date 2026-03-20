import os
import hashlib
from PIL import Image
from typing import Optional
from .file_utils import FileUtils

class ThumbnailGenerator:
    DEFAULT_SIZE = (256, 256)
    LARGE_SIZE = (512, 512)
    
    @staticmethod
    def generate_thumbnail(file_path: str, size: tuple = None, force: bool = False) -> Optional[str]:
        size = size or ThumbnailGenerator.DEFAULT_SIZE
        file_type = FileUtils.get_file_type(file_path)
        
        if file_type not in ['image', 'video']:
            return None
        
        thumb_path = ThumbnailGenerator.get_thumbnail_path(file_path, size)
        
        if os.path.exists(thumb_path) and not force:
            return thumb_path
        
        try:
            if file_type == 'image':
                return ThumbnailGenerator._generate_image_thumbnail(file_path, thumb_path, size)
            elif file_type == 'video':
                return ThumbnailGenerator._generate_video_thumbnail(file_path, thumb_path, size)
        except Exception as e:
            print(f"Error generating thumbnail for {file_path}: {e}")
            return None
    
    @staticmethod
    def _generate_image_thumbnail(file_path: str, thumb_path: str, size: tuple) -> str:
        with Image.open(file_path) as img:
            img.thumbnail(size, Image.Resampling.LANCZOS)
            
            if img.mode in ('RGBA', 'P'):
                background = Image.new('RGB', img.size, (30, 30, 36))
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            
            img.save(thumb_path, 'JPEG', quality=85, optimize=True)
        
        return thumb_path
    
    @staticmethod
    def _generate_video_thumbnail(file_path: str, thumb_path: str, size: tuple) -> Optional[str]:
        try:
            import cv2
            cap = cv2.VideoCapture(file_path)
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(total_frames // 10, 100))
            
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb)
                img.thumbnail(size, Image.Resampling.LANCZOS)
                img.save(thumb_path, 'JPEG', quality=85, optimize=True)
                return thumb_path
        except ImportError:
            pass
        except Exception as e:
            print(f"Video thumbnail error: {e}")
        
        return None
    
    @staticmethod
    def get_thumbnail_path(file_path: str, size: tuple = None) -> str:
        size = size or ThumbnailGenerator.DEFAULT_SIZE
        size_str = f"{size[0]}x{size[1]}"
        
        file_hash = hashlib.md5(file_path.encode('utf-8')).hexdigest()
        thumb_dir = FileUtils.get_thumbnail_dir()
        size_dir = os.path.join(thumb_dir, size_str)
        os.makedirs(size_dir, exist_ok=True)
        
        return os.path.join(size_dir, f"{file_hash}.jpg")
    
    @staticmethod
    def get_default_thumbnail(file_type: str) -> str:
        pass
