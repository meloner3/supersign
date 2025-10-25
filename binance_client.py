"""
币安API客户端 - 直接使用币安REST API获取交易对列表和K线数据
"""
import requests
import logging
from typing import List, Dict, Optional
import time
import config

logger = logging.getLogger(__name__)


class BinanceClient:
    """币安API客户端 - 直接使用REST API"""
    
    # 币安API基础URL
    BASE_URL = "https://api.binance.com"
    
    # 时间周期映射
    TIMEFRAME_MAP = {
        '1m': '1m',
        '3m': '3m',
        '5m': '5m',
        '15m': '15m',
        '30m': '30m',
        '1h': '1h',
        '2h': '2h',
        '4h': '4h',
        '6h': '6h',
        '8h': '8h',
        '12h': '12h',
        '1d': '1d',
        '3d': '3d',
        '1w': '1w',
        '1M': '1M'
    }
    
    def __init__(self):
        """初始化币安客户端"""
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0'
        })
        logger.info("币安客户端初始化成功")
    
    def _request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """
        发送HTTP请求
        
        Args:
            endpoint: API端点
            params: 请求参数
            
        Returns:
            响应数据，失败返回None
        """
        try:
            url = f"{self.BASE_URL}{endpoint}"
            response = self.session.get(
                url, 
                params=params, 
                timeout=config.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.debug(f"请求失败 {endpoint}: {e}")
            return None
    
    def get_usdt_pairs(self) -> List[str]:
        """
        获取所有USDT交易对
        
        Returns:
            交易对列表，例如 ['BTCUSDT', 'ETHUSDT', ...]
        """
        try:
            # 获取交易所信息
            data = self._request('/api/v3/exchangeInfo')
            
            if not data:
                logger.error("获取交易所信息失败")
                return []
            
            # 筛选USDT交易对
            usdt_pairs = []
            for symbol_info in data.get('symbols', []):
                if (symbol_info['quoteAsset'] == config.QUOTE_CURRENCY and 
                    symbol_info['status'] == 'TRADING' and
                    symbol_info.get('isSpotTradingAllowed', False)):
                    usdt_pairs.append(symbol_info['symbol'])
            
            logger.info(f"获取到 {len(usdt_pairs)} 个USDT交易对")
            return sorted(usdt_pairs)
            
        except Exception as e:
            logger.error(f"获取USDT交易对失败: {e}")
            return []
    
    def get_24h_volume(self, symbol: str) -> Optional[float]:
        """
        获取24小时成交量（USDT）
        
        Args:
            symbol: 交易对符号，例如 'BTCUSDT'
            
        Returns:
            24小时成交量（USDT），失败返回None
        """
        try:
            data = self._request('/api/v3/ticker/24hr', {'symbol': symbol})
            
            if data:
                # quoteVolume是以计价货币（USDT）计算的成交量
                return float(data.get('quoteVolume', 0))
            return None
            
        except Exception as e:
            logger.debug(f"获取 {symbol} 24小时成交量失败: {e}")
            return None
    
    def get_klines(self, symbol: str, timeframe: str = None, limit: int = None) -> Optional[List[Dict]]:
        """
        获取K线数据
        
        Args:
            symbol: 交易对符号，例如 'BTCUSDT'
            timeframe: K线周期，默认使用配置文件中的值
            limit: 获取数量，默认使用配置文件中的值
            
        Returns:
            K线数据列表，每个元素包含 timestamp, open, high, low, close, volume
            失败返回None
        """
        if timeframe is None:
            timeframe = config.TIMEFRAME
        if limit is None:
            limit = config.KLINE_LIMIT
        
        # 转换时间周期格式
        interval = self.TIMEFRAME_MAP.get(timeframe, '15m')
        
        try:
            params = {
                'symbol': symbol,
                'interval': interval,
                'limit': limit
            }
            
            data = self._request('/api/v3/klines', params)
            
            if not data:
                return None
            
            # 转换为字典格式
            # 币安K线数据格式: [开盘时间, 开盘价, 最高价, 最低价, 收盘价, 成交量, ...]
            klines = []
            for candle in data:
                klines.append({
                    'timestamp': candle[0],
                    'open': float(candle[1]),
                    'high': float(candle[2]),
                    'low': float(candle[3]),
                    'close': float(candle[4]),
                    'volume': float(candle[5])
                })
            
            return klines
            
        except Exception as e:
            logger.error(f"获取 {symbol} K线数据失败: {e}")
            return None
    
    def filter_by_volume(self, symbols: List[str]) -> List[str]:
        """
        根据24小时成交量过滤交易对
        
        Args:
            symbols: 交易对列表
            
        Returns:
            过滤后的交易对列表
        """
        filtered_symbols = []
        
        for symbol in symbols:
            volume = self.get_24h_volume(symbol)
            if volume and volume >= config.MIN_VOLUME_24H:
                filtered_symbols.append(symbol)
            # 避免请求过快
            time.sleep(0.05)
        
        logger.info(f"成交量过滤: {len(symbols)} -> {len(filtered_symbols)} 个交易对")
        return filtered_symbols


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO, format=config.LOG_FORMAT)
    
    client = BinanceClient()
    
    # 测试获取交易对
    pairs = client.get_usdt_pairs()
    print(f"\nUSDT交易对数量: {len(pairs)}")
    print(f"前10个交易对: {pairs[:10]}")
    
    # 测试获取K线
    if pairs:
        test_symbol = pairs[0]
        print(f"\n测试获取 {test_symbol} K线数据...")
        klines = client.get_klines(test_symbol)
        if klines:
            print(f"✓ 获取成功，共 {len(klines)} 根K线")
            print(f"最新K线:")
            print(f"  时间: {klines[-1]['timestamp']}")
            print(f"  收盘价: {klines[-1]['close']}")
            print(f"  成交量: {klines[-1]['volume']}")
        else:
            print("✗ 获取K线失败")
    
    # 测试获取24小时成交量
    if pairs:
        test_symbol = pairs[0]
        print(f"\n测试获取 {test_symbol} 24小时成交量...")
        volume = client.get_24h_volume(test_symbol)
        if volume:
            print(f"✓ 24小时成交量: {volume:,.2f} USDT")
        else:
            print("✗ 获取成交量失败")

