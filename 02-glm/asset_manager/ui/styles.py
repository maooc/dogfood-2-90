import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import THEME_DARK, THEME_LIGHT


def get_stylesheet(theme: str = 'dark') -> str:
    colors = THEME_DARK if theme == 'dark' else THEME_LIGHT
    
    return f"""
    QWidget {{
        font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
        font-size: 13px;
        color: {colors['text_primary']};
    }}
    
    QMainWindow {{
        background-color: {colors['bg_primary']};
    }}
    
    QSplitter::handle {{
        background-color: {colors['border']};
        width: 1px;
    }}
    
    QSplitter::handle:hover {{
        background-color: {colors['accent']};
    }}
    
    QScrollArea {{
        background-color: transparent;
        border: none;
    }}
    
    QScrollArea > QWidget > QWidget {{
        background-color: transparent;
    }}
    
    QScrollBar:vertical {{
        background-color: {colors['bg_secondary']};
        width: 12px;
        border: none;
        margin: 0;
    }}
    
    QScrollBar::handle:vertical {{
        background-color: {colors['scrollbar']};
        min-height: 40px;
        border-radius: 6px;
        margin: 2px;
    }}
    
    QScrollBar::handle:vertical:hover {{
        background-color: {colors['bg_hover']};
    }}
    
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    
    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {{
        background: none;
    }}
    
    QScrollBar:horizontal {{
        background-color: {colors['bg_secondary']};
        height: 12px;
        border: none;
        margin: 0;
    }}
    
    QScrollBar::handle:horizontal {{
        background-color: {colors['scrollbar']};
        min-width: 40px;
        border-radius: 6px;
        margin: 2px;
    }}
    
    QScrollBar::handle:horizontal:hover {{
        background-color: {colors['bg_hover']};
    }}
    
    QScrollBar::add-line:horizontal,
    QScrollBar::sub-line:horizontal {{
        width: 0;
    }}
    
    QPushButton {{
        background-color: {colors['bg_tertiary']};
        border: 1px solid {colors['border']};
        border-radius: 4px;
        padding: 6px 16px;
        color: {colors['text_primary']};
    }}
    
    QPushButton:hover {{
        background-color: {colors['bg_hover']};
        border-color: {colors['accent']};
    }}
    
    QPushButton:pressed {{
        background-color: {colors['accent']};
    }}
    
    QPushButton:disabled {{
        background-color: {colors['bg_secondary']};
        color: {colors['text_secondary']};
    }}
    
    QPushButton[class="primary"] {{
        background-color: {colors['accent']};
        border-color: {colors['accent']};
        color: white;
    }}
    
    QPushButton[class="primary"]:hover {{
        background-color: {colors['accent_hover']};
    }}
    
    QPushButton[class="icon"] {{
        background-color: transparent;
        border: none;
        padding: 4px;
        min-width: 28px;
        max-width: 28px;
        min-height: 28px;
        max-height: 28px;
        border-radius: 4px;
    }}
    
    QPushButton[class="icon"]:hover {{
        background-color: {colors['bg_hover']};
    }}
    
    QLineEdit {{
        background-color: {colors['bg_tertiary']};
        border: 1px solid {colors['border']};
        border-radius: 4px;
        padding: 6px 12px;
        color: {colors['text_primary']};
        selection-background-color: {colors['accent']};
    }}
    
    QLineEdit:focus {{
        border-color: {colors['accent']};
    }}
    
    QLineEdit:disabled {{
        background-color: {colors['bg_secondary']};
        color: {colors['text_secondary']};
    }}
    
    QComboBox {{
        background-color: {colors['bg_tertiary']};
        border: 1px solid {colors['border']};
        border-radius: 4px;
        padding: 6px 12px;
        color: {colors['text_primary']};
        min-width: 100px;
    }}
    
    QComboBox:hover {{
        border-color: {colors['accent']};
    }}
    
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    
    QComboBox::down-arrow {{
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 6px solid {colors['text_secondary']};
        margin-right: 8px;
    }}
    
    QComboBox QAbstractItemView {{
        background-color: {colors['bg_secondary']};
        border: 1px solid {colors['border']};
        selection-background-color: {colors['bg_selected']};
        padding: 4px;
    }}
    
    QListWidget {{
        background-color: transparent;
        border: none;
        outline: none;
    }}
    
    QListWidget::item {{
        background-color: transparent;
        border-radius: 4px;
        padding: 8px 12px;
        margin: 2px 4px;
    }}
    
    QListWidget::item:hover {{
        background-color: {colors['bg_hover']};
    }}
    
    QListWidget::item:selected {{
        background-color: {colors['bg_selected']};
        color: {colors['text_highlight']};
    }}
    
    QListWidget::item:selected:!active {{
        background-color: {colors['bg_selected']};
    }}
    
    QTreeWidget {{
        background-color: transparent;
        border: none;
        outline: none;
    }}
    
    QTreeWidget::item {{
        background-color: transparent;
        border-radius: 4px;
        padding: 6px 8px;
        margin: 1px 4px;
    }}
    
    QTreeWidget::item:hover {{
        background-color: {colors['bg_hover']};
    }}
    
    QTreeWidget::item:selected {{
        background-color: {colors['bg_selected']};
        color: {colors['text_highlight']};
    }}
    
    QTreeWidget::branch {{
        background-color: transparent;
    }}
    
    QGroupBox {{
        background-color: transparent;
        border: 1px solid {colors['border']};
        border-radius: 6px;
        margin-top: 12px;
        padding-top: 8px;
    }}
    
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 8px;
        color: {colors['text_secondary']};
    }}
    
    QLabel {{
        background-color: transparent;
        color: {colors['text_primary']};
    }}
    
    QLabel[class="title"] {{
        font-size: 15px;
        font-weight: bold;
        color: {colors['text_highlight']};
    }}
    
    QLabel[class="subtitle"] {{
        font-size: 11px;
        color: {colors['text_secondary']};
    }}
    
    QLabel[class="section"] {{
        font-size: 12px;
        font-weight: bold;
        color: {colors['text_secondary']};
        text-transform: uppercase;
        letter-spacing: 1px;
    }}
    
    QProgressBar {{
        background-color: {colors['bg_tertiary']};
        border: none;
        border-radius: 4px;
        text-align: center;
        height: 6px;
    }}
    
    QProgressBar::chunk {{
        background-color: {colors['accent']};
        border-radius: 4px;
    }}
    
    QSlider::groove:horizontal {{
        background-color: {colors['bg_tertiary']};
        height: 4px;
        border-radius: 2px;
    }}
    
    QSlider::handle:horizontal {{
        background-color: {colors['accent']};
        width: 14px;
        height: 14px;
        margin: -5px 0;
        border-radius: 7px;
    }}
    
    QSlider::handle:horizontal:hover {{
        background-color: {colors['accent_hover']};
    }}
    
    QCheckBox {{
        spacing: 8px;
    }}
    
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 3px;
        border: 1px solid {colors['border']};
        background-color: {colors['bg_tertiary']};
    }}
    
    QCheckBox::indicator:checked {{
        background-color: {colors['accent']};
        border-color: {colors['accent']};
    }}
    
    QCheckBox::indicator:hover {{
        border-color: {colors['accent']};
    }}
    
    QRadioButton {{
        spacing: 8px;
    }}
    
    QRadioButton::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 8px;
        border: 1px solid {colors['border']};
        background-color: {colors['bg_tertiary']};
    }}
    
    QRadioButton::indicator:checked {{
        background-color: {colors['accent']};
        border-color: {colors['accent']};
    }}
    
    QMenu {{
        background-color: {colors['bg_secondary']};
        border: 1px solid {colors['border']};
        border-radius: 6px;
        padding: 4px;
    }}
    
    QMenu::item {{
        padding: 6px 32px 6px 12px;
        border-radius: 4px;
    }}
    
    QMenu::item:selected {{
        background-color: {colors['bg_selected']};
    }}
    
    QMenu::separator {{
        height: 1px;
        background-color: {colors['border']};
        margin: 4px 8px;
    }}
    
    QToolTip {{
        background-color: {colors['bg_secondary']};
        border: 1px solid {colors['border']};
        border-radius: 4px;
        padding: 6px 10px;
        color: {colors['text_primary']};
    }}
    
    QStatusBar {{
        background-color: {colors['bg_secondary']};
        border-top: 1px solid {colors['border']};
        padding: 4px 8px;
    }}
    
    QToolBar {{
        background-color: {colors['bg_secondary']};
        border: none;
        spacing: 4px;
        padding: 4px;
    }}
    
    QToolBar::separator {{
        background-color: {colors['border']};
        width: 1px;
        margin: 4px 8px;
    }}
    
    QDockWidget {{
        background-color: {colors['bg_secondary']};
        titlebar-close-icon: none;
        titlebar-normal-icon: none;
    }}
    
    QDockWidget::title {{
        background-color: {colors['bg_tertiary']};
        padding: 8px;
        text-align: left;
    }}
    
    QTabWidget::pane {{
        border: 1px solid {colors['border']};
        border-radius: 4px;
        background-color: transparent;
    }}
    
    QTabBar::tab {{
        background-color: {colors['bg_tertiary']};
        border: 1px solid {colors['border']};
        border-bottom: none;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
        padding: 8px 16px;
        margin-right: 2px;
    }}
    
    QTabBar::tab:selected {{
        background-color: {colors['bg_primary']};
        border-bottom: 1px solid {colors['bg_primary']};
    }}
    
    QTabBar::tab:hover:!selected {{
        background-color: {colors['bg_hover']};
    }}
    
    QFrame[class="card"] {{
        background-color: {colors['bg_secondary']};
        border: 1px solid {colors['border']};
        border-radius: 8px;
    }}
    
    QFrame[class="separator"] {{
        background-color: {colors['border']};
        max-height: 1px;
    }}
"""


def get_rating_stylesheet(theme: str = 'dark') -> str:
    colors = THEME_DARK if theme == 'dark' else THEME_LIGHT
    return f"""
        StarRating {{
            background-color: transparent;
        }}
    """


def get_tag_stylesheet(theme: str = 'dark') -> str:
    colors = THEME_DARK if theme == 'dark' else THEME_LIGHT
    return f"""
        TagWidget {{
            background-color: {colors['tag_bg']};
            border-radius: 12px;
            padding: 2px 8px;
        }}
    """
