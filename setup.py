#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
打包脚本 - 使用PyInstaller将DateTool打包成可执行文件
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def create_build_script():
    """创建PyInstaller构建脚本"""
    build_script = '''# -*- coding: utf-8 -*-
"""
PyInstaller spec file for DateTool
"""
# -*- mode: python ; coding: utf-8 -*-

import sys
import os
from pathlib import Path

# 获取项目根目录
project_root = Path(__file__).parent

# 添加项目根目录到路径
sys.path.insert(0, str(project_root))

block_cipher = None

# 分析主程序
a = Analysis(
    ['main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        # 包含配置文件
        ('config.json', '.'),
        ('chart_configurations.json', '.'),
        # 包含图标文件
        ('favicon.ico', '.'),
    ],
    hiddenimports=[
        'pandas',
        'openpyxl',
        'xlrd',
        'tkinter',
        'tkinter.ttk',
        'tkinter.filedialog',
        'tkinter.messagebox',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# 创建可执行文件
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='DateTool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project_root / 'favicon.ico'),  # 使用favicon.ico作为图标
)
'''
    
    with open('DateTool.spec', 'w', encoding='utf-8') as f:
        f.write(build_script)
    
    print("✓ 已创建 DateTool.spec 文件")

def check_pyinstaller():
    """检查是否安装了PyInstaller"""
    try:
        import PyInstaller
        print(f"✓ PyInstaller 已安装 (版本: {PyInstaller.__version__})")
        return True
    except ImportError:
        print("⚠ PyInstaller 未安装，正在安装...")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pyinstaller'])
            print("✓ PyInstaller 安装成功")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ PyInstaller 安装失败: {e}")
            return False

def build_executable():
    """构建可执行文件"""
    if not check_pyinstaller():
        return False
    
    # 创建spec文件
    create_build_script()
    
    # 运行PyInstaller
    try:
        print("📦 开始打包应用程序...")
        result = subprocess.run([
            sys.executable, '-m', 'PyInstaller',
            'DateTool.spec',
            '--clean'
        ], capture_output=True, text=True, cwd=os.getcwd())
        
        if result.returncode == 0:
            print("✓ 打包成功!")
            print(f"📁 可执行文件位置: {os.path.join(os.getcwd(), 'dist', 'DateTool.exe')}")
            
            # 复制必要的文件到dist目录
            dist_dir = Path('dist') / 'DateTool'
            if dist_dir.exists():
                # 复制配置文件模板
                config_files = ['config.json', 'chart_configurations.json']
                for config_file in config_files:
                    src = Path(config_file)
                    if src.exists():
                        dst = dist_dir / config_file
                        shutil.copy2(src, dst)
                        print(f"✓ 复制配置文件: {config_file}")
            
            return True
        else:
            print(f"✗ 打包失败:")
            print(f"STDOUT: {result.stdout}")
            print(f"STDERR: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"✗ 打包过程中出现错误: {e}")
        return False

def create_simple_build_script():
    """创建简单的批处理打包脚本（Windows）"""
    bat_content = '''@echo off
REM DateTool 打包脚本
echo 正在安装PyInstaller...
pip install pyinstaller

echo 正在打包DateTool...
pyinstaller --onefile --windowed --icon=favicon.ico --add-data "config.json;." --add-data "chart_configurations.json;." main.py

echo 打包完成！
pause
'''
    
    with open('build.bat', 'w', encoding='utf-8') as f:
        f.write(bat_content)
    
    print("✓ 已创建 build.bat 批处理脚本")

def main():
    """主函数"""
    print("🚀 DateTool 打包工具")
    print("=" * 40)
    
    # 检查必要文件
    required_files = ['main.py', 'favicon.ico', 'requirements.txt']
    for file in required_files:
        if not os.path.exists(file):
            print(f"✗ 缺少必要文件: {file}")
            return
    
    print("✓ 所有必要文件都存在")
    
    # 创建打包脚本
    create_simple_build_script()
    
    # 询问用户选择打包方式
    print("\n请选择打包方式:")
    print("1. 使用PyInstaller直接打包（推荐）")
    print("2. 使用生成的批处理脚本手动打包")
    
    choice = input("请输入选择 (1/2): ").strip()
    
    if choice == '1':
        if build_executable():
            print("\n🎉 打包成功完成！")
            print("💡 提示: 首次运行可能需要几秒钟来解压资源")
        else:
            print("\n❌ 打包失败，请检查错误信息")
    elif choice == '2':
        print(f"\n✅ 已生成 build.bat 脚本")
        print(f"📁 脚本位置: {os.path.join(os.getcwd(), 'build.bat')}")
        print("💡 请双击运行该脚本进行打包")
    else:
        print("❌ 无效选择")

if __name__ == '__main__':
    main()