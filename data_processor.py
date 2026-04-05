import os
import json
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import openpyxl
from openpyxl.chart import LineChart, Reference
import logging

class DataProcessor:
    """数据处理核心类"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.keywords = self.load_keywords()
        self.progress_callback = None
        
    def set_progress_callback(self, callback):
        """设置进度回调函数"""
        self.progress_callback = callback
        
    def load_keywords(self) -> List[str]:
        """加载关键词列表"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return config.get('keywords', [])
            except Exception as e:
                logging.warning(f"加载配置文件失败: {e}")
        return []
        
    def save_keywords(self, keywords: List[str]):
        """保存关键词列表"""
        config = {'keywords': keywords}
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        self.keywords = keywords
        
    def convert_to_xlsx(self, input_file: str, output_file: str) -> bool:
        """将CSV或XLS文件转换为XLSX格式"""
        try:
            if input_file.lower().endswith('.csv'):
                import csv
                
                # 使用csv模块手动解析，避免pandas的自动推断问题
                rows = []
                encodings_to_try = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312', 'latin1']
                success = False
                
                for encoding in encodings_to_try:
                    try:
                        with open(input_file, 'r', encoding=encoding, newline='', errors='ignore') as f:
                            reader = csv.reader(f)
                            rows = list(reader)
                            success = True
                            logging.debug(f"CSV文件成功读取，编码: {encoding}, 行数: {len(rows)}")
                            break
                    except Exception as e:
                        logging.debug(f"编码 {encoding} 读取失败: {e}")
                        continue
                
                if not success:
                    raise Exception("无法用任何编码读取CSV文件")
                
                if not rows:
                    raise Exception("CSV文件为空")
                
                # 找到最大列数
                max_cols = max(len(row) for row in rows)
                logging.debug(f"CSV文件最大列数: {max_cols}")
                
                # 创建DataFrame，确保所有行都有相同的列数
                padded_rows = []
                for row in rows:
                    if len(row) < max_cols:
                        padded_row = row + [''] * (max_cols - len(row))
                    else:
                        padded_row = row[:max_cols]
                    padded_rows.append(padded_row)
                
                df = pd.DataFrame(padded_rows)
                logging.debug(f"CSV转换成功: {df.shape}")
                    
            elif input_file.lower().endswith('.xls'):
                df = pd.read_excel(input_file, engine='xlrd', header=None)
            else:
                return False
                
            df.to_excel(output_file, index=False, header=False)
            return True
        except Exception as e:
            logging.error(f"转换文件 {input_file} 失败: {e}")
            return False
            
    def find_matching_files(self, input_folder: str) -> Dict[str, str]:
        """根据关键词查找匹配的文件"""
        matching_files = {}
        if not os.path.exists(input_folder):
            return matching_files
            
        for filename in os.listdir(input_folder):
            file_path = os.path.join(input_folder, filename)
            if not os.path.isfile(file_path):
                continue
                
            # 检查是否包含任何关键词
            for keyword in self.keywords:
                if keyword in filename:
                    if filename.lower().endswith('.xlsx'):
                        # .xlsx文件直接使用
                        matching_files[filename] = file_path
                    elif filename.lower().endswith(('.csv', '.xls')):
                        # 转换为.xlsx格式
                        xlsx_filename = os.path.splitext(filename)[0] + '.xlsx'
                        xlsx_path = os.path.join(input_folder, xlsx_filename)
                        if self.convert_to_xlsx(file_path, xlsx_path):
                            matching_files[xlsx_filename] = xlsx_path
                        else:
                            logging.warning(f"无法转换文件: {filename}")
                    break
                    
        return matching_files
        
    def detect_header_row(self, file_path: str, max_rows: int = 50) -> int:
        """自动检测表头行 - 增强版支持深层表头检测"""
        try:
            # 使用 openpyxl 直接读取单元格内容，避免 pandas 的自动推断问题
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            ws = wb.active
            
            best_candidate = None
            best_score = -1
            
            # 检查前 max_rows 行（增加到50行以支持深层表头）
            for row_idx in range(1, min(max_rows + 1, ws.max_row + 1)):
                row_values = []
                non_empty_count = 0
                string_count = 0
                numeric_count = 0
                
                # 读取该行的前 50 列（足够覆盖大多数报表）
                for col_idx in range(1, min(51, ws.max_column + 1)):
                    cell_value = ws.cell(row=row_idx, column=col_idx).value
                    if cell_value is not None and str(cell_value).strip():
                        cell_str = str(cell_value).strip()
                        row_values.append(cell_str)
                        non_empty_count += 1
                        if isinstance(cell_value, str):
                            string_count += 1
                        elif isinstance(cell_value, (int, float)) or (isinstance(cell_value, str) and cell_str.replace('.', '').replace('-', '').isdigit()):
                            numeric_count += 1
                
                total_cols_checked = min(50, ws.max_column)
                
                if non_empty_count == 0:
                    continue
                    
                # 启发式规则：表头通常具有以下特征
                completeness_score = non_empty_count / total_cols_checked
                string_ratio = string_count / non_empty_count if non_empty_count > 0 else 0
                
                # 规则1: 如果非空字段数量较多（>3）且主要是字符串，则很可能是表头
                if non_empty_count >= 3 and string_ratio >= 0.7:
                    score = completeness_score * 0.6 + string_ratio * 0.4
                    # 给较深的行稍微降低分数，但仍然可以被选中
                    depth_penalty = (row_idx - 1) * 0.01
                    score = max(0, score - depth_penalty)
                    
                    if score > best_score:
                        best_score = score
                        best_candidate = row_idx - 1  # 转换为0-based索引
                
                # 规则2: 如果这一行后面紧跟的数据行包含大量数值，那么这一行也可能是表头
                # 检查下一行是否主要是数值
                if row_idx < ws.max_row and non_empty_count >= 2:
                    next_row_numeric = 0
                    next_row_total = 0
                    for col_idx in range(1, min(51, ws.max_column + 1)):
                        next_cell = ws.cell(row=row_idx + 1, column=col_idx).value
                        if next_cell is not None and str(next_cell).strip():
                            next_row_total += 1
                            next_cell_str = str(next_cell).strip()
                            if isinstance(next_cell, (int, float)) or (isinstance(next_cell, str) and next_cell_str.replace('.', '').replace('-', '').isdigit()):
                                next_row_numeric += 1
                    
                    if next_row_total > 0 and next_row_numeric / next_row_total >= 0.8:
                        # 下一行主要是数值，当前行很可能是表头
                        score = 0.8 - (row_idx - 1) * 0.01  # 高置信度，但仍有深度惩罚
                        if score > best_score:
                            best_score = score
                            best_candidate = row_idx - 1
                
            wb.close()
            
            # 如果找到了候选行，返回它；否则返回0（第一行）
            if best_candidate is not None and best_score > 0.3:
                return best_candidate
            else:
                return 0
                
        except Exception as e:
            logging.warning(f"检测表头失败 {file_path}: {e}")
            return 0
            
    def copy_data_to_output(self, input_files: dict, output_file: str, 
                           header_rows: dict = None, valid_columns_settings: dict = None,
                           remove_summary_settings: dict = None) -> bool:
        """将匹配的文件数据复制到输出Excel文件的不同工作表中，并应用有效列号和汇总行移除设置"""
        if header_rows is None:
            header_rows = {}
        if valid_columns_settings is None:
            valid_columns_settings = {}
        if remove_summary_settings is None:
            remove_summary_settings = {}
            
        try:
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                total_files = len(input_files)
                for idx, (filename, filepath) in enumerate(input_files.items()):
                    # 更新进度
                    if self.progress_callback:
                        progress = int((idx / total_files) * 50)  # 前50%用于数据复制
                        self.progress_callback(f"正在处理文件 {filename}", progress)
                    
                    # 获取关键词
                    keyword = None
                    for k in self.keywords:
                        if k in filename:
                            keyword = k
                            break
                    
                    if keyword is None:
                        continue
                        
                    # 获取表头行设置
                    header_row = header_rows.get(filename, 0)
                    
                    # 如果header_row为-1，表示需要自动检测
                    if header_row == -1:
                        header_row = self.detect_header_row(filepath)
                    
                    # 读取数据
                    df = pd.read_excel(filepath, header=header_row)
                    
                    # 应用有效列号过滤
                    if filename in valid_columns_settings:
                        valid_columns_str = valid_columns_settings[filename]
                        if valid_columns_str.strip():
                            selected_columns = self._parse_valid_columns(valid_columns_str, list(df.columns))
                            if selected_columns:
                                df = df[selected_columns].copy()
                    
                    # 应用汇总行移除（根据设置）
                    if filename in remove_summary_settings:
                        remove_summary = remove_summary_settings[filename]
                        if remove_summary:
                            df = self._filter_summary_rows(df, True)
                    
                    # 写入到对应的工作表
                    sheet_name = keyword[:31]  # Excel工作表名称限制为31字符
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
            return True
        except Exception as e:
            logging.error(f"复制数据到输出文件失败: {e}")
            return False
            
    def _parse_valid_columns(self, valid_cols_str: str, all_columns: list) -> list:
        """解析有效列号字符串，返回选中的列名列表"""
        if not valid_cols_str.strip():
            return list(all_columns)
            
        selected_columns = []
        ranges = valid_cols_str.split(',')
        
        for range_str in ranges:
            range_str = range_str.strip()
            if not range_str:
                continue
                
            if '-' in range_str:
                # 处理范围，如 "1-5"
                try:
                    start, end = map(int, range_str.split('-'))
                    if start <= end:
                        # 转换为0-based索引
                        start_idx = max(0, start - 1)
                        end_idx = min(len(all_columns), end)
                        selected_columns.extend(all_columns[start_idx:end_idx])
                except ValueError:
                    # 如果不是数字范围，可能是列名
                    if range_str in all_columns:
                        selected_columns.append(range_str)
            else:
                # 处理单个列，如 "3" 或列名
                try:
                    col_idx = int(range_str)
                    if 1 <= col_idx <= len(all_columns):
                        selected_columns.append(all_columns[col_idx - 1])
                except ValueError:
                    # 可能是列名
                    if range_str in all_columns:
                        selected_columns.append(range_str)
                        
        # 去重并保持顺序
        seen = set()
        unique_columns = []
        for col in selected_columns:
            if col not in seen:
                unique_columns.append(col)
                seen.add(col)
                
        return unique_columns
        
    def _filter_summary_rows(self, df: pd.DataFrame, enable: bool = True) -> pd.DataFrame:
        """更精确地过滤汇总行，避免误删包含'Total'的有效数据"""
        if not enable or df.empty:  # 如果禁用或数据为空，直接返回
            return df
            
        # 策略1: 检查最后一行是否为汇总行
        last_row_idx = len(df) - 1
        last_row = df.iloc[last_row_idx]
        
        # 检查最后一行是否包含汇总关键词
        total_indicators = ['total', '总计', '合计', 'sum', 'summary']
        non_empty_count = 0
        total_like_count = 0
        
        for val in last_row:
            if pd.notna(val) and str(val).strip():
                non_empty_count += 1
                val_str = str(val).lower().strip()
                if any(indicator in val_str for indicator in total_indicators):
                    total_like_count += 1
        
        # 如果最后一行有任何非空值包含汇总指示符，则认为是汇总行
        # 或者如果大部分非空值都包含汇总指示符（保持原有逻辑作为后备）
        if (total_like_count > 0 and non_empty_count > 0) or (non_empty_count > 0 and total_like_count / non_empty_count >= 0.5):
            df = df.iloc[:-1].copy()
            return df
            
        # 策略2: 检查是否有整行都是"Total"的行（不包括标题行）
        if len(df) > 1:  # 至少有2行数据
            for idx in range(1, len(df)):  # 跳过标题行（第0行）
                row = df.iloc[idx]
                non_empty_vals = [str(val).strip() for val in row if pd.notna(val) and str(val).strip()]
                if non_empty_vals:
                    # 检查是否所有非空值都包含汇总关键词
                    all_total_like = all(
                        any(indicator in val.lower() for indicator in total_indicators)
                        for val in non_empty_vals
                    )
                    if all_total_like:
                        # 删除这一行
                        df = df.drop(df.index[idx]).reset_index(drop=True)
                        break
                        
        return df
        
    def get_summary_row_top_headers(self, filepath: str, header_row: int = 0, start_col: int = 0, top_n: int = 5) -> list:
        """
        获取文件汇总行中从指定列开始的TOP N数值对应的表头
        
        Args:
            filepath: 文件路径
            header_row: 表头行号（0-based）
            start_col: 起始列索引（0-based），默认从第0列开始
            top_n: 返回TOP N个数值对应的表头，默认5个
            
        Returns:
            list: TOP N数值对应的表头列表
        """
        try:
            # 读取整个文件数据
            df = pd.read_excel(filepath, header=header_row)
            if df.empty:
                return []
                
            # 找到汇总行（通常是最后一行）
            last_row_idx = len(df) - 1
            last_row = df.iloc[last_row_idx]
            
            # 检查是否为汇总行（包含汇总关键词）
            total_indicators = ['total', '总计', '合计', 'sum', 'summary']
            is_summary_row = False
            
            for val in last_row:
                if pd.notna(val) and str(val).strip():
                    val_str = str(val).lower().strip()
                    if any(indicator in val_str for indicator in total_indicators):
                        is_summary_row = True
                        break
                        
            if not is_summary_row:
                # 如果最后一行不是汇总行，尝试查找包含汇总关键词的行
                summary_row_idx = None
                for idx in range(len(df)-1, -1, -1):  # 从后往前找
                    row = df.iloc[idx]
                    for val in row:
                        if pd.notna(val) and str(val).strip():
                            val_str = str(val).lower().strip()
                            if any(indicator in val_str for indicator in total_indicators):
                                summary_row_idx = idx
                                break
                    if summary_row_idx is not None:
                        break
                        
                if summary_row_idx is None:
                    return []  # 没找到汇总行
                    
                last_row = df.iloc[summary_row_idx]
                last_row_idx = summary_row_idx
                
            # 获取表头
            headers = list(df.columns)
            
            # 从指定列开始处理数值
            numeric_values = []
            for col_idx in range(start_col, len(headers)):
                header = headers[col_idx]
                value = last_row.iloc[col_idx]
                
                # 尝试转换为数值
                try:
                    if pd.notna(value):
                        numeric_val = float(value)
                        numeric_values.append((numeric_val, header, col_idx))
                except (ValueError, TypeError):
                    # 非数值，跳过
                    continue
                    
            # 按数值降序排序，取TOP N
            numeric_values.sort(key=lambda x: x[0], reverse=True)
            top_headers = [item[1] for item in numeric_values[:top_n]]
            
            return top_headers
            
        except Exception as e:
            print(f"获取汇总行TOP表头失败: {e}")
            return []
        
    def create_line_chart(self, output_file: str, sheet_name: str, 
                         x_header: str, y_headers: list, series_header: str = None, 
                         custom_title: str = None, remove_summary: bool = True) -> bool:
        """在指定工作表中创建折线图，支持多个Y轴值、系列值、自定义标题和汇总行移除控制"""
        try:
            wb = openpyxl.load_workbook(output_file)
            if sheet_name not in wb.sheetnames:
                return False
                
            ws = wb[sheet_name]
            
            # 获取数据范围
            max_row = ws.max_row
            max_col = ws.max_column
            
            # 找到对应的列
            headers = [ws.cell(row=1, column=col).value for col in range(1, max_col + 1)]
            x_col = None
            y_cols = []
            series_col = None
            
            for i, header in enumerate(headers):
                if str(header) == x_header:
                    x_col = i + 1
                elif isinstance(y_headers, list) and str(header) in y_headers:
                    y_cols.append(i + 1)
                elif series_header and str(header) == series_header:
                    series_col = i + 1
                    
            if x_col is None or not y_cols:
                return False
                
            # 创建折线图
            if custom_title:
                chart_title = custom_title
            else:
                chart_title = f"{' vs '.join([x_header] + y_headers)}"
                if series_header:
                    chart_title += f" (按 {series_header} 分组)"
            chart = LineChart()
            chart.title = chart_title
            chart.style = 13
            chart.x_axis.title = x_header
            chart.y_axis.title = ", ".join(y_headers[:2]) + ("..." if len(y_headers) > 2 else "")
            
            # 如果有系列值，使用pandas进行数据透视
            if series_col is not None and series_header:
                # 读取整个工作表数据
                df = pd.read_excel(output_file, sheet_name=sheet_name)
                
                # 更精确的数据清洗：只过滤真正的汇总行（根据参数控制）
                if not df.empty:
                    df = self._filter_summary_rows(df, remove_summary)
                
                # 验证必要的列存在
                required_columns = [x_header, series_header] + y_headers
                if not all(col in df.columns for col in required_columns):
                    return False
                
                # 为每个Y轴字段创建透视表
                chart_sheet_name = f"{sheet_name}_chart"
                if len(chart_sheet_name) > 31:
                    # 确保图表工作表名称不超过31字符
                    chart_sheet_name = f"{sheet_name[:25]}_chart"  # 25 + 6 = 31
                chart_data_ws = wb.create_sheet(title=chart_sheet_name)
                
                # 写入X轴数据（作为第一列）
                unique_x_values = df[x_header].dropna().unique()
                chart_data_ws.cell(row=1, column=1, value=x_header)
                for i, x_val in enumerate(unique_x_values):
                    chart_data_ws.cell(row=i+2, column=1, value=x_val)
                
                current_col = 2
                # 为每个Y轴和每个系列值创建数据列
                for y_header in y_headers:
                    # 按系列值分组
                    grouped = df.groupby(series_header)
                    for series_value, group_df in grouped:
                        # 创建新的列名
                        new_col_name = f"{y_header}_{series_value}"
                        chart_data_ws.cell(row=1, column=current_col, value=new_col_name)
                        
                        # 填充数据
                        for i, x_val in enumerate(unique_x_values):
                            # 在group_df中查找对应的Y值
                            y_val = None
                            match_row = group_df[group_df[x_header] == x_val]
                            if not match_row.empty:
                                y_val = match_row[y_header].iloc[0]
                            chart_data_ws.cell(row=i+2, column=current_col, value=y_val)
                        
                        current_col += 1
                
                # 添加数据系列到图表
                cats = Reference(chart_data_ws, min_col=1, min_row=2, max_row=len(unique_x_values)+1)
                for col in range(2, current_col):
                    data = Reference(chart_data_ws, min_col=col, min_row=1, max_row=len(unique_x_values)+1)
                    chart.add_data(data, titles_from_data=True)
                    
                chart.set_categories(cats)
                
            else:
                # 原有的单系列逻辑
                cats = Reference(ws, min_col=x_col, min_row=2, max_row=max_row)
                
                for y_col in y_cols:
                    data = Reference(ws, min_col=y_col, min_row=1, max_row=max_row)
                    chart.add_data(data, titles_from_data=True)
                    
                chart.set_categories(cats)
            
            # 将图表添加到原工作表
            # 计算图表位置，避免重叠
            chart_count = len(ws._charts)
            # 每个图表占用约20行高度，从第2行开始，每张图表间隔25行
            chart_row = 2 + (chart_count * 25)
            # 将图表放在数据区域右侧不远处（列F开始，而不是Z列）
            # 获取数据的最大列数，图表放在max_col + 2列
            max_col = ws.max_column
            chart_col = max_col + 2  # 数据右侧留2列空白
            if chart_col > 16384:  # Excel最大列数
                chart_col = 26  # 回退到Z列
            chart_position = f"{openpyxl.utils.get_column_letter(chart_col)}{chart_row}"
            ws.add_chart(chart, chart_position)
            
            wb.save(output_file)
            return True
        except Exception as e:
            logging.error(f"创建折线图失败: {e}")
            return False