@echo off
REM DateTool 打包脚本 - Windows版本

echo ========================================
echo DateTool 应用程序打包工具
echo ========================================

REM 检查Python是否可用
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 错误: 未找到Python，请确保已安装Python并添加到PATH环境变量
    pause
    exit /b 1
)

REM 安装PyInstaller（如果未安装）
echo 正在检查PyInstaller...
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo PyInstaller未安装，正在安装...
    pip install pyinstaller
    if %errorlevel% neq 0 (
        echo 错误: PyInstaller安装失败
        pause
        exit /b 1
    )
)

echo PyInstaller已准备就绪

REM 检查必要文件
if not exist main.py (
    echo 错误: 未找到main.py文件
    pause
    exit /b 1
)

if not exist favicon.ico (
    echo 错误: 未找到favicon.ico文件
    pause
    exit /b 1
)

echo 正在打包DateTool应用程序...
echo 这可能需要几分钟时间，请耐心等待...

REM 使用PyInstaller打包
pyinstaller ^
    --onefile ^
    --windowed ^
    --icon=favicon.ico ^
    --add-data "config.json;." ^
    --add-data "chart_configurations.json;." ^
    --name "DateTool" ^
    main.py

REM 检查打包结果
if %errorlevel% equ 0 (
    echo ========================================
    echo ✅ 打包成功完成！
    echo ========================================
    echo 可执行文件位置:
    echo %cd%\dist\DateTool.exe
    echo.
    echo 💡 首次运行可能需要几秒钟来解压资源
    echo 💡 程序图标已设置为favicon.ico
) else (
    echo ========================================
    echo ❌ 打包失败！
    echo ========================================
    echo 请检查上面的错误信息
)

pause