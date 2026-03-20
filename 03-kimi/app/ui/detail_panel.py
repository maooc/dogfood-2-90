from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, 
    QLineEdit, QTextEdit, QHBoxLayout, QFrame,
    QScrollArea, QFileDialog, QMessageBox
)
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QPixmap, QFont

from app.core.database import Database
from app.ui.styles import COLORS
from app.utils.file_utils import format_file_size


class StarRatingWidget(QWidget):
    """星级评分控件"""
    
    rating_changed = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rating = 0
        self._hover_rating = 0
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        self._stars = []
        for i in range(5):
            star = QLabel("★")
            star.setFont(QFont("Inter", 16))
            star.setCursor(Qt.PointingHandCursor)
            star.setStyleSheet(f"color: {COLORS['text_muted']};")
            star.mouseEnterEvent = lambda e, idx=i: self._on_star_hover(idx + 1)
            star.mouseLeaveEvent = lambda e: self._on_star_leave()
            star.mousePressEvent = lambda e, idx=i: self._on_star_click(idx + 1)
            self._stars.append(star)
            layout.addWidget(star)
        
        layout.addStretch()
    
    def set_rating(self, rating: int):
        """设置评分"""
        self._rating = max(0, min(5, rating))
        self._update_stars()
    
    def _on_star_hover(self, rating: int):
        """鼠标悬停"""
        self._hover_rating = rating
        self._update_stars(True)
    
    def _on_star_leave(self):
        """鼠标离开"""
        self._hover_rating = 0
        self._update_stars()
    
    def _on_star_click(self, rating: int):
        """点击星星"""
        self._rating = rating
        self.rating_changed.emit(rating)
        self._update_stars()
    
    def _update_stars(self, is_hover: bool = False):
        """更新星星显示"""
        rating = self._hover_rating if is_hover else self._rating
        
        for i, star in enumerate(self._stars):
            if i < rating:
                star.setStyleSheet(f"color: {COLORS['warning']};")
            else:
                star.setStyleSheet(f"color: {COLORS['text_muted']};")


