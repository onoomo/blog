@echo off
chcp 65001 >nul
echo ============================================================
echo   Tulpa之家离线工具 - 一键打包成 exe
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [错误] 未检测到 Python，请先安装 Python 3.8+ 并勾选 "Add Python to PATH"。
  echo        下载地址: https://www.python.org/downloads/
  pause
  exit /b 1
)

echo [1/3] 安装打包依赖...
python -m pip install --quiet pyinstaller requests beautifulsoup4
if errorlevel 1 (
  echo [错误] 依赖安装失败，请检查网络后重试。
  pause
  exit /b 1
)

echo [2/3] 打包中（约 1-3 分钟）...
python -m PyInstaller --onefile --windowed --clean --name "Tulpa离线工具" "离线工具.py"
if errorlevel 1 (
  echo [错误] 打包失败。
  pause
  exit /b 1
)

echo [3/3] 完成！
echo.
echo   exe 位置: dist\Tulpa离线工具.exe
echo   把这个 exe 复制到任意文件夹即可单独使用。
echo   首次使用请在该文件夹新建 token.txt 存放 GitHub token。
echo.
pause
