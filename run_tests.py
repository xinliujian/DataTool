#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试运行脚本，使用coverage确保覆盖率大于90%
"""

import subprocess
import sys
import os

def run_tests_with_coverage():
    """运行测试并检查覆盖率"""
    try:
        # 运行coverage测试
        result = subprocess.run([
            sys.executable, '-m', 'coverage', 'run', 
            '--source=data_processor,gui_interface', 
            '-m', 'unittest', 'test_data_processor'
        ], capture_output=True, text=True, cwd=os.path.dirname(__file__))
        
        if result.returncode != 0:
            print("测试执行失败:")
            print(result.stderr)
            return False
            
        # 生成覆盖率报告
        report_result = subprocess.run([
            sys.executable, '-m', 'coverage', 'report', '-m'
        ], capture_output=True, text=True, cwd=os.path.dirname(__file__))
        
        print("覆盖率报告:")
        print(report_result.stdout)
        
        # 检查覆盖率是否大于90%
        lines = report_result.stdout.split('\n')
        for line in lines:
            if 'TOTAL' in line:
                parts = line.split()
                if len(parts) >= 4:
                    coverage_str = parts[3].rstrip('%')
                    try:
                        coverage = float(coverage_str)
                        if coverage >= 90.0:
                            print(f"✓ 测试覆盖率 {coverage}% >= 90%，满足要求")
                            return True
                        else:
                            print(f"✗ 测试覆盖率 {coverage}% < 90%，不满足要求")
                            return False
                    except ValueError:
                        print("无法解析覆盖率数值")
                        return False
                        
        print("无法找到TOTAL行")
        return False
        
    except FileNotFoundError:
        print("未安装coverage模块，请运行: pip install coverage")
        return False
    except Exception as e:
        print(f"运行测试时发生错误: {e}")
        return False

if __name__ == "__main__":
    success = run_tests_with_coverage()
    sys.exit(0 if success else 1)