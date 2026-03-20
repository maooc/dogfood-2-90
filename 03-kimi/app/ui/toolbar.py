from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLineEdit, QPushButton, 
    QComboBox, QLabel, QButtonGroup, QToolButton,
    QMenu, QFrame, QSpinBox, QDateEdit
)
from PySide6.QtCore import Signal, Qt, QDate
from PySide6.QtGui import QIcon, QAction

from app.ui.styles import COLORS


class FilterButton(QPushButton):
    """筛选按钮（带下拉菜单）"""
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(32)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 6px 12px;
                text-align: left;
            }}
            QPushButton:hover {{
                background-color: {COLORS['bg_hover']};
                color: {COLORS['text_primary']};
            }}
            QPushButton::menu-indicator {{
                subcontrol-origin: padding;
                subcontrol-position: right center;
                margin-right: 4px;
            }}
        """)


class Toolbar(QWidget):
    """顶部工具栏"""
    
    search_changed = Signal(str)
    sort_changed = Signal(str, str)
    view_mode_changed = Signal(str)
    import_clicked = Signal()
    filter_changed = Signal(dict)  # 筛选条件改变
    batch_mode_toggled = Signal(bool)  # 批量模式切换
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_filters = {}
        self._batch_mode = False
        self._setup_ui()
    
    def _setup_ui(self):
        """设置UI"""
        self.setFixedHeight(56)
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['bg_secondary']};
                border-bottom: 1px solid {COLORS['border']};
            }}
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(12)
        
        # Logo / 标题
        title_label = QLabel("Seedance")
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['primary']};
                font-size: 18px;
                font-weight: 700;
            }}
        """)
        layout.addWidget(title_label)
        
        layout.addSpacing(16)
        
        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索素材...")
        self.search_input.setFixedWidth(200)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border-color: {COLORS['primary']};
            }}
            QLineEdit::placeholder {{
                color: {COLORS['text_muted']};
            }}
        """)
        self.search_input.textChanged.connect(self.search_changed.emit)
        layout.addWidget(self.search_input)
        
        # 分隔线
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setStyleSheet(f"background-color: {COLORS['border']};")
        separator.setFixedWidth(1)
        separator.setFixedHeight(24)
        layout.addWidget(separator)
        
        # 类型筛选
        self.type_filter = FilterButton("类型")
        self.type_menu = QMenu(self)
        self.type_menu.setStyleSheet(self._get_menu_style())
        self._type_actions = {}
        for text, value in [("全部类型", None), ("图片", "image"), ("视频", "video"), 
                            ("音频", "audio"), ("文档", "document")]:
            action = QAction(text, self, checkable=True)
            action.triggered.connect(lambda checked, v=value: self._on_type_filter_changed(v))
            self._type_actions[value] = action
            self.type_menu.addAction(action)
        self._type_actions[None].setChecked(True)
        self.type_filter.setMenu(self.type_menu)
        layout.addWidget(self.type_filter)
        
        # 评分筛选
        self.rating_filter = FilterButton("评分")
        self.rating_menu = QMenu(self)
        self.rating_menu.setStyleSheet(self._get_menu_style())
        self._rating_actions = {}
        for text, value in [("全部评分", None), ("5星", 5), ("4星及以上", 4), 
                            ("3星及以上", 3), ("2星及以上", 2), ("1星及以上", 1), ("未评分", 0)]:
            action = QAction(text, self, checkable=True)
            action.triggered.connect(lambda checked, v=value: self._on_rating_filter_changed(v))
            self._rating_actions[value] = action
            self.rating_menu.addAction(action)
        self._rating_actions[None].setChecked(True)
        self.rating_filter.setMenu(self.rating_menu)
        layout.addWidget(self.rating_filter)
        
        # 日期筛选
        self.date_filter = FilterButton("日期")
        self.date_menu = QMenu(self)
        self.date_menu.setStyleSheet(self._get_menu_style())
        self._date_actions = {}
        for text, value in [("全部时间", None), ("今天", "today"), ("最近7天", "week"), 
                            ("最近30天", "month"), ("最近90天", "quarter")]:
            action = QAction(text, self, checkable=True)
            action.triggered.connect(lambda checked, v=value: self._on_date_filter_changed(v))
            self._date_actions[value] = action
            self.date_menu.addAction(action)
        self._date_actions[None].setChecked(True)
        self.date_filter.setMenu(self.date_menu)
        layout.addWidget(self.date_filter)
        
        # 标签筛选
        self.tag_filter = FilterButton("标签")
        self.tag_menu = QMenu(self)
        self.tag_menu.setStyleSheet(self._get_menu_style())
        self.tag_filter.setMenu(self.tag_menu)
        layout.addWidget(self.tag_filter)
        
        # 清除筛选按钮
        self.clear_filter_btn = QPushButton("清除筛选")
        self.clear_filter_btn.setFixedHeight(32)
        self.clear_filter_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {COLORS['text_muted']};
                border: none;
                padding: 6px 12px;
            }}
            QPushButton:hover {{
                color: {COLORS['text_primary']};
            }}
        """)
        self.clear_filter_btn.clicked.connect(self._clear_filters)
        self.clear_filter_btn.hide()
        layout.addWidget(self.clear_filter_btn)
        
        layout.addStretch()
        
        # 批量模式按钮
        self.batch_btn = QToolButton()
        self.batch_btn.setText("批量")
        self.batch_btn.setCheckable(True)
        self.batch_btn.setFixedSize(60, 32)
        self.batch_btn.setStyleSheet(f"""
            QToolButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                font-weight: 500;
            }}
            QToolButton:hover {{
                background-color: {COLORS['bg_hover']};
            }}
            QToolButton:checked {{
                background-color: {COLORS['primary']};
                color: white;
                border-color: {COLORS['primary']};
            }}
        """)
        self.batch_btn.clicked.connect(self._on_batch_mode_toggled)
        layout.addWidget(self.batch_btn)
        
        layout.addSpacing(8)
        
        # 排序选项
        sort_label = QLabel("排序:")
        sort_label.setStyleSheet(f"color: {COLORS['text_secondary']};")
        layout.addWidget(sort_label)
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["导入时间", "名称", "修改时间", "评分", "大小"])
        self.sort_combo.setCurrentIndex(0)
        self.sort_combo.setFixedWidth(100)
        self.sort_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 6px 10px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 20px;
            }}
        """)
        self.sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        layout.addWidget(self.sort_combo)
        
        # 排序方向
        self.sort_order_btn = QToolButton()
        self.sort_order_btn.setText("↓")
        self.sort_order_btn.setCheckable(True)
        self.sort_order_btn.setFixedSize(32, 32)
        self.sort_order_btn.setStyleSheet(f"""
            QToolButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                font-weight: bold;
            }}
            QToolButton:hover {{
                background-color: {COLORS['bg_hover']};
            }}
            QToolButton:checked {{
                color: {COLORS['primary']};
            }}
        """)
        self.sort_order_btn.clicked.connect(self._on_sort_changed)
        layout.addWidget(self.sort_order_btn)
        
        layout.addSpacing(12)
        
        # 视图模式切换
        self.view_grid_btn = QToolButton()
        self.view_grid_btn.setText("⊞")
        self.view_grid_btn.setCheckable(True)
        self.view_grid_btn.setChecked(True)
        self.view_grid_btn.setFixedSize(32, 32)
        self.view_grid_btn.setToolTip("网格视图")
        
        self.view_list_btn = QToolButton()
        self.view_list_btn.setText("☰")
        self.view_list_btn.setCheckable(True)
        self.view_list_btn.setFixedSize(32, 32)
        self.view_list_btn.setToolTip("列表视图")
        
        view_style = f"""
            QToolButton {{
                background-color: {COLORS['bg_tertiary']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                font-size: 14px;
            }}
            QToolButton:hover {{
                background-color: {COLORS['bg_hover']};
            }}
            QToolButton:checked {{
                background-color: {COLORS['primary']};
                color: white;
                border-color: {COLORS['primary']};
            }}
        """
        self.view_grid_btn.setStyleSheet(view_style)
        self.view_list_btn.setStyleSheet(view_style)
        
        self.view_group = QButtonGroup(self)
        self.view_group.addButton(self.view_grid_btn)
        self.view_group.addButton(self.view_list_btn)
        self.view_group.buttonClicked.connect(self._on_view_mode_changed)
        
        layout.addWidget(self.view_grid_btn)
        layout.addWidget(self.view_list_btn)
        
        layout.addSpacing(12)
        
        # 导入按钮
        self.import_btn = QPushButton("+ 导入")
        self.import_btn.setFixedHeight(32)
        self.import_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['primary']};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: 600;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['primary_hover']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['primary']};
            }}
            QPushButton:disabled {{
                background-color: {COLORS['bg_hover']};
                color: {COLORS['text_muted']};
            }}
        """)
        self.import_btn.clicked.connect(self.import_clicked.emit)
        layout.addWidget(self.import_btn)
    
    def _get_menu_style(self) -> str:
        """获取菜单样式"""
        return f"""
            QMenu {{
                background-color: {COLORS['bg_secondary']};
                color: {COLORS['text_primary']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                padding: 8px;
            }}
            QMenu::item {{
                padding: 8px 24px;
                border-radius: 6px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['primary']};
            }}
            QMenu::separator {{
                height: 1px;
                background-color: {COLORS['border']};
                margin: 6px 0;
            }}
        """
    
    def _on_type_filter_changed(self, value):
        """类型筛选改变"""
        # 更新选中状态
        for v, action in self._type_actions.items():
            action.setChecked(v == value)
        
        if value:
            self._current_filters['file_type'] = value
        else:
            self._current_filters.pop('file_type', None)
        
        self._update_filter_button_text(self.type_filter, "类型", value)
        self._emit_filter_changed()
    
    def _on_rating_filter_changed(self, value):
        """评分筛选改变"""
        for v, action in self._rating_actions.items():
            action.setChecked(v == value)
        
        if value is not None:
            if value == 0:
                self._current_filters['rating'] = 0
            else:
                self._current_filters['rating_min'] = value
                self._current_filters.pop('rating', None)
        else:
            self._current_filters.pop('rating', None)
            self._current_filters.pop('rating_min', None)
        
        text_map = {None: "评分", 0: "未评分", 1: "1星+", 2: "2星+", 3: "3星+", 4: "4星+", 5: "5星"}
        self._update_filter_button_text(self.rating_filter, "评分", text_map.get(value))
        self._emit_filter_changed()
    
    def _on_date_filter_changed(self, value):
        """日期筛选改变"""
        for v, action in self._date_actions.items():
            action.setChecked(v == value)
        
        from datetime import datetime, timedelta
        
        if value:
            today = datetime.now()
            if value == "today":
                date_from = today.replace(hour=0, minute=0, second=0).isoformat()
            elif value == "week":
                date_from = (today - timedelta(days=7)).isoformat()
            elif value == "month":
                date_from = (today - timedelta(days=30)).isoformat()
            elif value == "quarter":
                date_from = (today - timedelta(days=90)).isoformat()
            else:
                date_from = None
            
            if date_from:
                self._current_filters['date_from'] = date_from
        else:
            self._current_filters.pop('date_from', None)
        
        text_map = {None: "日期", "today": "今天", "week": "7天内", 
                    "month": "30天内", "quarter": "90天内"}
        self._update_filter_button_text(self.date_filter, "日期", text_map.get(value))
        self._emit_filter_changed()
    
    def _update_filter_button_text(self, button: QPushButton, default: str, value):
        """更新筛选按钮文本"""
        if value:
            button.setText(f"{default}: {value}")
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['primary_light']};
                    color: {COLORS['primary']};
                    border: 1px solid {COLORS['primary']};
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: left;
                    font-weight: 500;
                }}
            """)
        else:
            button.setText(default)
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['bg_tertiary']};
                    color: {COLORS['text_secondary']};
                    border: 1px solid {COLORS['border']};
                    border-radius: 6px;
                    padding: 6px 12px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background-color: {COLORS['bg_hover']};
                    color: {COLORS['text_primary']};
                }}
            """)
    
    def _clear_filters(self):
        """清除所有筛选"""
        self._current_filters = {}
        
        # 重置所有筛选按钮
        for action in self._type_actions.values():
            action.setChecked(False)
        self._type_actions[None].setChecked(True)
        self._update_filter_button_text(self.type_filter, "类型", None)
        
        for action in self._rating_actions.values():
            action.setChecked(False)
        self._rating_actions[None].setChecked(True)
        self._update_filter_button_text(self.rating_filter, "评分", None)
        
        for action in self._date_actions.values():
            action.setChecked(False)
        self._date_actions[None].setChecked(True)
        self._update_filter_button_text(self.date_filter, "日期", None)
        
        self.clear_filter_btn.hide()
        self.filter_changed.emit(self._current_filters)
    
    def _emit_filter_changed(self):
        """发送筛选改变信号"""
        if self._current_filters:
            self.clear_filter_btn.show()
        else:
            self.clear_filter_btn.hide()
        self.filter_changed.emit(self._current_filters)
    
    def _on_batch_mode_toggled(self, checked: bool):
        """批量模式切换"""
        self._batch_mode = checked
        self.batch_mode_toggled.emit(checked)
    
    def _on_sort_changed(self):
        """排序改变"""
        sort_map = {
            0: ('import_date', 'DESC'),
            1: ('name', 'ASC'),
            2: ('modified_date', 'DESC'),
            3: ('rating', 'DESC'),
            4: ('size', 'DESC'),
        }
        
        sort_by, default_order = sort_map.get(self.sort_combo.currentIndex(), ('import_date', 'DESC'))
        
        if self.sort_order_btn.isChecked():
            sort_order = 'ASC' if default_order == 'DESC' else 'DESC'
            self.sort_order_btn.setText("↑")
        else:
            sort_order = default_order
            self.sort_order_btn.setText("↓")
        
        self.sort_changed.emit(sort_by, sort_order)
    
    def _on_view_mode_changed(self):
        """视图模式改变"""
        if self.view_grid_btn.isChecked():
            self.view_mode_changed.emit('grid')
        else:
            self.view_mode_changed.emit('list')
    
    def update_tag_menu(self, tags: list):
        """更新标签菜单"""
        self.tag_menu.clear()
        self._tag_actions = {}
        
        all_action = QAction("全部标签", self, checkable=True)
        all_action.setChecked(True)
        all_action.triggered.connect(lambda: self._on_tag_filter_changed(None))
        self._tag_actions[None] = all_action
        self.tag_menu.addAction(all_action)
        
        self.tag_menu.addSeparator()
        
        for tag in tags:
            action = QAction(f"{tag['name']} ({tag.get('count', 0)})", self, checkable=True)
            action.triggered.connect(lambda checked, t=tag: self._on_tag_filter_changed(t))
            self._tag_actions[tag['id']] = action
            self.tag_menu.addAction(action)
    
    def _on_tag_filter_changed(self, tag):
        """标签筛选改变"""
        for tag_id, action in self._tag_actions.items():
            action.setChecked(tag_id == (tag['id'] if tag else None))
        
        if tag:
            self._current_filters['tag_id'] = tag['id']
            self._update_filter_button_text(self.tag_filter, "标签", tag['name'])
        else:
            self._current_filters.pop('tag_id', None)
            self._update_filter_button_text(self.tag_filter, "标签", None)
        
        self._emit_filter_changed()
    
    def get_search_text(self) -> str:
        """获取搜索文本"""
        return self.search_input.text().strip()
    
    def get_sort_settings(self) -> tuple:
        """获取排序设置"""
        sort_map = {
            0: ('import_date', 'DESC'),
            1: ('name', 'ASC'),
            2: ('modified_date', 'DESC'),
            3: ('rating', 'DESC'),
            4: ('size', 'DESC'),
        }
        
        sort_by, default_order = sort_map.get(self.sort_combo.currentIndex(), ('import_date', 'DESC'))
        
        if self.sort_order_btn.isChecked():
            sort_order = 'ASC' if default_order == 'DESC' else 'DESC'
        else:
            sort_order = default_order
        
        return sort_by, sort_order
    
    def get_filters(self) -> dict:
        """获取当前筛选条件"""
        return self._current_filters.copy()
    
    def set_import_button_enabled(self, enabled: bool):
        """设置导入按钮状态"""
        self.import_btn.setEnabled(enabled)
    
    @property
    def batch_mode(self) -> bool:
        return self._batch_mode


# 避免循环导入
from PySide6.QtWidgets import QLabel
