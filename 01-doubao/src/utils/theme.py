from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

class ThemeManager:
    @staticmethod
    def apply_dark_theme(app: QApplication):
        app.setStyle("Fusion")
        
        palette = QPalette()
        
        bg_color = QColor(30, 30, 36)
        bg_light = QColor(41, 41, 48)
        bg_lighter = QColor(50, 50, 58)
        text_color = QColor(220, 220, 220)
        text_disabled = QColor(120, 120, 120)
        accent_color = QColor(99, 102, 241)
        accent_hover = QColor(129, 132, 255)
        
        palette.setColor(QPalette.Window, bg_color)
        palette.setColor(QPalette.WindowText, text_color)
        palette.setColor(QPalette.Base, bg_light)
        palette.setColor(QPalette.AlternateBase, bg_lighter)
        palette.setColor(QPalette.ToolTipBase, bg_light)
        palette.setColor(QPalette.ToolTipText, text_color)
        palette.setColor(QPalette.Text, text_color)
        palette.setColor(QPalette.Disabled, QPalette.Text, text_disabled)
        palette.setColor(QPalette.Button, bg_light)
        palette.setColor(QPalette.ButtonText, text_color)
        palette.setColor(QPalette.Disabled, QPalette.ButtonText, text_disabled)
        palette.setColor(QPalette.BrightText, Qt.white)
        palette.setColor(QPalette.Link, accent_color)
        palette.setColor(QPalette.Highlight, accent_color)
        palette.setColor(QPalette.HighlightedText, Qt.white)
        
        app.setPalette(palette)
        
        app.setStyleSheet(f"""
            QWidget {{
                font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
                font-size: 13px;
            }}
            
            QScrollBar:vertical {{
                border: none;
                background: {bg_light.name()};
                width: 10px;
                margin: 0;
            }}
            
            QScrollBar::handle:vertical {{
                background: {bg_lighter.name()};
                min-height: 20px;
                border-radius: 5px;
                margin: 2px;
            }}
            
            QScrollBar::handle:vertical:hover {{
                background: {accent_color.name()};
            }}
            
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                border: none;
                background: none;
            }}
            
            QScrollBar:horizontal {{
                border: none;
                background: {bg_light.name()};
                height: 10px;
                margin: 0;
            }}
            
            QScrollBar::handle:horizontal {{
                background: {bg_lighter.name()};
                min-width: 20px;
                border-radius: 5px;
                margin: 2px;
            }}
            
            QScrollBar::handle:horizontal:hover {{
                background: {accent_color.name()};
            }}
            
            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {{
                border: none;
                background: none;
            }}
            
            QLineEdit, QTextEdit {{
                border: 1px solid {bg_lighter.name()};
                border-radius: 6px;
                padding: 8px 12px;
                background: {bg_light.name()};
                selection-background-color: {accent_color.name()};
            }}
            
            QLineEdit:focus, QTextEdit:focus {{
                border: 1px solid {accent_color.name()};
            }}
            
            QPushButton {{
                background: {bg_lighter.name()};
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                color: {text_color.name()};
            }}
            
            QPushButton:hover {{
                background: {accent_color.name()};
                color: white;
            }}
            
            QPushButton:pressed {{
                background: {accent_hover.name()};
            }}
            
            QPushButton:checked {{
                background: {accent_color.name()};
                color: white;
            }}
            
            QComboBox {{
                border: 1px solid {bg_lighter.name()};
                border-radius: 6px;
                padding: 6px 12px;
                background: {bg_light.name()};
                min-width: 100px;
            }}
            
            QComboBox:focus {{
                border-color: {accent_color.name()};
            }}
            
            QComboBox QAbstractItemView {{
                border: 1px solid {bg_lighter.name()};
                background: {bg_light.name()};
                selection-background-color: {accent_color.name()};
            }}
            
            QTabWidget::pane {{
                border: 1px solid {bg_lighter.name()};
                border-radius: 6px;
                background: {bg_light.name()};
            }}
            
            QTabBar::tab {{
                background: {bg_color.name()};
                border: 1px solid {bg_lighter.name()};
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                padding: 8px 16px;
                margin-right: 2px;
            }}
            
            QTabBar::tab:selected {{
                background: {bg_light.name()};
                border-color: {bg_lighter.name()};
            }}
            
            QTabBar::tab:hover {{
                background: {bg_lighter.name()};
            }}
            
            QListWidget, QTreeWidget {{
                border: 1px solid {bg_lighter.name()};
                border-radius: 6px;
                background: {bg_light.name()};
                alternate-background-color: {bg_color.name()};
            }}
            
            QListWidget::item, QTreeWidget::item {{
                padding: 4px;
            }}
            
            QListWidget::item:selected, QTreeWidget::item:selected {{
                background: {accent_color.name()};
                color: white;
            }}
            
            QSplitter::handle {{
                background: {bg_lighter.name()};
            }}
            
            QSplitter::handle:horizontal {{
                width: 2px;
            }}
            
            QSplitter::handle:vertical {{
                height: 2px;
            }}
            
            QMenu {{
                background: {bg_light.name()};
                border: 1px solid {bg_lighter.name()};
                border-radius: 6px;
                padding: 4px;
            }}
            
            QMenu::item {{
                padding: 6px 24px 6px 8px;
                border-radius: 4px;
            }}
            
            QMenu::item:selected {{
                background: {accent_color.name()};
                color: white;
            }}
            
            QMenu::separator {{
                height: 1px;
                background: {bg_lighter.name()};
                margin: 4px 0;
            }}
            
            QProgressBar {{
                border: none;
                background: {bg_lighter.name()};
                border-radius: 4px;
                text-align: center;
            }}
            
            QProgressBar::chunk {{
                background: {accent_color.name()};
                border-radius: 4px;
            }}
        """)
