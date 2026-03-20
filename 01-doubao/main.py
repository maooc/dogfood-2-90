#!/usr/bin/env python3
import sys
from PySide6.QtWidgets import QApplication

from src.ui import MainWindow
from src.utils.theme import ThemeManager

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("素材库工作台")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("AssetManager")
    
    ThemeManager.apply_dark_theme(app)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
