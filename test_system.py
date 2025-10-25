"""
系统测试脚本 - 测试各个模块是否正常工作
"""
import logging
import sys

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def test_imports():
    """测试依赖包导入"""
    logger.info("=" * 60)
    logger.info("测试1: 检查依赖包...")
    
    required_packages = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'redis': 'redis',
        'requests': 'requests',
        'apscheduler': 'APScheduler'
    }
    
    all_ok = True
    for package, display_name in required_packages.items():
        try:
            __import__(package)
            logger.info(f"  ✓ {display_name}")
        except ImportError:
            logger.error(f"  ✗ {display_name} - 未安装")
            all_ok = False
    
    return all_ok


def test_config():
    """测试配置文件"""
    logger.info("=" * 60)
    logger.info("测试2: 检查配置文件...")
    
    try:
        import config
        logger.info("  ✓ config.py 存在")
        
        # 检查关键配置
        if config.TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
            logger.warning("  ⚠ Telegram Bot Token 未配置")
        else:
            logger.info("  ✓ Telegram Bot Token 已配置")
        
        if config.TELEGRAM_CHAT_ID == "YOUR_CHAT_ID_HERE":
            logger.warning("  ⚠ Telegram Chat ID 未配置")
        else:
            logger.info("  ✓ Telegram Chat ID 已配置")
        
        logger.info(f"  ✓ Redis配置: {config.REDIS_HOST}:{config.REDIS_PORT}")
        logger.info(f"  ✓ K线周期: {config.TIMEFRAME}")
        logger.info(f"  ✓ 扫描间隔: {config.SCAN_INTERVAL_MINUTES}分钟")
        
        return True
        
    except Exception as e:
        logger.error(f"  ✗ 配置文件错误: {e}")
        return False


def test_redis():
    """测试Redis连接"""
    logger.info("=" * 60)
    logger.info("测试3: 检查Redis连接...")
    
    try:
        from redis_manager import RedisManager
        rm = RedisManager()
        logger.info("  ✓ Redis连接成功")
        
        # 测试读写
        test_key = "test_system_check"
        rm.redis_client.set(test_key, "test_value")
        value = rm.redis_client.get(test_key)
        rm.redis_client.delete(test_key)
        
        if value == "test_value":
            logger.info("  ✓ Redis读写正常")
        
        rm.close()
        return True
        
    except Exception as e:
        logger.error(f"  ✗ Redis连接失败: {e}")
        logger.error("  提示: 请确保Redis服务正在运行")
        return False


def test_binance():
    """测试币安API"""
    logger.info("=" * 60)
    logger.info("测试4: 检查币安API...")
    
    try:
        from binance_client import BinanceClient
        client = BinanceClient()
        logger.info("  ✓ 币安客户端初始化成功")
        
        # 测试获取交易对
        pairs = client.get_usdt_pairs()
        if pairs and len(pairs) > 0:
            logger.info(f"  ✓ 获取到 {len(pairs)} 个USDT交易对")
            logger.info(f"  示例: {pairs[:3]}")
        else:
            logger.warning("  ⚠ 未获取到交易对")
            return False
        
        # 测试获取K线
        test_symbol = pairs[0]
        klines = client.get_klines(test_symbol, limit=10)
        if klines and len(klines) > 0:
            logger.info(f"  ✓ 获取K线数据成功 ({test_symbol})")
            logger.info(f"  最新价格: {klines[-1]['close']}")
        else:
            logger.warning("  ⚠ 获取K线数据失败")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"  ✗ 币安API测试失败: {e}")
        return False


