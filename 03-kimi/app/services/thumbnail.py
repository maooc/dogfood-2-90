import os
import hashlib
from pathlib import Path
from typing import Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue
import threading

from PySide6.QtCore import QObject, Signal, QThread, Qt
from PySide6.QtGui import QImage, QPixmap
from PIL import Image, ImageOps

from app.core.database import Database
from app.core.config import Config
from app.utils.file_utils import get_file_hash
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

# 缩略图尺寸
THUMBNAIL_SIZE = (256, 256)
THUMBNAIL_QUALITY = 85


class ThumbnailWorker(QThread):
    """后台缩略图生成线程"""
    
    progress = Signal(int, int)      # 当前进度, 总数
    thumbnail_ready = Signal(int, str)  # asset_id, thumbnail_path
    completed = Signal(int)          # 完成数量
    error = Signal(str)              # 错误信息
    
    def __init__(self, db: Database, config: Config, max_workers: int = 2):
        super().__init__()
        self.db = db
        self.config = config
        self.max_workers = max_workers
        self._is_running = True
        self._queue = Queue()
        self._total = 0
        self._processed = 0
    
    def add_task(self, asset: dict):
        """添加生成任务"""
        self._queue.put(asset)
        self._total += 1
    
    def run(self):
        """执行缩略图生成"""
        try:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = []
                
                while self._is_running or not self._queue.empty():
                    try:
                        asset = self._queue.get(timeout=0.5)
                        future = executor.submit(self._generate_thumbnail, asset)
                        futures.append(future)
                    except:
                        continue
                
                # 等待所有任务完成
                for future in as_completed(futures):
                    if not self._is_running:
                        break
                    try:
                        result = future.result()
                        if result:
                            self._processed += 1
                            self.thumbnail_ready.emit(result['id'], result['path'])
                            
                            if self._processed % 5 == 0:
                                self.progress.emit(self._processed, self._total)
                    except Exception as e:
                        logger.warning(f"缩略图生成失败: {e}")
            
            self.completed.emit(self._processed)
            
        except Exception as e:
            logger.error(f"缩略图服务错误: {e}")
            self.error.emit(str(e))
    
    def stop(self):
        """停止生成"""
        self._is_running = False
        self.wait(2000)
    
    def _generate_thumbnail(self, asset: dict) -> Optional[dict]:
        """生成单个缩略图"""
        try:
            file_path = Path(asset['path'])
            file_type = asset.get('file_type', 'other')
            
            # 生成缩略图文件名
            file_hash = get_file_hash(file_path)
            thumb_filename = f"{file_hash}.jpg"
            thumb_path = self.config.thumbnails_dir / thumb_filename
            
            # 如果已存在，直接返回
            if thumb_path.exists():
                return {'id': asset['id'], 'path': str(thumb_path)}
            
            # 根据文件类型生成缩略图
            if file_type == 'image':
                success = self._generate_image_thumbnail(file_path, thumb_path)
            elif file_type == 'video':
                success = self._generate_video_thumbnail(file_path, thumb_path)
            else:
                # 其他类型使用默认图标
                success = self._generate_default_thumbnail(file_type, thumb_path)
            
            if success:
                # 更新数据库
                self.db.update_asset(asset['id'], {'thumbnail_path': str(thumb_path)})
                return {'id': asset['id'], 'path': str(thumb_path)}
            
        except Exception as e:
            logger.warning(f"生成缩略图失败 {asset.get('path')}: {e}")
        
        return None
    
    def _generate_image_thumbnail(self, file_path: Path, output_path: Path) -> bool:
        """生成图片缩略图"""
        try:
            with Image.open(file_path) as img:
                # 处理透明度
                if img.mode in ('RGBA', 'LA', 'P'):
                    img = ImageOps.expand(img, border=0, fill='white')
                    img = img.convert('RGB')
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # 生成缩略图
                img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
                
                # 创建白色背景
                background = Image.new('RGB', THUMBNAIL_SIZE, (255, 255, 255))
                
                # 居中放置
                x = (THUMBNAIL_SIZE[0] - img.width) // 2
                y = (THUMBNAIL_SIZE[1] - img.height) // 2
                background.paste(img, (x, y))
                
                # 保存
                background.save(output_path, 'JPEG', quality=THUMBNAIL_QUALITY)
                return True
                
        except Exception as e:
            logger.warning(f"图片缩略图失败 {file_path}: {e}")
        
        return False
    
    def _generate_video_thumbnail(self, file_path: Path, output_path: Path) -> bool:
        """生成视频缩略图（使用 ffmpeg）"""
        try:
            import subprocess
            
            # 使用 ffmpeg 提取第一帧
            cmd = [
                'ffmpeg',
                '-i', str(file_path),
                '-ss', '00:00:01',
                '-vframes', '1',
                '-vf', f'scale={THUMBNAIL_SIZE[0]}:{THUMBNAIL_SIZE[1]}:force_original_aspect_ratio=decrease,pad={THUMBNAIL_SIZE[0]}:{THUMBNAIL_SIZE[1]}:(ow-iw)/2:(oh-ih)/2:ffffff',
                '-y',
                str(output_path)
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=30
            )
            
            if result.returncode == 0 and output_path.exists():
                return True
                
        except FileNotFoundError:
            logger.warning("ffmpeg 未安装，无法生成视频缩略图")
        except Exception as e:
            logger.warning(f"视频缩略图失败 {file_path}: {e}")
        
        # 使用默认视频图标
        return self._generate_default_thumbnail('video', output_path)
    
    def _generate_default_thumbnail(self, file_type: str, output_path: Path) -> bool:
        """生成默认类型图标"""
        try:
            # 创建简单的彩色背景图标
            colors = {
                'image': (99, 102, 241),    # 靛蓝色
                'video': (239, 68, 68),     # 红色
                'audio': (16, 185, 129),    # 绿色
                'document': (245, 158, 11), # 橙色
                'other': (107, 114, 128)    # 灰色
            }
            
            color = colors.get(file_type, colors['other'])
            
            # 创建图标
            img = Image.new('RGB', THUMBNAIL_SIZE, color)
            
            # 添加文字
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(img)
            
            # 尝试使用系统字体
            try:
                font = ImageFont.truetype("arial.ttf", 48)
            except:
                font = ImageFont.load_default()
            
            # 绘制文件类型首字母
            text = file_type[0].upper() if file_type else "?"
            
            # 获取文字尺寸
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (THUMBNAIL_SIZE[0] - text_width) // 2
            y = (THUMBNAIL_SIZE[1] - text_height) // 2
            
            draw.text((x, y), text, fill=(255, 255, 255), font=font)
            
            img.save(output_path, 'JPEG', quality=THUMBNAIL_QUALITY)
            return True
            
        except Exception as e:
            logger.warning(f"默认缩略图失败: {e}")
        
        return False


