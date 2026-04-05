# DateTool 打包脚本 - PowerShell版本

Write-Host "========================================" -ForegroundColor Green
Write-Host "DateTool 应用程序打包工具" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

# 检查Python是否可用
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python 可用: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ 错误: 未找到Python，请确保已安装Python并添加到PATH环境变量" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

# 安装PyInstaller（如果未安装）
Write-Host "正在检查PyInstaller..." -ForegroundColor Yellow
$pyinstallerExists = pip show pyinstaller 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "PyInstaller未安装，正在安装..." -ForegroundColor Yellow
    pip install pyinstaller
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ 错误: PyInstaller安装失败" -ForegroundColor Red
        Read-Host "按回车键退出"
        exit 1
    }
}
Write-Host "✓ PyInstaller已准备就绪" -ForegroundColor Green

# 检查必要文件
if (!(Test-Path "main.py")) {
    Write-Host "❌ 错误: 未找到main.py文件" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

if (!(Test-Path "favicon.ico")) {
    Write-Host "❌ 错误: 未找到favicon.ico文件" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

Write-Host "正在打包DateTool应用程序..." -ForegroundColor Yellow
Write-Host "这可能需要几分钟时间，请耐心等待..." -ForegroundColor Yellow

# 使用PyInstaller打包
pyinstaller `
    --onefile `
    --windowed `
    --icon=favicon.ico `
    --add-data "config.json;." `
    --add-data "chart_configurations.json;." `
    --name "DateTool" `
    main.py

# 检查打包结果
if ($LASTEXITCODE -eq 0) {
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "✅ 打包成功完成！" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "可执行文件位置:" -ForegroundColor Cyan
    Write-Host "$((Get-Location).Path)\dist\DateTool.exe" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "💡 首次运行可能需要几秒钟来解压资源" -ForegroundColor Yellow
    Write-Host "💡 程序图标已设置为favicon.ico" -ForegroundColor Yellow
} else {
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "❌ 打包失败！" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "请检查上面的错误信息" -ForegroundColor Red
}

Read-Host "按回车键退出"