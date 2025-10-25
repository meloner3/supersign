"""
Redis管理模块 - 存储和检索信号状态
"""
import redis
import json
import logging
from typing import Optional, Dict
import config

logger = logging.getLogger(__name__)


class RedisManager:
    """Redis管理器"""
    
    def __init__(self):
        """初始化Redis连接"""
        try:
            self.redis_client = redis.Redis(
                host=config.REDIS_HOST,
                port=config.REDIS_PORT,
                password=config.REDIS_PASSWORD,
                db=config.REDIS_DB,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5
            )
            # 测试连接
            self.redis_client.ping()
            logger.info("Redis连接成功")
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            raise
    
    def _get_key(self, symbol: str) -> str:
        """
        生成Redis键名
        
        Args:
            symbol: 交易对符号（例如 BTCUSDT）
            
        Returns:
            Redis键名
        """
        return f"{config.REDIS_KEY_PREFIX}{symbol}"
    
    def get_signal(self, symbol: str) -> Optional[Dict]:
        """
        获取交易对的当前信号状态
        
        Args:
            symbol: 交易对符号
            
        Returns:
            信号状态字典，不存在返回None
        """
        try:
            key = self._get_key(symbol)
            data = self.redis_client.get(key)
            
            if data:
                return json.loads(data)
            return None
            
        except Exception as e:
            logger.error(f"获取 {symbol} 信号状态失败: {e}")
            return None
    
    def set_signal(self, symbol: str, signal_data: Dict) -> bool:
        """
        设置交易对的信号状态
        
        Args:
            symbol: 交易对符号
            signal_data: 信号数据字典，包含 signal_type, price, timestamp 等
            
        Returns:
            是否设置成功
        """
        try:
            key = self._get_key(symbol)
            data = json.dumps(signal_data)
            
            # 设置键值，并设置过期时间
            self.redis_client.setex(
                key,
                config.REDIS_SIGNAL_EXPIRE,
                data
            )
            
            logger.debug(f"设置 {symbol} 信号状态: {signal_data.get('signal_type', 'NONE')}")
            return True
            
        except Exception as e:
            logger.error(f"设置 {symbol} 信号状态失败: {e}")
            return False
    
    def delete_signal(self, symbol: str) -> bool:
        """
        删除交易对的信号状态
        
        Args:
            symbol: 交易对符号
            
        Returns:
            是否删除成功
        """
        try:
            key = self._get_key(symbol)
            self.redis_client.delete(key)
            logger.debug(f"删除 {symbol} 信号状态")
            return True
            
        except Exception as e:
            logger.error(f"删除 {symbol} 信号状态失败: {e}")
            return False
    
    def is_signal_changed(self, symbol: str, new_signal_type: str) -> bool:
        """
        检查信号是否发生变化
        
        Args:
            symbol: 交易对符号
            new_signal_type: 新的信号类型 ('LONG', 'SHORT', 'NONE')
            
        Returns:
            信号是否变化
        """
        old_signal = self.get_signal(symbol)
        
        # 如果没有旧信号，且新信号不是NONE，则认为是变化
        if old_signal is None:
            return new_signal_type != 'NONE'
        
        # 比较信号类型
        old_signal_type = old_signal.get('signal_type', 'NONE')
        return old_signal_type != new_signal_type
    
    def get_all_signals(self) -> Dict[str, Dict]:
        """
        获取所有存储的信号
        
        Returns:
            所有信号的字典，键为交易对符号
        """
        try:
            pattern = f"{config.REDIS_KEY_PREFIX}*"
            keys = self.redis_client.keys(pattern)
            
            signals = {}
            for key in keys:
                data = self.redis_client.get(key)
                if data:
                    # 从键名提取交易对符号
                    symbol = key.replace(config.REDIS_KEY_PREFIX, '')
                    signals[symbol] = json.loads(data)
            
            return signals
            
        except Exception as e:
            logger.error(f"获取所有信号失败: {e}")
            return {}
    
    def clear_all_signals(self) -> bool:
        """
        清除所有信号（谨慎使用）
        
        Returns:
            是否清除成功
        """
        try:
            pattern = f"{config.REDIS_KEY_PREFIX}*"
            keys = self.redis_client.keys(pattern)
            
            if keys:
                self.redis_client.delete(*keys)
                logger.info(f"清除了 {len(keys)} 个信号")
            
            return True
            
        except Exception as e:
            logger.error(f"清除所有信号失败: {e}")
            return False
    
    def close(self):
        """关闭Redis连接"""
        try:
            self.redis_client.close()
            logger.info("Redis连接已关闭")
        except Exception as e:
            logger.error(f"关闭Redis连接失败: {e}")


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO, format=config.LOG_FORMAT)
    
    try:
        rm = RedisManager()
        
        # 测试设置信号
        test_symbol = "BTCUSDT"
        test_signal = {
            'signal_type': 'LONG',
            'price': 50000.0,
            'timestamp': 1234567890,
            'indicators': {
                'ema': 49000,
                'supertrend': 48000
            }
        }
        
        print(f"设置信号: {rm.set_signal(test_symbol, test_signal)}")
        
        # 测试获取信号
        signal = rm.get_signal(test_symbol)
        print(f"获取信号: {signal}")
        
        # 测试信号变化检测
        print(f"信号未变化: {rm.is_signal_changed(test_symbol, 'LONG')}")
        print(f"信号已变化: {rm.is_signal_changed(test_symbol, 'SHORT')}")
        
        # 测试获取所有信号
        all_signals = rm.get_all_signals()
        print(f"所有信号数量: {len(all_signals)}")
        
        # 清理测试数据
        rm.delete_signal(test_symbol)
        print("测试完成，已清理测试数据")
        
        rm.close()
        
    except Exception as e:
        print(f"测试失败: {e}")