def test_indicators():
    """测试技术指标计算"""
    logger.info("=" * 60)
    logger.info("测试5: 检查技术指标计算...")
    
    try:
        from binance_client import BinanceClient
        from indicators import TechnicalIndicators
        
        # 获取真实K线数据
        client = BinanceClient()
        pairs = client.get_usdt_pairs()
        if not pairs:
            logger.error("  ✗ 无法获取交易对")
            return False
        
        test_symbol = pairs[0]
        klines = client.get_klines(test_symbol)
        
        if not klines:
            logger.error("  ✗ 无法获取K线数据")
            return False
        
        # 计算指标
        df = TechnicalIndicators.calculate_all_indicators(klines)
        
        if df is not None and not df.empty:
            logger.info(f"  ✓ 技术指标计算成功 ({test_symbol})")
            
            latest = TechnicalIndicators.get_latest_values(df)
            logger.info(f"  当前价格: {latest.get('close', 0):.2f}")
            logger.info(f"  EMA60: {latest.get('ema', 0):.2f}")
            logger.info(f"  超级趋势: {latest.get('supertrend', 0):.2f}")
            logger.info(f"  布林带中轨: {latest.get('bb_middle', 0):.2f}")
            
            return True
        else:
            logger.error("  ✗ 指标计算失败")
            return False
        
    except Exception as e:
        logger.error(f"  ✗ 技术指标测试失败: {e}")
        return False


def test_signal_generator():
    """测试信号生成"""
    logger.info("=" * 60)
    logger.info("测试6: 检查信号生成...")
    
    try:
        from binance_client import BinanceClient
        from signal_generator import SignalGenerator
        
        # 获取真实数据
        client = BinanceClient()
        pairs = client.get_usdt_pairs()
        if not pairs:
            logger.error("  ✗ 无法获取交易对")
            return False
        
        test_symbol = pairs[0]
        klines = client.get_klines(test_symbol)
        
        if not klines:
            logger.error("  ✗ 无法获取K线数据")
            return False
        
        # 生成信号
        signal_type, indicators = SignalGenerator.analyze_symbol(klines)
        
        logger.info(f"  ✓ 信号生成成功 ({test_symbol})")
        logger.info(f"  信号类型: {signal_type}")
        
        return True
        
    except Exception as e:
        logger.error(f"  ✗ 信号生成测试失败: {e}")
        return False


def test_telegram():
    """测试Telegram（不实际发送消息）"""
    logger.info("=" * 60)
    logger.info("测试7: 检查Telegram配置...")
    
    try:
        from telegram_bot import TelegramBot
        import config
        
        bot = TelegramBot()
        logger.info("  ✓ Telegram Bot初始化成功")
        
        if config.TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
            logger.warning("  ⚠ Bot Token未配置，跳过实际发送测试")
            return True
        
        if config.TELEGRAM_CHAT_ID == "YOUR_CHAT_ID_HERE":
            logger.warning("  ⚠ Chat ID未配置，跳过实际发送测试")
            return True
        
        logger.info("  ✓ Telegram配置完整")
        logger.info("  提示: 如需测试实际发送，请运行 python telegram_bot.py")
        
        return True
        
    except Exception as e:
        logger.error(f"  ✗ Telegram测试失败: {e}")
        return False


def main():
    """主测试函数"""
    logger.info("\n")
    logger.info("=" * 60)
    logger.info("加密货币信号监控系统 - 系统测试")
    logger.info("=" * 60)
    logger.info("\n")
    
    results = []
    
    # 运行所有测试
    results.append(("依赖包", test_imports()))
    results.append(("配置文件", test_config()))
    results.append(("Redis连接", test_redis()))
    results.append(("币安API", test_binance()))
    results.append(("技术指标", test_indicators()))
    results.append(("信号生成", test_signal_generator()))
    results.append(("Telegram", test_telegram()))
    
    # 显示测试结果
    logger.info("\n")
    logger.info("=" * 60)
    logger.info("测试结果汇总")
    logger.info("=" * 60)
    
    all_passed = True
    for test_name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        logger.info(f"{test_name:12} : {status}")
        if not result:
            all_passed = False
    
    logger.info("=" * 60)
    
    if all_passed:
        logger.info("\n✓ 所有测试通过！系统可以正常运行。")
        logger.info("运行 'python main.py' 启动监控系统\n")
        return 0
    else:
        logger.error("\n✗ 部分测试失败，请检查上述错误信息。\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())

