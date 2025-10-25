"""
主程序 - 信号监控系统
"""
import logging
import time
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
import config
from binance_client import BinanceClient
from signal_generator import SignalGenerator
from redis_manager import RedisManager
from telegram_bot import TelegramBot

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('signal_monitor.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


class SignalMonitor:
    """信号监控系统"""
    
    def __init__(self):
        """初始化监控系统"""
        logger.info("=" * 60)
        logger.info("初始化信号监控系统...")
        
        try:
            # 初始化各个模块
            self.binance_client = BinanceClient()
            self.redis_manager = RedisManager()
            self.telegram_bot = TelegramBot()
            
            # 统计数据
            self.stats = {
                'total_scans': 0,
                'total_signals': 0,
                'long_signals': 0,
                'short_signals': 0
            }
            
            logger.info("信号监控系统初始化成功")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            raise
    
    def scan_market(self):
        """扫描市场并生成信号"""
        try:
            scan_start_time = time.time()
            logger.info("=" * 60)
            logger.info(f"开始扫描市场 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 1. 获取所有USDT交易对
            symbols = self.binance_client.get_usdt_pairs()
            if not symbols:
                logger.warning("未获取到交易对，跳过本次扫描")
                return
            
            logger.info(f"获取到 {len(symbols)} 个USDT交易对")
            
            # 2. 根据24小时成交量过滤
            logger.info(f"开始过滤成交量（最小: {config.MIN_VOLUME_24H} USDT）...")
            filtered_symbols = self.binance_client.filter_by_volume(symbols)
            
            if not filtered_symbols:
                logger.warning("过滤后没有符合条件的交易对")
                return
            
            logger.info(f"过滤后剩余 {len(filtered_symbols)} 个交易对")
            
            # 3. 遍历每个交易对，分析信号
            new_signals_count = 0
            
            for i, symbol in enumerate(filtered_symbols, 1):
                try:
                    # 显示进度
                    if i % 10 == 0 or i == len(filtered_symbols):
                        logger.info(f"进度: {i}/{len(filtered_symbols)} ({i*100//len(filtered_symbols)}%)")
                    
                    # 获取K线数据
                    klines = self.binance_client.get_klines(symbol)
                    if not klines:
                        logger.debug(f"{symbol}: 获取K线失败，跳过")
                        continue
                    
                    # 分析信号
                    signal_type, indicators = SignalGenerator.analyze_symbol(klines)
                    
                    # 检查信号是否变化
                    if self.redis_manager.is_signal_changed(symbol, signal_type):
                        # 信号发生变化
                        if signal_type != 'NONE':
                            # 有新的做多或做空信号
                            logger.info(f"🔔 {symbol}: 新{signal_type}信号")
                            
                            # 发送Telegram通知
                            current_price = indicators.get('close', 0)
                            success = self.telegram_bot.send_signal(
                                symbol, 
                                signal_type, 
                                current_price, 
                                indicators
                            )
                            
                            if success:
                                new_signals_count += 1
                                self.stats['total_signals'] += 1
                                if signal_type == 'LONG':
                                    self.stats['long_signals'] += 1
                                elif signal_type == 'SHORT':
                                    self.stats['short_signals'] += 1
                        
                        # 更新Redis中的信号状态
                        signal_data = {
                            'signal_type': signal_type,
                            'price': indicators.get('close', 0),
                            'timestamp': int(time.time()),
                            'indicators': {
                                'ema': indicators.get('ema', 0),
                                'supertrend': indicators.get('supertrend', 0),
                                'bb_upper': indicators.get('bb_upper', 0),
                                'bb_middle': indicators.get('bb_middle', 0),
                                'bb_lower': indicators.get('bb_lower', 0),
                                'bb_bandwidth': indicators.get('bb_bandwidth', 0)
                            }
                        }
                        self.redis_manager.set_signal(symbol, signal_data)
                    
                    # 避免请求过快
                    time.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"{symbol}: 分析失败 - {e}")
                    continue
            
            # 4. 扫描完成统计
            scan_duration = time.time() - scan_start_time
            self.stats['total_scans'] += 1
            
            logger.info("=" * 60)
            logger.info(f"扫描完成！")
            logger.info(f"耗时: {scan_duration:.2f}秒")
            logger.info(f"本次新信号: {new_signals_count}")
            logger.info(f"累计扫描次数: {self.stats['total_scans']}")
            logger.info(f"累计信号总数: {self.stats['total_signals']}")
            logger.info(f"  - 做多: {self.stats['long_signals']}")
            logger.info(f"  - 做空: {self.stats['short_signals']}")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"扫描市场时发生错误: {e}")
            # 发送错误通知
            self.telegram_bot.send_error(f"扫描市场失败: {str(e)}")
    
    def send_startup_notification(self):
        """发送启动通知"""
        try:
            self.telegram_bot.send_startup()
        except Exception as e:
            logger.error(f"发送启动通知失败: {e}")
    
    def run(self):
        """运行监控系统"""
        try:
            # 发送启动通知
            self.send_startup_notification()
            
            # 立即执行一次扫描
            logger.info("执行首次市场扫描...")
            self.scan_market()
            
            # 创建调度器
            scheduler = BlockingScheduler()
            
            # 添加定时任务 - 每15分钟执行一次
            # 在每小时的第0、15、30、45分钟执行
            scheduler.add_job(
                self.scan_market,
                CronTrigger(minute='0,15,30,45'),
                id='market_scan',
                name='市场扫描任务',
                max_instances=1
            )
            
            logger.info(f"调度器已启动，将在每小时的第0、15、30、45分钟执行扫描")
            logger.info("按 Ctrl+C 停止程序")
            
            # 启动调度器
            scheduler.start()
            
        except KeyboardInterrupt:
            logger.info("收到停止信号，正在关闭...")
        except Exception as e:
            logger.error(f"运行时发生错误: {e}")
            self.telegram_bot.send_error(f"系统运行错误: {str(e)}")
        finally:
            # 清理资源
            self.cleanup()
    
    def cleanup(self):
        """清理资源"""
        try:
            logger.info("正在清理资源...")
            self.redis_manager.close()
            logger.info("资源清理完成")
        except Exception as e:
            logger.error(f"清理资源时发生错误: {e}")


def main():
    """主函数"""
    try:
        # 创建监控系统实例
        monitor = SignalMonitor()
        
        # 运行监控系统
        monitor.run()
        
    except Exception as e:
        logger.error(f"程序启动失败: {e}")
        raise


if __name__ == "__main__":
    main()