class ThumbnailService(QObject):
    """缩略图服务"""
    
    generation_started = Signal()
    generation_progress = Signal(int, int)
    generation_completed = Signal(int)
    thumbnail_ready = Signal(int, str)  # asset_id, thumbnail_path
    
    def __init__(self, db: Database, config: Config):
        super().__init__()
        self.db = db
        self.config = config
        self._worker: Optional[ThumbnailWorker] = None
        self._is_running = False
    
    def start_generation(self, assets: list):
        """开始生成缩略图"""
        if self._is_running:
            logger.warning("缩略图生成已在进行中")
            return
        
        if not assets:
            return
        
        self._is_running = True
        self.generation_started.emit()
        
        self._worker = ThumbnailWorker(self.db, self.config)
        self._worker.progress.connect(self.generation_progress)
        self._worker.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._worker.completed.connect(self._on_completed)
        
        # 添加任务
        for asset in assets:
            if not asset.get('thumbnail_path'):
                self._worker.add_task(asset)
        
        self._worker.start()
        logger.info(f"开始生成 {len(assets)} 个缩略图")
    
    def stop_generation(self):
        """停止生成"""
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._is_running = False
    
    def _on_thumbnail_ready(self, asset_id: int, path: str):
        """缩略图生成完成回调"""
        self.thumbnail_ready.emit(asset_id, path)
    
    def _on_completed(self, count: int):
        """生成完成回调"""
        self._is_running = False
        self.generation_completed.emit(count)
        logger.info(f"缩略图生成完成，共 {count} 个")
    
    def get_thumbnail_pixmap(self, asset: dict, size: Tuple[int, int] = (128, 128)) -> Optional[QPixmap]:
        """获取缩略图 QPixmap"""
        thumb_path = asset.get('thumbnail_path')
        
        if thumb_path and Path(thumb_path).exists():
            try:
                pixmap = QPixmap(thumb_path)
                if not pixmap.isNull():
                    return pixmap.scaled(
                        size[0], size[1],
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
            except Exception as e:
                logger.warning(f"加载缩略图失败: {e}")
        
        # 返回默认图标
        return self._get_default_pixmap(asset.get('file_type', 'other'), size)
    
    def _get_default_pixmap(self, file_type: str, size: Tuple[int, int]) -> QPixmap:
        """获取默认图标"""
        from PySide6.QtGui import QColor
        
        colors = {
            'image': QColor(99, 102, 241),
            'video': QColor(239, 68, 68),
            'audio': QColor(16, 185, 129),
            'document': QColor(245, 158, 11),
            'other': QColor(107, 114, 128)
        }
        
        color = colors.get(file_type, colors['other'])
        
        # 创建纯色图标
        image = QImage(size[0], size[1], QImage.Format_RGB32)
        image.fill(color)
        
        return QPixmap.fromImage(image)
    
    @property
    def is_running(self) -> bool:
        return self._is_running
