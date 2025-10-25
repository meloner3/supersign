@echo off
chcp 65001 >nul
echo ================================
echo 加密货币信号监控系统
echo ================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

REM 检查Redis是否运行
redis-cli ping >nul 2>&1
if errorlevel 1 (
    echo 警告: Redis未运行，请确保Redis服务已启动
) else (
    echo √ Redis运行正常
)

REM 检查依赖是否安装
echo.
echo 检查依赖...
python -c "import ccxt" >nul 2>&1
if errorlevel 1 (
    echo 依赖未安装，正在安装...
    pip install -r requirements.txt
) else (
    echo √ 依赖已安装
)

REM 检查配置文件
echo.
if not exist "config.py" (
    echo 错误: 未找到config.py配置文件
    echo 请复制config_example.py为config.py并填写配置
    pause
    exit /b 1
) else (
    echo √ 配置文件存在
)

REM 启动程序
echo.
echo ================================
echo 正在启动监控系统...
echo 按 Ctrl+C 停止程序
echo ================================
echo.

python main.py
pause

