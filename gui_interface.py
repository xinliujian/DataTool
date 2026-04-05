import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import threading
import os
import json  # 添加json导入用于配置序列化
import pandas as pd  # 添加pandas导入
from pathlib import Path
from data_processor import DataProcessor

class DataProcessingGUI:
    """数据处理GUI界面"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("数据处理工具")
        self.root.geometry("1600x900")  # 更大的窗口宽度
        self.root.minsize(1400, 700)  # 更大的最小宽度
        
        
        
        self.processor = DataProcessor()
        self.header_rows = {}  # 存储每个文件的表头行
        self.matching_files = {}  # 存储匹配的文件
        self.chart_settings = {}  # 存储每个文件的图表设置列表
        self.header_row_settings = {}  # 存储每个文件的持久化表头行设置
        self.valid_columns_settings = {}  # 存储每个文件的有效列号设置
        self.remove_summary_settings = {}  # 存储每个文件的汇总行移除设置
        
        self.y_selected_var = tk.StringVar(value="未选择Y轴值")
        self.selected_y_fields = []  # 存储选中的Y轴字段
        
        # 添加输入文件夹变量
        self.input_folder_var = tk.StringVar()
        
        # 配置文件路径
        self.config_file = "chart_configurations.json"
        
        self.setup_ui()
        self.load_keywords_to_ui()
        self.load_chart_configurations()  # 加载持久化配置
        
    def setup_ui(self):
        """设置用户界面"""
        # 主框架 - 使用更大的padding
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 输入文件夹选择 - 增加宽度和更好的布局
        folder_frame = ttk.LabelFrame(main_frame, text="输入设置", padding="12")
        folder_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), padx=8, pady=8)
        
        ttk.Label(folder_frame, text="输入文件夹:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Entry(folder_frame, textvariable=self.input_folder_var, width=85).grid(row=0, column=1, padx=5, sticky=(tk.W, tk.E))
        ttk.Button(folder_frame, text="浏览...", command=self.browse_input_folder, width=10).grid(row=0, column=2, padx=(5, 0))
        # 将查找文件按钮放在浏览按钮右边
        ttk.Button(folder_frame, text="查找文件", command=self.find_files, width=10).grid(row=0, column=3, padx=(5, 0))
        
        # 配置folder_frame的列权重
        folder_frame.columnconfigure(1, weight=1)
        
        # 文件列表 - 调整比例，增加高度
        files_frame = ttk.LabelFrame(main_frame, text="文件列表", padding="12")
        files_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(8, 4), pady=8)
        # files_frame.configure(style='Debug.TLabelframe')  # 用于调试
        
        # 文件列表显示 - 使用Treeview支持多列和编辑，进一步减少高度以节省空间
        # 创建包含Treeview和滚动条的Frame以确保正确布局
        tree_frame = ttk.Frame(files_frame)
        tree_frame.pack(pady=(0, 8), fill=tk.BOTH, expand=True)
        
        self.files_tree = ttk.Treeview(tree_frame, columns=("filename", "header_row", "valid_columns", "remove_summary"), show="headings", height=7)
        self.files_tree.heading("filename", text="文件名")
        self.files_tree.heading("header_row", text="表头行")
        self.files_tree.heading("valid_columns", text="有效列号")
        self.files_tree.heading("remove_summary", text="移除汇总行")
        self.files_tree.column("filename", width=600, minwidth=300)  # 从400增加到600
        self.files_tree.column("header_row", width=80, anchor="center", minwidth=60)  # 略微增加
        self.files_tree.column("valid_columns", width=120, anchor="center", minwidth=80)  # 略微增加
        self.files_tree.column("remove_summary", width=100, anchor="center", minwidth=70)  # 略微增加
        
        # 添加垂直滚动条 - 先创建滚动条
        files_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.files_tree.yview)
        self.files_tree.configure(yscrollcommand=files_scrollbar.set)
        
        # 正确的pack顺序：先滚动条，后Treeview
        files_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.files_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 绑定双击事件（用于预览）
        self.files_tree.bind('<Double-Button-1>', self.on_file_double_click)
        
        # 绑定单击事件（用于编辑表头行）
        self.files_tree.bind('<ButtonRelease-1>', self.on_file_click)
        
        # 关键词管理 - 增加高度和宽度，改进字体
        keywords_frame = ttk.LabelFrame(main_frame, text="关键词管理", padding="12")
        keywords_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(4, 8), pady=8)  # 改为column=1，调整padding
        
        ttk.Label(keywords_frame, text="关键词列表 (用逗号分隔):").pack(side=tk.TOP, anchor=tk.W, pady=(0, 8))
        # 创建包含Text和滚动条的Frame
        keywords_text_frame = ttk.Frame(keywords_frame)
        keywords_text_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=(0, 8))
        
        # 使用Text组件替代Entry，支持多行和自动换行，增加高度和字体
        self.keywords_text = tk.Text(keywords_text_frame, width=90, height=6, wrap=tk.WORD, font=('Consolas', 9))
        self.keywords_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 添加垂直滚动条
        keywords_scrollbar = ttk.Scrollbar(keywords_text_frame, orient=tk.VERTICAL, command=self.keywords_text.yview)
        keywords_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.keywords_text.configure(yscrollcommand=keywords_scrollbar.set)
        
        ttk.Button(keywords_frame, text="保存关键词", command=self.save_keywords, width=12).pack(side=tk.TOP)
        
        # 图表设置 - 调整布局和间距
        chart_settings_frame = ttk.LabelFrame(main_frame, text="图表设置", padding="12")
        chart_settings_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), padx=8, pady=8)
        
        self.current_file_var = tk.StringVar(value="未选择文件")
        ttk.Label(chart_settings_frame, text="当前文件:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10), pady=(0, 8))
        ttk.Label(chart_settings_frame, textvariable=self.current_file_var, foreground="blue", font=('Arial', 10, 'bold')).grid(row=0, column=1, sticky=tk.W, columnspan=2, pady=(0, 8))
        
        ttk.Label(chart_settings_frame, text="X轴:").grid(row=1, column=0, sticky=tk.W, pady=(0, 6))
        self.x_header_var = tk.StringVar()
        self.x_combo = ttk.Combobox(chart_settings_frame, textvariable=self.x_header_var, width=25)
        self.x_combo.grid(row=1, column=1, sticky=tk.W, pady=(0, 6))
        # 添加X轴变化事件绑定
        self.x_combo.bind('<<ComboboxSelected>>', self.on_chart_setting_changed)
        
        ttk.Label(chart_settings_frame, text="Y轴:").grid(row=2, column=0, sticky=tk.W, pady=(0, 6))
        # Y轴选择按钮 - 增加宽度
        self.y_select_button = ttk.Button(chart_settings_frame, text="选择Y轴字段", command=self.open_y_field_selector, width=15)
        self.y_select_button.grid(row=2, column=1, sticky=tk.W, pady=(0, 6))
        
        # 添加自动获取汇总行TOP5的配置区域
        auto_config_frame = ttk.Frame(chart_settings_frame)
        auto_config_frame.grid(row=2, column=2, sticky=tk.W, padx=(15, 0), pady=(0, 6))
        ttk.Label(auto_config_frame, text="起始列:").pack(side=tk.LEFT)
        self.summary_start_col_var = tk.StringVar(value="1")
        self.summary_start_col_entry = ttk.Entry(auto_config_frame, textvariable=self.summary_start_col_var, width=6)
        self.summary_start_col_entry.pack(side=tk.LEFT, padx=(6, 8))
        self.auto_summary_top5_btn = ttk.Button(auto_config_frame, text="汇总行TOP5", 
                                               command=self.auto_select_summary_top5_configurable, width=12)
        self.auto_summary_top5_btn.pack(side=tk.LEFT, padx=(0, 8))
        
        # Y轴选择列表 - 改进显示，增加wraplength
        y_axis_frame = ttk.Frame(chart_settings_frame)
        y_axis_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), padx=5, pady=(0, 8))
        ttk.Label(y_axis_frame, text="已选择Y轴:").pack(side=tk.LEFT)
        ttk.Label(y_axis_frame, textvariable=self.y_selected_var, foreground="blue", wraplength=700, justify=tk.LEFT, font=('Arial', 9)).pack(side=tk.LEFT, padx=(8, 0))
        
        ttk.Label(chart_settings_frame, text="系列:").grid(row=4, column=0, sticky=tk.W, pady=(0, 6))
        self.series_header_var = tk.StringVar()
        self.series_combo = ttk.Combobox(chart_settings_frame, textvariable=self.series_header_var, width=25)
        self.series_combo.grid(row=4, column=1, sticky=tk.W, pady=(0, 6))
        # 添加系列变化事件绑定
        self.series_combo.bind('<<ComboboxSelected>>', self.on_chart_setting_changed)
        
        # 添加图表标题输入
        ttk.Label(chart_settings_frame, text="图表标题:").grid(row=5, column=0, sticky=tk.W, pady=(0, 8))
        self.chart_title_var = tk.StringVar()
        self.chart_title_entry = ttk.Entry(chart_settings_frame, textvariable=self.chart_title_var, width=50)
        self.chart_title_entry.grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=(0, 8), pady=(0, 8))
        # 添加标题变化事件绑定
        self.chart_title_var.trace('w', lambda *args: self.on_chart_setting_changed())
        
        # 图表配置管理按钮（调整行号）
        config_button_frame = ttk.Frame(chart_settings_frame)
        config_button_frame.grid(row=6, column=0, columnspan=3, pady=(0, 12))
        ttk.Button(config_button_frame, text="添加图表配置", command=self.add_chart_config, width=14).grid(row=0, column=0, padx=8)
        ttk.Button(config_button_frame, text="应用当前配置", command=self.apply_current_config, width=14).grid(row=0, column=1, padx=8)
        
        # 图表配置列表 - 使用Treeview替代Listbox以支持按钮，显著增加高度
        ttk.Label(chart_settings_frame, text="当前文件的图表配置:").grid(row=7, column=0, sticky=tk.W, pady=(8, 6))
        
        # 创建包含滚动条的Frame
        config_tree_frame = ttk.Frame(chart_settings_frame)
        config_tree_frame.grid(row=8, column=0, columnspan=3, pady=(0, 8), sticky=(tk.W, tk.E, tk.N, tk.S))
        chart_settings_frame.rowconfigure(8, weight=3)  # 让配置区域占据图表设置框架的大部分空间
        chart_settings_frame.columnconfigure(0, weight=1)
        chart_settings_frame.columnconfigure(1, weight=1)
        chart_settings_frame.columnconfigure(2, weight=1)
        
        # 创建Treeview和滚动条 - 显著增加高度
        self.config_tree = ttk.Treeview(config_tree_frame, columns=("config", "actions"), show="headings", height=15)
        self.config_tree.heading("config", text="图表配置")
        self.config_tree.heading("actions", text="操作")
        self.config_tree.column("config", width=850, minwidth=650)
        self.config_tree.column("actions", width=130, anchor="center", minwidth=110)
        
        # 垂直滚动条
        v_scrollbar = ttk.Scrollbar(config_tree_frame, orient="vertical", command=self.config_tree.yview)
        self.config_tree.configure(yscrollcommand=v_scrollbar.set)
        
        # 横向滚动条
        h_scrollbar = ttk.Scrollbar(config_tree_frame, orient="horizontal", command=self.config_tree.xview)
        self.config_tree.configure(xscrollcommand=h_scrollbar.set)
        
        # 布局：Treeview占据主要空间，滚动条在右侧和底部
        self.config_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # 配置网格权重
        config_tree_frame.rowconfigure(0, weight=1)
        config_tree_frame.columnconfigure(0, weight=1)
        
        self.config_tree.bind('<ButtonRelease-1>', self.on_tree_click)
        
        # 主操作区域 - 恢复开始处理按钮
        main_button_frame = ttk.Frame(main_frame)
        main_button_frame.grid(row=3, column=0, columnspan=3, pady=12)
        ttk.Button(main_button_frame, text="开始处理", command=self.start_processing, width=12).grid(row=0, column=0, padx=8)

        # 进度条 - 增加长度和改进显示
        self.progress_var = tk.StringVar()
        progress_label = ttk.Label(main_frame, textvariable=self.progress_var, font=('Arial', 9))
        progress_label.grid(row=4, column=0, columnspan=3, sticky=tk.W, pady=(8, 4))
        self.progress_bar = ttk.Progressbar(main_frame, length=800, mode='determinate')
        self.progress_bar.grid(row=5, column=0, columnspan=3, pady=(0, 8), sticky=(tk.W, tk.E))
        
        # 配置网格权重 - 使用明显的3:1比例
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=3)  # 文件列表区域占3/4宽度
        main_frame.columnconfigure(1, weight=1)  # 关键词区域占1/4宽度
        main_frame.columnconfigure(2, weight=0)  # 第三列不扩展
        main_frame.rowconfigure(0, weight=0)
        main_frame.rowconfigure(1, weight=0)
        main_frame.rowconfigure(2, weight=8)
        main_frame.rowconfigure(3, weight=0)
        main_frame.rowconfigure(4, weight=0)
        main_frame.rowconfigure(5, weight=0)
        
    def load_keywords_to_ui(self):
        """加载关键词到UI"""
        # 这里可以添加加载关键词的逻辑
        pass
    
    def load_chart_configurations(self):
        """加载持久化配置"""
        if os.path.exists(self.config_file):
            with open(self.config_file, "r") as f:
                self.chart_settings = json.load(f)
                self.update_files_tree()
    
    def save_chart_configurations(self):
        """保存持久化配置"""
        with open(self.config_file, "w") as f:
            json.dump(self.chart_settings, f)
    
    def browse_input_folder(self):
        """浏览输入文件夹"""
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.input_folder_var.set(folder_path)
    
    def find_files(self):
        """查找文件"""
        folder_path = self.input_folder_var.get()
        if not folder_path:
            messagebox.showwarning("警告", "请先选择输入文件夹")
            return
        
        self.matching_files = self.processor.find_files(folder_path)
        self.update_files_tree()
    
    def update_files_tree(self):
        """更新文件列表"""
        self.files_tree.delete(*self.files_tree.get_children())
        for file_path in self.matching_files:
            header_row = self.header_rows.get(file_path, "")
            chart_setting = self.chart_settings.get(file_path, "")
            self.files_tree.insert("", "end", values=(file_path, header_row, chart_setting))
    
    def edit_header_row(self, event):
        """编辑表头行"""
        selected_item = self.files_tree.selection()
        if not selected_item:
            return
        
        file_path = self.files_tree.item(selected_item[0], "values")[0]
        header_row = self.header_rows.get(file_path, "")
        new_header_row = simpledialog.askstring("编辑表头行", "请输入表头行:", initialvalue=header_row)
        if new_header_row is not None:
            self.header_rows[file_path] = new_header_row
            self.files_tree.item(selected_item[0], values=(file_path, new_header_row, self.chart_settings.get(file_path, "")))
    
    def select_y_fields(self):
        """选择Y轴字段"""
        selected_item = self.files_tree.selection()
        if not selected_item:
            return
        
        file_path = self.files_tree.item(selected_item[0], "values")[0]
        header_row = self.header_rows.get(file_path, "")
        if not header_row:
            messagebox.showwarning("警告", "请先设置表头行")
            return
        
        try:
            header_row = int(header_row)
            df = pd.read_csv(file_path, header=header_row)
            columns = list(df.columns)
            selected_fields = simpledialog.askmultiplechoice("选择Y轴字段", "请选择Y轴字段:", columns)
            if selected_fields:
                self.selected_y_fields = selected_fields
                self.y_selected_var.set(", ".join(selected_fields))
        except ValueError:
            messagebox.showerror("错误", "表头行必须是整数")
    
    def add_chart_setting(self):
        """添加图表设置"""
        selected_item = self.files_tree.selection()
        if not selected_item:
            return
        
        file_path = self.files_tree.item(selected_item[0], "values")[0]
        chart_type = self.chart_type_var.get()
        x_field = self.x_field_var.get()
        y_field = self.y_field_var.get()
        color = self.color_var.get()
        label = self.label_var.get()
        
        if not x_field or not y_field:
            messagebox.showwarning("警告", "请填写X轴和Y轴字段")
            return
        
        chart_setting = {
            "chart_type": chart_type,
            "x_field": x_field,
            "y_field": y_field,
            "color": color,
            "label": label
        }
        
        self.chart_settings[file_path] = chart_setting
        self.files_tree.item(selected_item[0], values=(file_path, self.header_rows.get(file_path, ""), str(chart_setting)))
    
    def process_data(self):
        """处理数据"""
        if not self.matching_files:
            messagebox.showwarning("警告", "请先查找文件")
            return
        
        # 这里应该调用实际的数据处理逻辑，而不是重建UI
        # 由于原代码中process_data被错误地用来重建UI，我们将其清空或实现真正的处理逻辑
        # 假设start_processing是真正的入口，或者这里只是触发某些状态更新
        messagebox.showinfo("提示", "数据处理功能需在start_processing中实现或此处添加具体逻辑。当前仅做UI清理。")

    def load_keywords_to_ui(self):
        """从文件加载关键词到UI"""
        try:
            with open("keywords.txt", "r", encoding="utf-8") as file:
                keywords = file.read().strip()
                self.keywords_text.delete(1.0, tk.END)
                self.keywords_text.insert(tk.END, keywords)
        except FileNotFoundError:
            pass
        
    def save_keywords(self):
        """保存关键词"""
        # 从Text组件获取内容
        keywords_text = self.keywords_text.get("1.0", tk.END).strip()
        # 按逗号分割关键词
        keywords = [k.strip() for k in keywords_text.split(",") if k.strip()]
        # 调用DataProcessor的save_keywords方法保存到config.json
        self.processor.save_keywords(keywords)
        messagebox.showinfo("成功", "关键词已保存")
        
    def browse_input_folder(self):
        """浏览并选择输入文件夹"""
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.input_folder_var.set(folder_path)
        
    def find_files(self):
        """查找文件"""
        folder_path = self.input_folder_var.get()
        if not folder_path:
            messagebox.showwarning("警告", "请先选择输入文件夹。")
            return
        
        keywords = self.keywords_text.get(1.0, tk.END).strip().split(",")
        keywords = [keyword.strip() for keyword in keywords if keyword.strip()]
        
        if not keywords:
            messagebox.showwarning("警告", "请先输入关键词。")
            return
        
        self.matching_files = self.processor.find_files(folder_path, keywords)
        self.update_files_tree()
        
    def update_files_tree(self):
        """更新文件列表"""
        self.files_tree.delete(*self.files_tree.get_children())
        for file_path in self.matching_files:
            self.files_tree.insert("", tk.END, values=(file_path, "", "", ""))
        
    def on_file_double_click(self, event):
        """双击文件时预览"""
        selected_item = self.files_tree.selection()
        if selected_item:
            file_path = self.files_tree.item(selected_item[0], "values")[0]
            self.processor.preview_file(file_path)
        
    def on_file_click(self, event):
        """单击文件时编辑表头行"""
        selected_item = self.files_tree.selection()
        if selected_item:
            file_path = self.files_tree.item(selected_item[0], "values")[0]
            header_row = self.header_rows.get(file_path, "")
            header_row_entry = tk.simpledialog.askstring("编辑表头行", "请输入表头行号（从1开始）:", initialvalue=header_row)
            if header_row_entry is not None:
                try:
                    header_row = int(header_row_entry)
                    if header_row < 1:
                        raise ValueError
                    self.header_rows[file_path] = header_row
                    self.files_tree.item(selected_item[0], values=(file_path, header_row, "", ""))
                except ValueError:
                    messagebox.showwarning("无效输入", "请输入有效的正整数作为表头行号。")
        
    def open_y_field_selector(self):
        """打开Y轴字段选择器"""
        selected_item = self.files_tree.selection()
        if selected_item:
            file_path = self.files_tree.item(selected_item[0], "values")[0]
            header_row = self.header_rows.get(file_path, 1)
            self.processor.preview_file(file_path, header_row)
            y_fields = self.processor.get_y_fields(file_path, header_row)
            if y_fields:
                selected_y_fields = tk.simpledialog.askmultiplechoice("选择Y轴字段", "请选择Y轴字段:", y_fields)
                if selected_y_fields:
                    self.selected_y_fields = selected_y_fields
                    self.y_selected_var.set(", ".join(selected_y_fields))
            else:
                messagebox.showwarning("警告", "无法获取Y轴字段。请检查文件和表头行设置。")
        
    def auto_select_summary_top5_configurable(self):
        """自动选择汇总行TOP5（可配置起始列）"""
        selected_item = self.files_tree.selection()
        if selected_item:
            file_path = self.files_tree.item(selected_item[0], "values")[0]
            header_row = self.header_rows.get(file_path, 1)
            start_col = self.summary_start_col_var.get()
            try:
                start_col = int(start_col)
                if start_col < 1:
                    raise ValueError
                self.processor.preview_file(file_path, header_row)
                summary_row = self.processor.auto_select_summary_top5(file_path, header_row, start_col)
                if summary_row is not None:
                    self.files_tree.item(selected_item[0], values=(file_path, header_row, "", summary_row))
                else:
                    messagebox.showwarning("警告", "无法自动选择汇总行。请检查文件和表头行设置。")
            except ValueError:
                messagebox.showwarning("无效输入", "请输入有效的正整数作为起始列号。")
        
    def on_chart_setting_changed(self, event=None):
        """图表设置发生变化时"""
        selected_item = self.files_tree.selection()
        if selected_item:
            file_path = self.files_tree.item(selected_item[0], "values")[0]
            header_row = self.header_rows.get(file_path, 1)
            x_header = self.x_header_var.get()
            y_headers = self.selected_y_fields
            series_header = self.series_header_var.get()
            chart_title = self.chart_title_var.get()
            config = {
                "x_header": x_header,
                "y_headers": y_headers,
                "series_header": series_header,
                "chart_title": chart_title
            }
            self.chart_settings[file_path] = config
            self.update_config_tree(file_path)
        
    def update_config_tree(self, file_path):
        """更新图表配置列表"""
        self.config_tree.delete(*self.config_tree.get_children())
        config = self.chart_settings.get(file_path, {})
        if config:
            config_str = json.dumps(config, ensure_ascii=False, indent=4)
            self.config_tree.insert("", tk.END, values=(config_str, "删除"))
        
    def on_tree_click(self, event):
        """点击图表配置列表时"""
        selected_item = self.config_tree.selection()
        if selected_item:
            action = self.config_tree.item(selected_item[0], "values")[1]
            if action == "删除":
                self.chart_settings.pop(self.current_file_var.get(), None)
                self.config_tree.delete(*self.config_tree.get_children())
        
    def add_chart_config(self):
        """添加图表配置"""
        selected_item = self.files_tree.selection()
        if selected_item:
            file_path = self.files_tree.item(selected_item[0], "values")[0]
            config = self.chart_settings.get(file_path, {})
            if config:
                self.config_tree.insert("", tk.END, values=(json.dumps(config, ensure_ascii=False, indent=4), "删除"))
        
    def apply_current_config(self):
        """应用当前配置"""
        selected_item = self.files_tree.selection()
        if selected_item:
            file_path = self.files_tree.item(selected_item[0], "values")[0]
            config = self.chart_settings.get(file_path, {})
            if config:
                self.processor.apply_config(file_path, config)
                messagebox.showinfo("应用成功", "图表配置已应用。")
            else:
                messagebox.showwarning("警告", "请先设置图表配置。")
        
    def load_chart_configurations(self):
        """加载持久化配置"""
        try:
            with open(self.config_file, "r", encoding="utf-8") as file:
                self.chart_settings = json.load(file)
        except FileNotFoundError:
            pass
        
    def browse_input_folder(self):
        """浏览选择输入文件夹"""
        folder = filedialog.askdirectory()
        if folder:
            self.input_folder_var.set(folder)
            
    def load_keywords_to_ui(self):
        """加载关键词到UI"""
        keywords_str = ",".join(self.processor.keywords)
        # 清空Text组件并插入关键词
        self.keywords_text.delete("1.0", tk.END)
        self.keywords_text.insert("1.0", keywords_str)
        
    def save_keywords(self):
        """保存关键词"""
        # 从Text组件获取内容
        keywords_text = self.keywords_text.get("1.0", tk.END).strip()
        # 按逗号分割关键词
        keywords = [k.strip() for k in keywords_text.split(",") if k.strip()]
        # 调用DataProcessor的save_keywords方法保存到config.json
        self.processor.save_keywords(keywords)
        messagebox.showinfo("成功", "关键词已保存")
    
    def start_processing(self):
        """开始处理数据"""
        if not self.matching_files:
            messagebox.showwarning("警告", "请先查找文件")
            return
            
        # 这里调用实际的处理逻辑
        # 由于DataProcessor的具体实现未提供，这里仅做示例
        self.progress_var.set("开始处理...")
        self.progress_bar['value'] = 0
        self.root.update_idletasks()
            
        # 模拟处理过程
        total_files = len(self.matching_files)
        for i, file_path in enumerate(self.matching_files):
            # 实际处理逻辑应在此处调用
            # self.processor.process(file_path, ...)
            progress = int((i + 1) / total_files * 100)
            self.progress_bar['value'] = progress
            self.progress_var.set(f"正在处理: {os.path.basename(file_path)} ({progress}%)")
            self.root.update_idletasks()
                
        self.progress_var.set("处理完成")
        messagebox.showinfo("完成", "所有文件处理完毕")
    
    def preview_headers(self):
        """预览表头"""
        selected_item = self.files_tree.selection()
        if not selected_item:
            messagebox.showwarning("警告", "请先选择一个文件")
            return
            
        # 按逗号分割关键词
        keywords = [k.strip() for k in keywords_text.split(",") if k.strip()]
        self.processor.save_keywords(keywords)
        messagebox.showinfo("成功", "关键词已保存")
        
    def find_files(self):
        """查找匹配的文件"""
        input_folder = self.input_folder_var.get()
        if not input_folder or not os.path.exists(input_folder):
            messagebox.showerror("错误", "请选择有效的输入文件夹")
            return
            
        self.matching_files = self.processor.find_matching_files(input_folder)
        # 清空Treeview
        for item in self.files_tree.get_children():
            self.files_tree.delete(item)
            
        for filename in self.matching_files.keys():
            # 从持久化配置加载表头行，如果没有则使用自动检测（-1）
            if filename in self.header_row_settings:
                self.header_rows[filename] = self.header_row_settings[filename]
                header_display = str(self.header_rows[filename] + 1)
            else:
                # 初始化表头行为自动检测（-1表示未设置，使用自动检测）
                self.header_rows[filename] = -1
                header_display = "自动"
                
            # 从持久化配置加载有效列号，如果没有则使用默认值（空字符串表示所有列都有效）
            if filename in self.valid_columns_settings:
                valid_columns_display = self.valid_columns_settings[filename]
            else:
                valid_columns_display = ""
                
            # 从持久化配置加载汇总行移除设置，如果没有则使用默认值（True表示移除汇总行）
            if filename in self.remove_summary_settings:
                remove_summary_display = "是" if self.remove_summary_settings[filename] else "否"
            else:
                remove_summary_display = "是"
                
            # 插入到Treeview
            self.files_tree.insert("", tk.END, values=(filename, header_display, valid_columns_display, remove_summary_display))
            
        messagebox.showinfo("完成", f"已找到 {len(self.matching_files)} 个匹配的文件")
        
    def auto_detect_headers(self):
        """自动检测表头行"""
        if not self.matching_files:
            messagebox.showwarning("警告", "请先查找文件")
            return
            
        selected_items = self.files_tree.selection()
        if not selected_items:
            # 如果没有选择文件，则对所有文件进行检测
            files_to_check = list(self.matching_files.keys())
        else:
            # 从选中的项目中提取文件名
            files_to_check = []
            for item in selected_items:
                filename = self.files_tree.item(item, "values")[0]
                files_to_check.append(filename)
            
        for filename in files_to_check:
            filepath = self.matching_files[filename]
            header_row = self.processor.detect_header_row(filepath)
            self.header_rows[filename] = header_row
            
        # 更新Treeview显示，包含新的表头行信息
        for item in self.files_tree.get_children():
            filename = self.files_tree.item(item, "values")[0]
            if filename in self.header_rows:
                header_display = str(self.header_rows[filename] + 1)
                
                # 获取现有的有效列号和汇总行设置
                current_values = list(self.files_tree.item(item, "values"))
                valid_columns_display = current_values[2] if len(current_values) > 2 else ""
                remove_summary_display = current_values[3] if len(current_values) > 3 else "是"
                
                self.files_tree.item(item, values=(filename, header_display, valid_columns_display, remove_summary_display))
            
        messagebox.showinfo("完成", f"已自动检测 {len(files_to_check)} 个文件的表头行")
        
    def apply_header_setting(self):
        """应用手动设置的表头行"""
        try:
            header_row = int(self.header_row_var.get())
            selected_indices = self.files_listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("警告", "请选择要设置的文件")
                return
                
            for i in selected_indices:
                display_text = self.files_listbox.get(i)
                filename = display_text.split(" - 表头行:")[0]
                self.header_rows[filename] = header_row
                
            # 更新文件列表显示
            self.files_listbox.delete(0, tk.END)
            for filename in self.matching_files.keys():
                self.files_listbox.insert(tk.END, f"{filename} - 表头行: {self.header_rows[filename] + 1}")
                
            messagebox.showinfo("成功", "表头行设置已应用")
        except ValueError:
            messagebox.showerror("错误", "请输入有效的行号")
            
    def on_file_double_click(self, event):
        """双击文件时自动预览表头"""
        # 获取选中的项目
        item = self.files_tree.focus()
        if not item:
            return
            
        # 预览表头
        self.preview_headers()
    
    def on_file_click(self, event):
        """处理文件列表单击事件 - 编辑表头行、有效列号或汇总行移除设置"""
        # 获取点击的列
        region = self.files_tree.identify("region", event.x, event.y)
        if region != "cell":
            return
            
        column = self.files_tree.identify_column(event.x)
        if column not in ["#2", "#3", "#4"]:  # 只有表头行列(#2)、有效列号列(#3)和汇总行列(#4)可以编辑
            return
            
        # 获取选中的项目
        item = self.files_tree.focus()
        if not item:
            return
            
        filename = self.files_tree.item(item, "values")[0]
        
        if column == "#2":  # 编辑表头行
            self.edit_header_row(filename, item)
        elif column == "#3":  # 编辑有效列号
            self.edit_valid_columns(filename, item)
        elif column == "#4":  # 编辑汇总行移除设置
            self.edit_remove_summary(filename, item)
    
    def edit_header_row(self, filename, item):
        """编辑表头行"""
        # 创建编辑对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("设置表头行")
        dialog.geometry("300x180")  # 增加高度从120到180，确保按钮可见
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text=f"为文件 '{filename}' 设置表头行:").pack(pady=10)
        
        entry_var = tk.StringVar()
        current_value = self.header_rows.get(filename, -1)
        if current_value == -1:
            entry_var.set("")
        else:
            entry_var.set(str(current_value + 1))  # 转换为1-based显示
            
        entry = ttk.Entry(dialog, textvariable=entry_var, width=10)
        entry.pack(pady=5)
        ttk.Label(dialog, text="留空表示自动检测").pack(pady=2)
        
        def save_header_row():
            try:
                value = entry_var.get().strip()
                if value == "":
                    # 自动检测
                    self.header_rows[filename] = -1
                    header_display = "自动"
                    # 从持久化配置中移除
                    if filename in self.header_row_settings:
                        del self.header_row_settings[filename]
                else:
                    row_num = int(value)
                    if row_num < 1:
                        raise ValueError("表头行必须大于0")
                    self.header_rows[filename] = row_num - 1  # 转换为0-based存储
                    header_display = str(row_num)
                    # 保存到持久化配置
                    self.header_row_settings[filename] = self.header_rows[filename]
                    
                # 更新Treeview显示
                current_values = list(self.files_tree.item(item, "values"))
                current_values[1] = header_display
                self.files_tree.item(item, values=current_values)
                # 保存配置
                self.save_chart_configurations()
                dialog.destroy()
                
            except ValueError as e:
                messagebox.showerror("错误", f"无效的表头行: {e}")
                
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)
        ttk.Button(button_frame, text="确定", command=save_header_row).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        entry.bind('<Return>', lambda e: save_header_row())
        entry.focus_set()
        
    def edit_valid_columns(self, filename, item):
        """编辑有效列号"""
        # 创建编辑对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("设置有效列号")
        dialog.geometry("400x200")  # 增加高度从150到200，确保按钮可见
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text=f"为文件 '{filename}' 设置有效列号:").pack(pady=10)
        ttk.Label(dialog, text="格式: 1-5,8,10-15 (表示列1到5, 列8, 列10到15)").pack(pady=2)
        ttk.Label(dialog, text="留空表示所有列都有效").pack(pady=2)
        
        entry_var = tk.StringVar()
        current_value = self.valid_columns_settings.get(filename, "")
        entry_var.set(current_value)
            
        entry = ttk.Entry(dialog, textvariable=entry_var, width=40)
        entry.pack(pady=5)
        
        def save_valid_columns():
            try:
                value = entry_var.get().strip()
                if value == "":
                    # 所有列都有效
                    valid_columns_display = ""
                    # 从持久化配置中移除
                    if filename in self.valid_columns_settings:
                        del self.valid_columns_settings[filename]
                else:
                    # 验证格式（简单的验证）
                    valid_chars = set("0123456789,- ")
                    if not all(c in valid_chars for c in value):
                        raise ValueError("有效列号格式无效，请使用数字、逗号和连字符")
                    valid_columns_display = value
                    # 保存到持久化配置
                    self.valid_columns_settings[filename] = value
                    
                # 更新Treeview显示
                current_values = list(self.files_tree.item(item, "values"))
                # 确保current_values至少有3个元素
                while len(current_values) < 3:
                    current_values.append("")
                current_values[2] = valid_columns_display
                
                # 确保有第4个元素（汇总行设置）
                if len(current_values) < 4:
                    current_values.append("是")
                    
                self.files_tree.item(item, values=current_values)
                # 保存配置
                self.save_chart_configurations()
                dialog.destroy()
                
            except ValueError as e:
                messagebox.showerror("错误", f"无效的有效列号: {e}")
                
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)
        ttk.Button(button_frame, text="确定", command=save_valid_columns).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        entry.bind('<Return>', lambda e: save_valid_columns())
        entry.focus_set()
        
    def edit_remove_summary(self, filename, item):
        """编辑是否移除汇总行设置"""
        # 创建编辑对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("设置汇总行移除")
        dialog.geometry("350x180")  # 增加高度从120到180，确保按钮可见
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text=f"为文件 '{filename}' 设置汇总行移除:").pack(pady=10)
        ttk.Label(dialog, text="选择是否在生成图表时移除包含'Total'的汇总行").pack(pady=2)
        
        # 获取当前值
        current_value = self.remove_summary_settings.get(filename, True)
        var = tk.BooleanVar(value=current_value)
        
        # 创建单选按钮
        radio_frame = ttk.Frame(dialog)
        radio_frame.pack(pady=5)
        ttk.Radiobutton(radio_frame, text="是（移除汇总行）", variable=var, value=True).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(radio_frame, text="否（保留所有数据）", variable=var, value=False).pack(side=tk.LEFT, padx=5)
        
        def save_remove_summary():
            try:
                value = var.get()
                # 保存到持久化配置
                if value:
                    self.remove_summary_settings[filename] = True
                    remove_summary_display = "是"
                else:
                    self.remove_summary_settings[filename] = False
                    remove_summary_display = "否"
                    
                # 更新Treeview显示
                current_values = list(self.files_tree.item(item, "values"))
                current_values[3] = remove_summary_display
                self.files_tree.item(item, values=current_values)
                # 保存配置
                self.save_chart_configurations()
                dialog.destroy()
                
            except Exception as e:
                messagebox.showerror("错误", f"保存设置失败: {e}")
                
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)
        ttk.Button(button_frame, text="确定", command=save_remove_summary).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        dialog.focus_set()
        
    def load_file_chart_settings(self, filename):
        """加载指定文件的图表设置"""
        if filename not in self.matching_files:
            return
            
        filepath = self.matching_files[filename]
        header_row = self.header_rows.get(filename, 0)
        
        try:
            df = pd.read_excel(filepath, header=header_row, nrows=0)
            headers = list(df.columns)
            
            # 更新当前文件显示
            self.current_file_var.set(filename)
            
            # 更新图表设置的下拉框和列表框
            self.x_combo['values'] = headers
            self.series_combo['values'] = headers
            
            # 加载保存的图表设置（如果存在）- 只加载第一个设置作为默认
            if filename in self.chart_settings and len(self.chart_settings[filename]) > 0:
                saved_settings = self.chart_settings[filename][0]  # 使用第一个设置
                # 设置X轴
                if saved_settings.get('x_axis') in headers:
                    self.x_header_var.set(saved_settings['x_axis'])
                else:
                    self.x_header_var.set("")
                
                # 设置系列
                if saved_settings.get('series') in headers:
                    self.series_header_var.set(saved_settings['series'])
                else:
                    self.series_header_var.set("")
                
                # 设置Y轴多选
                y_saved = saved_settings.get('y_axes', [])
                valid_y_values = [y for y in y_saved if y in headers]
                if valid_y_values:
                    # 更新Y轴显示
                    self.selected_y_fields = valid_y_values
                    y_display = ', '.join(valid_y_values[:3]) + ('...' if len(valid_y_values) > 3 else '')
                    self.y_selected_var.set(f"已选择Y轴: {y_display}")
            
            else:
                # 没有保存的设置，提供智能默认选择
                self.x_header_var.set("")
                self.series_header_var.set("")
                # 清除Y轴选择
                self.selected_y_fields = []
                self.y_selected_var.set("未选择Y轴值")
                
                # 智能默认选择逻辑
                if headers:
                    # X 轴默认选择第一个合适的字段（通常是时间或类别字段）
                    time_like_fields = ['日期', '时间', '月份', '年份', 'day', 'date', 'month', 'year', 'Time']
                    category_like_fields = ['类别', '分类', '类型', 'category', 'type', 'Site/Cluster']
                    
                    x_default = None
                    # 优先选择时间相关字段
                    for field in time_like_fields:
                        if field in headers:
                            x_default = field
                            break
                    # 如果没有时间字段，选择类别相关字段
                    if x_default is None:
                        for field in category_like_fields:
                            if field in headers:
                                x_default = field
                                break
                    # 如果还没有，选择第一个字段
                    if x_default is None and headers:
                        x_default = headers[0]
                    
                    if x_default:
                        self.x_header_var.set(x_default)
                    
                    # Y轴默认选择数值相关字段（跳过X轴和明显非数值字段）
                    numeric_candidates = []
                    non_numeric_indicators = ['日期', '时间', '月份', '年份', '类别', '分类', '类型', '地区', '产品', 'name', 'id', 'Time', 'Site/Cluster']
                    
                    for header in headers:
                        if (header != x_default and 
                            not any(indicator in str(header) for indicator in non_numeric_indicators)):
                            numeric_candidates.append(header)
                    
                    # 如果找到数值字段，选择前1-2个
                    if numeric_candidates:
                        select_count = min(2, len(numeric_candidates))
                        self.selected_y_fields = numeric_candidates[:select_count]
                    # 如果没有找到数值字段，选择除X轴外的前1-2个字段
                    elif len(headers) > 1:
                        selected_count = 0
                        temp_y_fields = []
                        for header in headers:
                            if header != x_default and selected_count < 2:
                                temp_y_fields.append(header)
                                selected_count += 1
                        self.selected_y_fields = temp_y_fields
                    # 如果只有一个字段且就是X轴，则无法选择Y轴（这种情况很少见）
                    # 但为了安全，如果没有任何Y轴选择，强制选择第一个非X轴字段（如果存在）
                    if not self.selected_y_fields and len(headers) > 1:
                        for header in headers:
                            if header != x_default:
                                self.selected_y_fields = [header]
                                break
                    
                    # 更新Y轴显示
                    if self.selected_y_fields:
                        y_display = ', '.join(self.selected_y_fields[:3]) + ('...' if len(self.selected_y_fields) > 3 else '')
                        self.y_selected_var.set(f"已选择Y轴: {y_display}")
            
            # 更新配置树
            self.update_config_tree()
            
        except Exception as e:
            messagebox.showerror("错误", f"读取文件失败：{e}")
            
    def on_chart_setting_changed(self, event=None):
        """图表设置变化时的处理（不再自动保存）"""
        # 根据用户需求，修改X/Y轴或系列值时不自动保存配置
        # 只在显式添加或删除配置时才保存
        pass
        
    def preview_headers(self):
        """预览表头"""
        # 获取选中的项目
        selected_items = self.files_tree.selection()
        if not selected_items:
            messagebox.showwarning("警告", "请选择文件")
            return
            
        item = selected_items[0]
        filename = self.files_tree.item(item, "values")[0]
        filepath = self.matching_files[filename]
        
        # 获取用户指定的表头行（-1表示自动检测）
        user_header_row = self.header_rows.get(filename, -1)
            
        if user_header_row >= 0:
            # 使用用户指定的表头行
            header_row = user_header_row
        else:
            # 使用自动检测的表头行
            header_row = self.processor.detect_header_row(filepath)
            # 更新header_rows字典和显示
            self.header_rows[filename] = header_row
            self.files_tree.item(item, values=(filename, str(header_row + 1)))
        
        try:
            df = pd.read_excel(filepath, header=header_row, nrows=0)
            headers = list(df.columns)
            
            # 更新当前文件显示
            self.current_file_var.set(filename)
            
            # 更新图表设置的下拉框和列表框
            self.x_combo['values'] = headers
            self.series_combo['values'] = headers
            
            # 加载保存的图表设置（如果存在）- 只加载第一个设置作为默认
            if filename in self.chart_settings and len(self.chart_settings[filename]) > 0:
                saved_settings = self.chart_settings[filename][0]  # 使用第一个设置
                # 设置X轴
                if saved_settings.get('x_axis') in headers:
                    self.x_header_var.set(saved_settings['x_axis'])
                else:
                    self.x_header_var.set("")
                
                # 设置系列
                if saved_settings.get('series') in headers:
                    self.series_header_var.set(saved_settings['series'])
                else:
                    self.series_header_var.set("")
                
                # 设置Y轴多选
                y_saved = saved_settings.get('y_axes', [])
                valid_y_values = [y for y in y_saved if y in headers]
                if valid_y_values:
                    # 更新Y轴显示
                    self.selected_y_fields = valid_y_values
                    y_display = ', '.join(valid_y_values[:3]) + ('...' if len(valid_y_values) > 3 else '')
                    self.y_selected_var.set(f"已选择Y轴: {y_display}")
                
            else:
                # 没有保存的设置，提供智能默认选择
                self.x_header_var.set("")
                self.series_header_var.set("")
                # 清除Y轴选择
                self.selected_y_fields = []
                self.y_selected_var.set("未选择Y轴值")
                
                # 智能默认选择逻辑
                if headers:
                    # X轴默认选择第一个合适的字段（通常是时间或类别字段）
                    time_like_fields = ['日期', '时间', '月份', '年份', 'day', 'date', 'month', 'year', 'Time']
                    category_like_fields = ['类别', '分类', '类型', 'category', 'type', 'Site/Cluster']
                    
                    x_default = None
                    # 优先选择时间相关字段
                    for field in time_like_fields:
                        if field in headers:
                            x_default = field
                            break
                    # 如果没有时间字段，选择类别相关字段
                    if x_default is None:
                        for field in category_like_fields:
                            if field in headers:
                                x_default = field
                                break
                    # 如果还没有，选择第一个字段
                    if x_default is None and headers:
                        x_default = headers[0]
                    
                    if x_default:
                        self.x_header_var.set(x_default)
                    
                    # Y轴默认选择数值相关字段（跳过X轴和明显非数值字段）
                    numeric_candidates = []
                    non_numeric_indicators = ['日期', '时间', '月份', '年份', '类别', '分类', '类型', '地区', '产品', 'name', 'id', 'Time', 'Site/Cluster']
                    
                    for header in headers:
                        if (header != x_default and 
                            not any(indicator in str(header) for indicator in non_numeric_indicators)):
                            numeric_candidates.append(header)
                    
                    # 如果找到数值字段，选择前1-2个
                    if numeric_candidates:
                        select_count = min(2, len(numeric_candidates))
                        self.selected_y_fields = numeric_candidates[:select_count]
                    # 如果没有找到数值字段，选择除X轴外的前1-2个字段
                    elif len(headers) > 1:
                        selected_count = 0
                        temp_y_fields = []
                        for header in headers:
                            if header != x_default and selected_count < 2:
                                temp_y_fields.append(header)
                                selected_count += 1
                        self.selected_y_fields = temp_y_fields
                    # 如果只有一个字段且就是X轴，则无法选择Y轴（这种情况很少见）
                    # 但为了安全，如果没有任何Y轴选择，强制选择第一个非X轴字段（如果存在）
                    if not self.selected_y_fields and len(headers) > 1:
                        for header in headers:
                            if header != x_default:
                                self.selected_y_fields = [header]
                                break
                    
                    # 更新Y轴显示
                    if self.selected_y_fields:
                        y_display = ', '.join(self.selected_y_fields[:3]) + ('...' if len(self.selected_y_fields) > 3 else '')
                        self.y_selected_var.set(f"已选择Y轴: {y_display}")
            
            # 更新配置树
            self.update_config_tree()
            
        except Exception as e:
            messagebox.showerror("错误", f"读取文件失败: {e}")
            import traceback
            traceback.print_exc()
            
    def update_progress(self, message: str, progress: int):
        """更新进度"""
        self.progress_var.set(message)
        self.progress_bar['value'] = progress
        self.root.update_idletasks()
        
    def start_processing(self):
        """开始处理数据"""
        input_folder = self.input_folder_var.get()
        if not input_folder or not os.path.exists(input_folder):
            messagebox.showerror("错误", "请选择有效的输入文件夹")
            return
            
        if not self.matching_files:
            messagebox.showerror("错误", "没有找到匹配的文件")
            return
            
        # 设置进度回调
        self.processor.set_progress_callback(self.update_progress)
        
        # 在后台线程中处理
        def process_thread():
            try:
                output_file = os.path.join(input_folder, "output.xlsx")
                
                # 复制数据到输出文件，传入有效列号设置
                success = self.processor.copy_data_to_output(
                    self.matching_files, output_file, self.header_rows, self.valid_columns_settings
                )
                
                if success:
                    # 为每个文件使用对应的图表设置创建图表（支持多个图表）
                    total_charts = 0
                    for filename, filepath in self.matching_files.items():
                        # 获取文件对应的关键词
                        keyword = None
                        for k in self.processor.keywords:
                            if k in filename:
                                keyword = k
                                break
                        
                        if keyword is None:
                            continue
                            
                        sheet_name = keyword[:31]
                        
                        # 检查该文件是否有保存的图表设置
                        if filename in self.chart_settings:
                            for settings in self.chart_settings[filename]:
                                x_header = settings.get('x_axis', '')
                                y_headers = settings.get('y_axes', [])
                                series_header = settings.get('series', '')
                                
                                if x_header and y_headers:
                                    # 获取当前文件的汇总行移除设置
                                    remove_summary = self.remove_summary_settings.get(filename, True)
                                    chart_success = self.processor.create_line_chart(
                                        output_file, sheet_name,
                                        x_header,
                                        y_headers,
                                        series_header if series_header else None,
                                        settings.get('chart_title', None),  # 传递图表标题
                                        remove_summary  # 传递汇总行移除设置
                                    )
                                    if chart_success:
                                        total_charts += 1
                    
                    self.update_progress("处理完成!", 100)
                    messagebox.showinfo("成功", f"数据处理完成!\n输出文件: {output_file}\n共创建 {total_charts} 个图表")
                else:
                    self.update_progress("处理失败!", 0)
                    messagebox.showerror("错误", "数据处理失败")
                    
            except Exception as e:
                self.update_progress("处理失败!", 0)
                messagebox.showerror("错误", f"处理过程中发生错误: {e}")
                
        thread = threading.Thread(target=process_thread)
        thread.daemon = True
        thread.start()
        
    def on_config_selected(self, event=None):
        """图表配置列表选择事件 - 现在通过点击配置文本区域触发"""
        # 这个方法现在主要通过on_tree_click调用
        pass
        
    def on_tree_click(self, event):
        """处理Treeview点击事件"""
        region = self.config_tree.identify("region", event.x, event.y)
        if region == "cell":
            column = self.config_tree.identify_column(event.x)
            item = self.config_tree.identify_row(event.y)
            
            if column == "#1":  # 配置列
                # 加载选中的配置到编辑区
                self.load_config_to_edit(item)
            elif column == "#2":  # 操作列（删除按钮）
                # 删除选中的配置
                self.delete_config_by_item(item)
                
    def load_config_to_edit(self, item_id):
        """将选中的配置加载到编辑区域"""
        current_file = self.current_file_var.get()
        if current_file == "未选择文件" or current_file not in self.chart_settings:
            return
            
        # 获取配置索引
        try:
            config_index = int(item_id) - 1  # Treeview item ID starts from 1
            if config_index < 0 or config_index >= len(self.chart_settings[current_file]):
                return
                
            config = self.chart_settings[current_file][config_index]
            
            # 更新界面控件显示选中的配置
            self.x_header_var.set(config.get('x_axis', ''))
            self.series_header_var.set(config.get('series', ''))
            self.chart_title_var.set(config.get('chart_title', ''))  # 加载图表标题
            
            # 更新Y轴选择
            y_axes = config.get('y_axes', [])
            self.selected_y_fields = y_axes.copy()
            if y_axes:
                y_display = ', '.join(y_axes[:3]) + ('...' if len(y_axes) > 3 else '')
                self.y_selected_var.set(f"已选择Y轴: {y_display}")
            else:
                self.y_selected_var.set("未选择Y轴值")
            
        except (ValueError, IndexError):
            pass
            
    def delete_config_by_item(self, item_id):
        """删除指定的配置项"""
        current_file = self.current_file_var.get()
        if current_file == "未选择文件" or current_file not in self.chart_settings:
            return
            
        try:
            config_index = int(item_id) - 1  # Treeview item ID starts from 1
            if config_index < 0 or config_index >= len(self.chart_settings[current_file]):
                return
                
            # 确认删除
            config_to_delete = self.chart_settings[current_file][config_index]
            y_display = ", ".join(config_to_delete['y_axes'][:2]) + ("..." if len(config_to_delete['y_axes']) > 2 else "")
            series_display = f" | 系列: {config_to_delete['series']}" if config_to_delete['series'] else ""
            confirm_msg = f"确定要删除以下配置吗？\n配置 {config_index+1}: X={config_to_delete['x_axis']}, Y=[{y_display}]{series_display}"
            
            if messagebox.askyesno("确认删除", confirm_msg):
                del self.chart_settings[current_file][config_index]
                self.update_config_tree()
                self.save_chart_configurations()  # 保存配置
                messagebox.showinfo("成功", "图表配置已删除")
                
        except (ValueError, IndexError):
            pass
            
    def add_chart_config(self):
        """添加当前设置为新的图表配置"""
        current_file = self.current_file_var.get()
        if current_file == "未选择文件":
            messagebox.showwarning("警告", "请先选择文件")
            return
            
        # 验证current_file是否为有效字符串
        if not isinstance(current_file, str) or not current_file.strip():
            messagebox.showwarning("警告", f"无效的文件名: {repr(current_file)}")
            return
            
        # 清理文件名（去除首尾空格）
        current_file = current_file.strip()
        self.current_file_var.set(current_file)  # 确保使用清理后的文件名
        
        x_axis = self.x_header_var.get()
        series = self.series_header_var.get()
        y_axes = self.selected_y_fields  # 使用新的Y轴字段存储
        
        # 调试信息
        print(f"DEBUG: 添加配置 - 文件: '{current_file}', X: '{x_axis}', Y: {y_axes}, Series: '{series}'")
        
        # 检查表头选项
        headers = list(self.x_combo['values']) if self.x_combo['values'] else []
        print(f"DEBUG: 可用表头: {headers}")
        
        if not x_axis:
            messagebox.showwarning("警告", f"X轴未设置！请选择有效的X轴字段。\n当前可用字段: {', '.join(headers[:5])}")
            return
            
        if not y_axes:
            messagebox.showwarning("警告", f"Y轴未选择！请在Y轴列表中选择至少一个字段。\n当前可用字段: {', '.join(headers[:5])}")
            return
            
        # 初始化文件的图表设置列表（如果不存在）
        if current_file not in self.chart_settings:
            self.chart_settings[current_file] = []
            
        # 检查是否已存在相同的设置
        current_setting = {
            'x_axis': x_axis,
            'y_axes': y_axes,
            'series': series,
            'chart_title': self.chart_title_var.get().strip()  # 添加图表标题
        }
        
        # 简单去重：检查是否完全相同
        exists = False
        existing_count = len(self.chart_settings[current_file])
        for i, setting in enumerate(self.chart_settings[current_file]):
            if (setting['x_axis'] == x_axis and 
                setting['series'] == series and 
                set(setting['y_axes']) == set(y_axes)):
                exists = True
                print(f"DEBUG: 找到重复配置 #{i+1}: {setting}")
                break
                
        print(f"DEBUG: 当前文件已有 {existing_count} 个配置, 重复: {exists}")
                
        if not exists:
            self.chart_settings[current_file].append(current_setting)
            self.update_config_tree()  # 使用新的更新方法
            self.save_chart_configurations()  # 保存配置
            messagebox.showinfo("成功", f"图表配置已添加！\nX轴: {x_axis}\nY轴: {', '.join(y_axes)}")
        else:
            # 显示现有配置详情
            config_details = []
            for i, cfg in enumerate(self.chart_settings[current_file]):
                y_disp = ', '.join(cfg['y_axes'][:2]) + ('...' if len(cfg['y_axes']) > 2 else '')
                series_disp = f" | 系列: {cfg['series']}" if cfg['series'] else ""
                config_details.append(f"配置 {i+1}: X={cfg['x_axis']}, Y=[{y_disp}]{series_disp}")
            
            details_msg = "\n".join(config_details)
            messagebox.showinfo("提示", f"相同的配置已存在！\n\n现有配置:\n{details_msg}")
            
    def apply_current_config(self):
        """应用当前图表设置（触发保存）"""
        self.update_config_tree()  # 使用新的更新方法
        self.save_chart_configurations()  # 保存配置
        messagebox.showinfo("成功", "当前配置已保存")
        
    def load_chart_configurations(self):
        """从本地文件加载图表配置和表头行设置"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # 验证配置格式
                    if isinstance(loaded_config, dict):
                        # 分离图表配置、表头行配置和有效列号配置
                        self.chart_settings = {}
                        self.header_row_settings = {}
                        self.valid_columns_settings = {}
                        self.remove_summary_settings = {}  # 添加汇总行移除设置
                        
                        for key, value in loaded_config.items():
                            if key == "__header_rows__":
                                # 表头行配置
                                if isinstance(value, dict):
                                    self.header_row_settings = value
                            elif key == "__valid_columns__":
                                # 有效列号配置
                                if isinstance(value, dict):
                                    self.valid_columns_settings = value
                            elif key == "__remove_summary__":  # 新增汇总行移除配置
                                # 汇总行移除配置
                                if isinstance(value, dict):
                                    self.remove_summary_settings = value
                            else:
                                # 图表配置
                                if isinstance(value, list):
                                    self.chart_settings[key] = value
                        
                        print(f"✅ 已从 {self.config_file} 加载图表配置、表头行设置和有效列号设置")
                    else:
                        print(f"⚠️  配置文件格式无效，使用空配置")
                        self.chart_settings = {}
                        self.header_row_settings = {}
                        self.valid_columns_settings = {}
            else:
                print(f"ℹ️  配置文件 {self.config_file} 不存在，使用空配置")
                self.chart_settings = {}
                self.header_row_settings = {}
                self.valid_columns_settings = {}
        except Exception as e:
            print(f"❌ 加载图表配置失败: {e}")
            self.chart_settings = {}
            self.header_row_settings = {}
            self.valid_columns_settings = {}
            
    def save_chart_configurations(self):
        """将图表配置、表头行设置和有效列号设置保存到本地文件"""
        try:
            # 确保目录存在
            config_dir = os.path.dirname(self.config_file) or '.'
            os.makedirs(config_dir, exist_ok=True)
            
            # 合并图表配置、表头行配置和有效列号配置
            combined_config = self.chart_settings.copy()
            combined_config["__header_rows__"] = self.header_row_settings
            combined_config["__valid_columns__"] = self.valid_columns_settings
            combined_config["__remove_summary__"] = self.remove_summary_settings  # 添加汇总行移除设置
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(combined_config, f, ensure_ascii=False, indent=2)
            print(f"✅ 图表配置已保存到 {self.config_file}")
        except Exception as e:
            print(f"❌ 保存图表配置失败: {e}")
            messagebox.showwarning("警告", f"配置保存失败: {e}")
        
    def update_config_listbox(self):
        """更新图表配置列表显示 - 保持向后兼容"""
        self.update_config_tree()
        
    def update_config_tree(self):
        """更新图表配置Treeview显示"""
        print(f"DEBUG update_config_tree: 开始更新配置列表")
        
        # 清空现有项目
        for item in self.config_tree.get_children():
            self.config_tree.delete(item)
            
        current_file = self.current_file_var.get()
        print(f"DEBUG update_config_tree: 当前文件 = '{current_file}' (长度: {len(current_file)})")
        print(f"DEBUG update_config_tree: repr = {repr(current_file)}")
        
        if current_file != "未选择文件" and current_file in self.chart_settings:
            configs = self.chart_settings[current_file]
            print(f"DEBUG update_config_tree: 找到 {len(configs)} 个配置")
            for i, config in enumerate(configs):
                y_display = ", ".join(config['y_axes'][:2]) + ("..." if len(config['y_axes']) > 2 else "")
                series_display = f" | 系列: {config['series']}" if config['series'] else ""
                title_display = f" | 标题: '{config.get('chart_title', '')}'" if config.get('chart_title') else ""
                display_text = f"配置 {i+1}: X={config['x_axis']}, Y=[{y_display}]{series_display}{title_display}"
                # 添加项目，ID从1开始
                self.config_tree.insert("", "end", iid=str(i+1), values=(display_text, "删除"))
                print(f"DEBUG update_config_tree: 添加配置 {i+1}: {display_text}")
        else:
            print(f"DEBUG update_config_tree: 条件不满足")
            print(f"  current_file != '未选择文件': {current_file != '未选择文件'}")
            print(f"  current_file in chart_settings: {current_file in self.chart_settings}")
            if current_file in self.chart_settings:
                print(f"  但chart_settings[{repr(current_file)}] 存在")
            # 检查是否有相似的键
            similar_keys = [k for k in self.chart_settings.keys() if current_file.strip() == k.strip()]
            if similar_keys:
                print(f"  发现相似键: {similar_keys}")

    def open_y_field_selector(self):
        """打开Y轴字段选择对话框"""
        # 获取当前可用的表头字段
        current_file = self.current_file_var.get()
        if current_file == "未选择文件":
            messagebox.showwarning("警告", "请先选择文件")
            return
            
        if current_file not in self.matching_files:
            messagebox.showwarning("警告", "当前文件无效")
            return
            
        # 获取当前文件的表头
        filepath = self.matching_files[current_file]
        header_row = self.header_rows.get(current_file, 0)
        try:
            df = pd.read_excel(filepath, header=header_row, nrows=0)
            available_headers = list(df.columns)
        except Exception as e:
            messagebox.showerror("错误", f"读取文件失败：{e}")
            return
            
        if not available_headers:
            messagebox.showwarning("警告", "文件中没有找到有效的表头字段")
            return
            
        # 创建对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("选择Y轴字段")
        dialog.geometry("600x500")  # 增加尺寸以确保内容可见
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 当前选中的Y轴字段（从现有配置或变量中获取）
        current_y_fields = self.selected_y_fields.copy()  # 使用新的Y轴字段存储
        
        # 如果没有当前选择，但从图表设置中获取
        if not current_y_fields:
            # 从当前图表设置中获取
            x_axis = self.x_header_var.get()
            series = self.series_header_var.get()
            # 如果有当前配置，从中提取Y轴字段
            if current_file in self.chart_settings and len(self.chart_settings[current_file]) > 0:
                current_config = self.chart_settings[current_file][0]  # 使用第一个配置
                current_y_fields = current_config.get('y_axes', [])
            # 如果没有配置，但有手动选择的Y轴值，则从y_selected_var中解析
            elif self.y_selected_var.get() != "未选择Y轴值":
                current_y_fields = [field.strip() for field in self.y_selected_var.get().replace("已选择Y轴:", "").split(",") if field.strip()]
        
        # 创建Checkbutton列表
        check_vars = {}
        canvas_frame = ttk.Frame(dialog)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 使用Canvas支持滚动
        canvas = tk.Canvas(canvas_frame)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 添加全选/取消全选按钮
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        def select_all():
            for var in check_vars.values():
                var.set(True)
                
        def deselect_all():
            for var in check_vars.values():
                var.set(False)
                
        ttk.Button(button_frame, text="全选", command=select_all).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="取消全选", command=deselect_all).pack(side=tk.LEFT, padx=(0, 5))
        
        # 创建Checkbutton
        for header in available_headers:
            var = tk.BooleanVar(value=header in current_y_fields)
            check_vars[header] = var
            cb = ttk.Checkbutton(scrollable_frame, text=header, variable=var)
            cb.pack(anchor=tk.W, pady=2)
        
        def save_selection():
            selected_fields = [header for header, var in check_vars.items() if var.get()]
            if not selected_fields:
                messagebox.showwarning("警告", "请至少选择一个Y轴字段")
                return
                
            # 更新Y轴显示
            self.y_selected_var.set(f"已选择Y轴: {', '.join(selected_fields[:3])}{'...' if len(selected_fields) > 3 else ''}")
            
            # 存储选中的字段（用于后续处理）
            self.selected_y_fields = selected_fields
            
            dialog.destroy()
            
        # 确定/取消按钮
        action_frame = ttk.Frame(dialog)
        action_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        ttk.Button(action_frame, text="确定", command=save_selection).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(action_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=(5, 0))
        
        # 绑定回车键
        dialog.bind('<Return>', lambda e: save_selection())
        
    def auto_select_summary_top5_configurable(self):
        """自动选择汇总行TOP5表头作为Y轴值（支持可配置起始列）"""
        current_file = self.current_file_var.get()
        if current_file == "未选择文件":
            messagebox.showwarning("警告", "请先选择文件")
            return
            
        if current_file not in self.matching_files:
            messagebox.showwarning("警告", "当前文件无效")
            return
            
        # 获取起始列号（用户输入的是1-based，转换为0-based）
        try:
            start_col_str = self.summary_start_col_var.get().strip()
            if not start_col_str:
                start_col = 0  # 默认从第1列开始
            else:
                start_col_1based = int(start_col_str)
                if start_col_1based < 1:
                    messagebox.showwarning("警告", "起始列号必须大于等于1")
                    return
                start_col = start_col_1based - 1  # 转换为0-based索引
        except ValueError:
            messagebox.showwarning("警告", "起始列号必须是有效数字")
            return
            
        # 获取文件路径和表头行设置
        filepath = self.matching_files[current_file]
        header_row = self.header_rows.get(current_file, 0)
        
        try:
            # 获取汇总行TOP5表头
            top_headers = self.processor.get_summary_row_top_headers(
                filepath, header_row, start_col, 5
            )
            
            if not top_headers:
                messagebox.showinfo("提示", "未找到有效的汇总行数据或数值")
                return
                
            # 更新Y轴选择
            self.selected_y_fields = top_headers
            y_display = ', '.join(top_headers[:3]) + ('...' if len(top_headers) > 3 else '')
            self.y_selected_var.set(f"已选择Y轴: {y_display}")
            
            messagebox.showinfo("成功", f"已自动选择汇总行TOP {len(top_headers)} 个表头作为Y轴值")
            
        except Exception as e:
            messagebox.showerror("错误", f"自动选择失败: {e}")
            import traceback
            traceback.print_exc()
        
    def show_diagnostic_info(self):
        """显示诊断信息帮助排查问题"""
        current_file = self.current_file_var.get()
        x_value = self.x_header_var.get()
        y_selected = self.selected_y_fields if hasattr(self, 'selected_y_fields') else []
        tree_items = len(self.config_tree.get_children())
        
        # 获取所有配置信息
        all_configs = {}
        for filename, configs in self.chart_settings.items():
            all_configs[filename] = len(configs)
            
        # 构建诊断信息
        diag_info = f"""=== 诊断信息 ===

当前状态:
- 当前文件: '{current_file}'
- X轴值: '{x_value}'
- Y轴选中: {y_selected}
- 配置列表显示项数: {tree_items}

配置存储状态:
- 总文件数: {len(self.chart_settings)}
- 各文件配置数量: {all_configs}

文件列表状态:
- 匹配文件数: {len(self.matching_files)}
- 文件列表项数: {self.files_listbox.size()}

可能的问题及解决方案:
1. 如果配置列表为空但应该有配置:
   - 确认当前文件与添加配置的文件是同一个
   - 检查Y轴是否真的被选中（蓝色高亮）
   - 查看添加配置时是否有警告消息

2. 如果无法添加配置:
   - 确保X轴下拉框有值
   - 确保Y轴列表中有字段被选中
   - 注意添加配置时的提示消息

3. 如果配置在重启后丢失:
   - 检查chart_configurations.json文件是否存在
   - 确认程序有写入权限
"""
        
        messagebox.showinfo("诊断信息", diag_info)