class DetailPanel(QWidget):
    """右侧详情面板"""
    
    asset_updated = Signal(int, dict)  # asset_id, updates
    
    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self._current_asset = None
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['bg_secondary']};
                border-left: 1px solid {COLORS['border']};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("border: none; background: transparent;")
        
        # 内容容器
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(16, 16, 16, 16)
        container_layout.setSpacing(16)
        
        # 标题
        title_label = QLabel("详情")
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_primary']};
                font-size: 16px;
                font-weight: 600;
            }}
        """)
        container_layout.addWidget(title_label)
        
        # 空状态
        self.empty_label = QLabel("选择一个素材查看详情")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet(f"color: {COLORS['text_muted']};")
        container_layout.addWidget(self.empty_label)
        
        # 详情内容（初始隐藏）
        self.detail_widget = QWidget()
        self.detail_widget.hide()
        detail_layout = QVBoxLayout(self.detail_widget)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.setSpacing(16)
        
        # 预览图
        self.preview_label = QLabel()
        self.preview_label.setFixedSize(280, 200)
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS['bg_tertiary']};
                border-radius: 8px;
            }}
        """)
        detail_layout.addWidget(self.preview_label, alignment=Qt.AlignCenter)
        
        # 文件名
        self.name_label = QLabel()
        self.name_label.setWordWrap(True)
        self.name_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_primary']};
                font-size: 14px;
                font-weight: 500;
            }}
        """)
        detail_layout.addWidget(self.name_label)
        
        # 分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet(f"background-color: {COLORS['border']};")
        separator.setFixedHeight(1)
        detail_layout.addWidget(separator)
        
        # 评分
        rating_layout = QHBoxLayout()
        rating_label = QLabel("评分:")
        rating_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        rating_layout.addWidget(rating_label)
        
        self.rating_widget = StarRatingWidget()
        self.rating_widget.rating_changed.connect(self._on_rating_changed)
        rating_layout.addWidget(self.rating_widget)
        rating_layout.addStretch()
        detail_layout.addLayout(rating_layout)
        
        # 收藏按钮
        self.favorite_btn = QPushButton("☆ 收藏")
        self.favorite_btn.setCheckable(True)
        self.favorite_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['bg_hover']};
            }}
            QPushButton:checked {{
                background-color: {COLORS['warning']};
                color: white;
                border-color: {COLORS['warning']};
            }}
        """)
        self.favorite_btn.clicked.connect(self._on_favorite_toggled)
        detail_layout.addWidget(self.favorite_btn)
        
        # 标签
        tags_label = QLabel("标签:")
        tags_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        detail_layout.addWidget(tags_label)
        
        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText("用逗号分隔标签")
        self.tags_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 8px 12px;
            }}
            QLineEdit:focus {{
                border-color: {COLORS['primary']};
            }}
        """)
        self.tags_input.editingFinished.connect(self._on_tags_changed)
        detail_layout.addWidget(self.tags_input)
        
        # 描述
        desc_label = QLabel("描述:")
        desc_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        detail_layout.addWidget(desc_label)
        
        self.desc_input = QTextEdit()
        self.desc_input.setPlaceholderText("添加描述...")
        self.desc_input.setMaximumHeight(80)
        self.desc_input.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 8px;
            }}
            QTextEdit:focus {{
                border-color: {COLORS['primary']};
            }}
        """)
        self.desc_input.textChanged.connect(self._on_description_changed)
        detail_layout.addWidget(self.desc_input)
        
        # 分隔线
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.HLine)
        separator2.setStyleSheet(f"background-color: {COLORS['border']};")
        separator2.setFixedHeight(1)
        detail_layout.addWidget(separator2)
        
        # 文件信息
        info_label = QLabel("文件信息")
        info_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['text_primary']};
                font-weight: 600;
            }}
        """)
        detail_layout.addWidget(info_label)
        
        self.info_widget = QWidget()
        self.info_widget.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['bg_tertiary']};
                border-radius: 8px;
            }}
        """)
        info_layout = QVBoxLayout(self.info_widget)
        info_layout.setContentsMargins(12, 12, 12, 12)
        info_layout.setSpacing(8)
        
        self.type_label = QLabel()
        self.type_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        info_layout.addWidget(self.type_label)
        
        self.size_label = QLabel()
        self.size_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        info_layout.addWidget(self.size_label)
        
        self.path_label = QLabel()
        self.path_label.setWordWrap(True)
        self.path_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        info_layout.addWidget(self.path_label)
        
        detail_layout.addWidget(self.info_widget)
        
        # 打开文件按钮
        self.open_btn = QPushButton("打开文件")
        self.open_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {COLORS['primary_hover']};
            }}
        """)
        self.open_btn.clicked.connect(self._on_open_file)
        detail_layout.addWidget(self.open_btn)
        
        # 在文件夹中显示按钮
        self.show_in_folder_btn = QPushButton("在文件夹中显示")
        self.show_in_folder_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 10px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['bg_hover']};
            }}
        """)
        self.show_in_folder_btn.clicked.connect(self._on_show_in_folder)
        detail_layout.addWidget(self.show_in_folder_btn)
        
        detail_layout.addStretch()
        
        container_layout.addWidget(self.detail_widget)
        container_layout.addStretch()
        
        scroll.setWidget(container)
        layout.addWidget(scroll)
    
    def set_asset(self, asset: dict):
        """设置当前素材"""
        self._current_asset = asset
        
        if not asset:
            self.empty_label.show()
            self.detail_widget.hide()
            return
        
        self.empty_label.hide()
        self.detail_widget.show()
        
        # 更新预览图
        self._update_preview(asset)
        
        # 更新文件名
        self.name_label.setText(asset.get('name', 'Unknown'))
        
        # 更新评分
        self.rating_widget.set_rating(asset.get('rating', 0))
        
        # 更新收藏状态
        is_favorite = asset.get('is_favorite', False)
        self.favorite_btn.setChecked(is_favorite)
        self.favorite_btn.setText("⭐ 已收藏" if is_favorite else "☆ 收藏")
        
        # 更新标签
        tags = asset.get('tags', [])
        if isinstance(tags, list):
            self.tags_input.setText(', '.join(tags))
        else:
            self.tags_input.setText('')
        
        # 更新描述
        self.desc_input.setText(asset.get('description', ''))
        
        # 更新文件信息
        file_type = asset.get('file_type', 'unknown')
        self.type_label.setText(f"类型: {file_type.upper()}")
        
        size = format_file_size(asset.get('size', 0))
        self.size_label.setText(f"大小: {size}")
        
        self.path_label.setText(f"路径: {asset.get('path', '')}")
    
    def _update_preview(self, asset: dict):
        """更新预览图"""
        thumb_path = asset.get('thumbnail_path')
        
        if thumb_path:
            pixmap = QPixmap(thumb_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    280, 200,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.preview_label.setPixmap(scaled)
                return
        
        # 默认图标
        self.preview_label.setText("🖼️")
        self.preview_label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS['bg_tertiary']};
                border-radius: 8px;
                color: {COLORS['text_muted']};
                font-size: 48px;
            }}
        """)
    
    def _on_rating_changed(self, rating: int):
        """评分改变"""
        if self._current_asset:
            self.asset_updated.emit(
                self._current_asset['id'],
                {'rating': rating}
            )
    
    def _on_favorite_toggled(self, checked: bool):
        """收藏切换"""
        if self._current_asset:
            self.favorite_btn.setText("⭐ 已收藏" if checked else "☆ 收藏")
            self.asset_updated.emit(
                self._current_asset['id'],
                {'is_favorite': checked}
            )
    
    def _on_tags_changed(self):
        """标签改变"""
        if self._current_asset:
            tags_text = self.tags_input.text().strip()
            tags = [t.strip() for t in tags_text.split(',') if t.strip()]
            self.asset_updated.emit(
                self._current_asset['id'],
                {'tags': tags}
            )
    
    def _on_description_changed(self):
        """描述改变"""
        if self._current_asset:
            description = self.desc_input.toPlainText()
            self.asset_updated.emit(
                self._current_asset['id'],
                {'description': description}
            )
    
    def _on_open_file(self):
        """打开文件"""
        if self._current_asset:
            import os
            import platform
            
            file_path = self._current_asset.get('path')
            if file_path and os.path.exists(file_path):
                if platform.system() == 'Windows':
                    os.startfile(file_path)
                elif platform.system() == 'Darwin':
                    os.system(f'open "{file_path}"')
                else:
                    os.system(f'xdg-open "{file_path}"')
    
    def _on_show_in_folder(self):
        """在文件夹中显示"""
        if self._current_asset:
            import os
            import platform
            import subprocess
            
            file_path = self._current_asset.get('path')
            if file_path and os.path.exists(file_path):
                folder = os.path.dirname(file_path)
                if platform.system() == 'Windows':
                    subprocess.run(['explorer', '/select,', file_path])
                elif platform.system() == 'Darwin':
                    subprocess.run(['open', '-R', file_path])
                else:
                    subprocess.run(['xdg-open', folder])
