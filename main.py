#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据处理工具主程序
"""

import tkinter as tk
from gui_interface import DataProcessingGUI

def main():
    root = tk.Tk()
    app = DataProcessingGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()