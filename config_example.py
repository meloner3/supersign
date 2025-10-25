"""
配置文件示例 - 复制此文件为 config.py 并填写你的配置
"""

# ==================== 币安API配置 ====================
# 注意：获取公开K线数据不需要API密钥，可以留空
BINANCE_API_KEY = ""
BINANCE_API_SECRET = ""

# ==================== Telegram配置 ====================
# 必须配置：从 @BotFather 获取Bot Token
TELEGRAM_BOT_TOKEN = "123456789:ABCdefGHIjklMNOpqrsTUVwxyz"  # 示例格式

# 必须配置：你的群组Chat ID（可以是负数）
TELEGRAM_CHAT_ID = "-1001234567890"  # 示例格式

# 可选配置：话题ID（如果群组启用了话题功能）
TELEGRAM_THREAD_ID = None  # 不使用话题时设为None，使用时填写数字，例如: 123

# ==================== Redis配置 ====================
REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_PASSWORD = None  # 如果Redis设置了密码，填写字符串，例如 "your_password"
REDIS_DB = 0
REDIS_KEY_PREFIX = "crypto_signal:"
REDIS_SIGNAL_EXPIRE = 86400  # 24小时

# ==================== 技术指标参数 ====================
# 超级趋势参数
SUPERTREND_PERIOD = 10
SUPERTREND_MULTIPLIER = 3

# 布林带参数
BOLLINGER_PERIOD = 20
BOLLINGER_STD = 2

# EMA参数
EMA_PERIOD = 60

# ==================== K线数据配置 ====================
TIMEFRAME = "15m"  # 支持: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d
KLINE_LIMIT = 100

# ==================== 信号过滤参数 ====================
VOLUME_MULTIPLIER = 1.2  # 成交量需要大于平均值的倍数
VOLUME_PERIOD = 20

BB_WIDTH_MULTIPLIER = 0.5  # 布林带宽度需要大于平均值的倍数
BB_WIDTH_PERIOD = 20

CONFIRMATION_BARS = 2  # 多周期确认K线数量

# ==================== 监控配置 ====================
QUOTE_CURRENCY = "USDT"
MIN_VOLUME_24H = 100000  # 最小24小时成交量（USDT）
SCAN_INTERVAL_MINUTES = 15

# ==================== 日志配置 ====================
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# ==================== 其他配置 ====================
MAX_CONCURRENT_REQUESTS = 10
REQUEST_TIMEOUT = 30

