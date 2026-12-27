@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1

echo ========================================
echo   你好阿乐  第一次安装
echo ========================================
echo.

call :find_python
if defined PY goto :have_python

echo 没有找到 Python 3.11 或 3.12，正在尝试自动安装 Python 3.12 ...
echo 请保持联网。如果弹出是否允许更改，请选择“是”。
echo.

where winget >nul 2>nul
if not errorlevel 1 (
    echo 正在通过系统安装组件安装 Python...
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
)

call :refresh_path
call :find_python
if defined PY goto :have_python

echo 正在下载 Python 安装包...
set "PYSETUP=%TEMP%\hellobuddy-python-3.12.10-amd64.exe"
powershell -NoProfile -Command "try { Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $env:TEMP\hellobuddy-python-3.12.10-amd64.exe } catch { exit 1 }"
if exist "%PYSETUP%" (
    echo 正在安装 Python，请稍等...
    "%PYSETUP%" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_pip=1 Include_test=0
)

call :refresh_path
call :find_python
if defined PY goto :have_python

echo.
echo 自动安装没有成功。请手动安装 Python：
echo 1. 打开 https://www.python.org/downloads/
echo 2. 下载 Windows 版 Python 3.12
echo 3. 安装时勾选 Add python.exe to PATH
echo 4. 装好后关闭本窗口，再双击 setup.bat
pause
exit /b 1

:have_python
echo 已找到 Python。
%PY% -c "import sys; raise SystemExit(0 if sys.version_info[:2] in [(3,11),(3,12)] else 1)"
if errorlevel 1 (
    echo 当前 Python 不是 3.11 或 3.12。请安装这两个版本之一。
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] 正在创建运行环境...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo 创建运行环境失败。
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"
echo [2/4] 正在安装程序，第一次可能需要几分钟，请保持联网...
python -m pip install -U pip
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo 国内镜像失败，改用默认源再试一次...
    python -m pip install -r requirements.txt
)
if errorlevel 1 (
    echo 安装失败。请把窗口里的文字拍照发给懂电脑的家人。
    pause
    exit /b 1
)

echo [3/4] 正在准备语音识别模型。失败也不影响打字使用。
python -m app.main --download-models

echo [4/4] 首次设置：密钥、孩子档案、家长密码
python -m app.main --setup
if errorlevel 1 (
    echo 设置没有完成。可以再次双击 setup.bat。
    pause
    exit /b 1
)

echo.
echo 安装完成。以后请双击 run.bat。
pause
exit /b 0

:refresh_path
set "PATH=%LocalAppData%\Programs\Python\Python312;%LocalAppData%\Programs\Python\Python312\Scripts;%LocalAppData%\Programs\Python\Python311;%LocalAppData%\Programs\Python\Python311\Scripts;%ProgramFiles%\Python312;%ProgramFiles%\Python312\Scripts;%ProgramFiles%\Python311;%ProgramFiles%\Python311\Scripts;%PATH%"
goto :eof

:find_python
set "PY="
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PY=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PY=%LocalAppData%\Programs\Python\Python311\python.exe"
if not defined PY if exist "%ProgramFiles%\Python312\python.exe" set "PY=%ProgramFiles%\Python312\python.exe"
if not defined PY if exist "%ProgramFiles%\Python311\python.exe" set "PY=%ProgramFiles%\Python311\python.exe"
if not defined PY where py >nul 2>nul && py -3.12 -c "import sys" >nul 2>nul && set "PY=py -3.12"
if not defined PY where py >nul 2>nul && py -3.11 -c "import sys" >nul 2>nul && set "PY=py -3.11"
if not defined PY where python >nul 2>nul && python -c "import sys; raise SystemExit(0 if sys.version_info[:2] in [(3,11),(3,12)] else 1)" >nul 2>nul && set "PY=python"
goto :eof
