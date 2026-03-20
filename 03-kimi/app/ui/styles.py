"""
应用样式定义 - 创意工具风格
"""

# 颜色系统
COLORS = {
    # 主色调
    'primary': '#6366f1',
    'primary_hover': '#4f46e5',
    'primary_light': '#e0e7ff',
    
    # 背景色
    'bg_primary': '#0f0f11',
    'bg_secondary': '#18181b',
    'bg_tertiary': '#27272a',
    'bg_hover': '#3f3f46',
    
    # 文字色
    'text_primary': '#fafafa',
    'text_secondary': '#a1a1aa',
    'text_muted': '#71717a',
    
    # 边框色
    'border': '#27272a',
    'border_hover': '#3f3f46',
    
    # 功能色
    'success': '#22c55e',
    'warning': '#f59e0b',
    'error': '#ef4444',
    'info': '#3b82f6',
    
    # 文件类型色
    'image': '#6366f1',
    'video': '#ef4444',
    'audio': '#22c55e',
    'document': '#f59e0b',
}

# 全局样式
GLOBAL_STYLE = f"""
QMainWindow {{
    background-color: {COLORS['bg_primary']};
    color: {COLORS['text_primary']};
}}

QWidget {{
    background-color: {COLORS['bg_primary']};
    color: {COLORS['text_primary']};
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    font-size: 13px;
}}

QScrollBar:vertical {{
    background-color: transparent;
    width: 8px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS['bg_hover']};
    border-radius: 4px;
    min-height: 30px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS['text_muted']};
}}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    background-color: transparent;
    height: 8px;
    border-radius: 4px;
}}

QScrollBar::handle:horizontal {{
    background-color: {COLORS['bg_hover']};
    border-radius: 4px;
    min-width: 30px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {COLORS['text_muted']};
}}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

QToolTip {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 4px;
    padding: 4px 8px;
}}
"""

# 按钮样式
BUTTON_STYLE = f"""
QPushButton {{
    background-color: {COLORS['bg_tertiary']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {COLORS['bg_hover']};
    border-color: {COLORS['border_hover']};
}}

QPushButton:pressed {{
    background-color: {COLORS['bg_tertiary']};
}}

QPushButton:disabled {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_muted']};
}}

QPushButton#primary {{
    background-color: {COLORS['primary']};
    color: white;
    border: none;
}}

QPushButton#primary:hover {{
    background-color: {COLORS['primary_hover']};
}}
"""

# 输入框样式
INPUT_STYLE = f"""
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

QLineEdit::placeholder {{
    color: {COLORS['text_muted']};
}}
"""

# 列表样式
LIST_STYLE = f"""
QListWidget {{
    background-color: transparent;
    border: none;
    outline: none;
}}

QListWidget::item {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    border-radius: 6px;
    padding: 8px 12px;
    margin: 2px 4px;
}}

QListWidget::item:hover {{
    background-color: {COLORS['bg_tertiary']};
    color: {COLORS['text_primary']};
}}

QListWidget::item:selected {{
    background-color: {COLORS['primary']};
    color: white;
}}
"""

# 树形控件样式
TREE_STYLE = f"""
QTreeWidget {{
    background-color: transparent;
    border: none;
    outline: none;
}}

QTreeWidget::item {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    border-radius: 6px;
    padding: 6px 8px;
    margin: 2px 4px;
}}

QTreeWidget::item:hover {{
    background-color: {COLORS['bg_tertiary']};
    color: {COLORS['text_primary']};
}}

QTreeWidget::item:selected {{
    background-color: {COLORS['primary']};
    color: white;
}}

QTreeWidget::branch {{
    background-color: transparent;
}}

QTreeWidget::branch:has-children:!has-siblings:closed,
QTreeWidget::branch:closed:has-children:has-siblings {{
    image: none;
}}

QTreeWidget::branch:open:has-children:!has-siblings,
QTreeWidget::branch:open:has-children:has-siblings {{
    image: none;
}}
"""

# 标签样式
LABEL_STYLE = f"""
QLabel {{
    color: {COLORS['text_primary']};
    background-color: transparent;
}}

QLabel#title {{
    font-size: 16px;
    font-weight: 600;
}}

QLabel#subtitle {{
    color: {COLORS['text_secondary']};
    font-size: 12px;
}}

QLabel#muted {{
    color: {COLORS['text_muted']};
}}
"""

# 分隔线样式
SEPARATOR_STYLE = f"""
QFrame#separator {{
    background-color: {COLORS['border']};
    max-height: 1px;
}}
"""

# 组合框样式
COMBOBOX_STYLE = f"""
QComboBox {{
    background-color: {COLORS['bg_tertiary']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 6px 12px;
    min-width: 100px;
}}

QComboBox:hover {{
    border-color: {COLORS['border_hover']};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox QAbstractItemView {{
    background-color: {COLORS['bg_secondary']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    selection-background-color: {COLORS['primary']};
}}
"""

# 完整样式表
def get_full_stylesheet() -> str:
    """获取完整样式表"""
    return (
        GLOBAL_STYLE +
        BUTTON_STYLE +
        INPUT_STYLE +
        LIST_STYLE +
        TREE_STYLE +
        LABEL_STYLE +
        SEPARATOR_STYLE +
        COMBOBOX_STYLE
    )
