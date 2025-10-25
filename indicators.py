"""
技术指标计算模块 - 超级趋势、布林带、EMA
不依赖pandas-ta，自己实现所有指标
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional
import config

logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """技术指标计算器 - 纯Python实现"""
    
    @staticmethod
    def klines_to_dataframe(klines: List[Dict]) -> pd.DataFrame:
        """
        将K线数据转换为DataFrame
        
        Args:
            klines: K线数据列表
            
        Returns:
            包含OHLCV数据的DataFrame
        """
        df = pd.DataFrame(klines)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)
        
        # 确保数据类型正确
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, period: int) -> pd.Series:
        """
        计算ATR (Average True Range)
        
        Args:
            df: 包含OHLC数据的DataFrame
            period: ATR周期
            
        Returns:
            ATR序列
        """
        high = df['high']
        low = df['low']
        close = df['close']
        
        # 计算True Range
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # 计算ATR (使用EMA平滑)
        atr = tr.ewm(span=period, adjust=False).mean()
        
        return atr
    
    @staticmethod
    def calculate_supertrend(df: pd.DataFrame, 
                            period: int = None, 
                            multiplier: float = None) -> pd.DataFrame:
        """
        计算超级趋势指标
        
        Args:
            df: 包含OHLC数据的DataFrame
            period: ATR周期
            multiplier: ATR倍数
            
        Returns:
            添加了超级趋势列的DataFrame
        """
        if period is None:
            period = config.SUPERTREND_PERIOD
        if multiplier is None:
            multiplier = config.SUPERTREND_MULTIPLIER
        
        # 计算ATR
        atr = TechnicalIndicators.calculate_atr(df, period)
        
        # 计算基础线
        hl_avg = (df['high'] + df['low']) / 2
        
        # 计算上下轨
        upper_band = hl_avg + (multiplier * atr)
        lower_band = hl_avg - (multiplier * atr)
        
        # 初始化超级趋势
        supertrend = pd.Series(index=df.index, dtype=float)
        direction = pd.Series(index=df.index, dtype=float)
        
        # 第一个值
        supertrend.iloc[0] = lower_band.iloc[0]
        direction.iloc[0] = 1
        
        # 计算超级趋势
        for i in range(1, len(df)):
            curr_close = df['close'].iloc[i]
            prev_supertrend = supertrend.iloc[i-1]
            prev_direction = direction.iloc[i-1]
            
            # 更新上下轨
            if curr_close > prev_supertrend and prev_direction == 1:
                supertrend.iloc[i] = lower_band.iloc[i]
                direction.iloc[i] = 1
            elif curr_close < prev_supertrend and prev_direction == -1:
                supertrend.iloc[i] = upper_band.iloc[i]
                direction.iloc[i] = -1
            elif prev_direction == 1 and curr_close <= lower_band.iloc[i]:
                supertrend.iloc[i] = upper_band.iloc[i]
                direction.iloc[i] = -1
            elif prev_direction == -1 and curr_close >= upper_band.iloc[i]:
                supertrend.iloc[i] = lower_band.iloc[i]
                direction.iloc[i] = 1
            else:
                supertrend.iloc[i] = prev_supertrend
                direction.iloc[i] = prev_direction
        
        # 添加到DataFrame
        df[f'SUPERT_{period}_{multiplier}'] = supertrend
        df[f'SUPERTd_{period}_{multiplier}'] = direction
        df[f'SUPERTl_{period}_{multiplier}'] = lower_band
        df[f'SUPERTs_{period}_{multiplier}'] = upper_band
        
        return df
    
    @staticmethod
    def calculate_bollinger_bands(df: pd.DataFrame,
                                 period: int = None,
                                 std: float = None) -> pd.DataFrame:
        """
        计算布林带指标
        
        Args:
            df: 包含收盘价的DataFrame
            period: 周期
            std: 标准差倍数
            
        Returns:
            添加了布林带列的DataFrame
        """
        if period is None:
            period = config.BOLLINGER_PERIOD
        if std is None:
            std = config.BOLLINGER_STD
        
        # 计算中轨（SMA）
        middle_band = df['close'].rolling(window=period).mean()
        
        # 计算标准差
        rolling_std = df['close'].rolling(window=period).std()
        
        # 计算上下轨
        upper_band = middle_band + (std * rolling_std)
        lower_band = middle_band - (std * rolling_std)
        
        # 计算布林带宽度和百分比
        bandwidth = ((upper_band - lower_band) / middle_band) * 100
        percent_b = (df['close'] - lower_band) / (upper_band - lower_band)
        
        # 添加到DataFrame
        df[f'BB_LOWER_{period}_{std}'] = lower_band
        df[f'BB_MIDDLE_{period}_{std}'] = middle_band
        df[f'BB_UPPER_{period}_{std}'] = upper_band
        df[f'BB_BANDWIDTH_{period}_{std}'] = bandwidth
        df[f'BB_PERCENT_{period}_{std}'] = percent_b
        
        return df
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, period: int = None) -> pd.DataFrame:
        """
        计算EMA指标
        
        Args:
            df: 包含收盘价的DataFrame
            period: EMA周期
            
        Returns:
            添加了EMA列的DataFrame
        """
        if period is None:
            period = config.EMA_PERIOD
        
        # 计算EMA
        df[f'EMA_{period}'] = df['close'].ewm(span=period, adjust=False).mean()
        
        return df
    
    @staticmethod
    def calculate_all_indicators(klines: List[Dict]) -> Optional[pd.DataFrame]:
        """
        计算所有技术指标
        
        Args:
            klines: K线数据列表
            
        Returns:
            包含所有指标的DataFrame，失败返回None
        """
        try:
            # 转换为DataFrame
            df = TechnicalIndicators.klines_to_dataframe(klines)
            
            if df.empty or len(df) < max(config.SUPERTREND_PERIOD, 
                                         config.BOLLINGER_PERIOD, 
                                         config.EMA_PERIOD):
                logger.warning("K线数据不足，无法计算指标")
                return None
            
            # 计算所有指标
            df = TechnicalIndicators.calculate_supertrend(df)
            df = TechnicalIndicators.calculate_bollinger_bands(df)
            df = TechnicalIndicators.calculate_ema(df)
            
            # 删除NaN行
            df.dropna(inplace=True)
            
            return df
            
        except Exception as e:
            logger.error(f"计算技术指标失败: {e}")
            return None
    
    @staticmethod
    def get_latest_values(df: pd.DataFrame) -> Dict:
        """
        获取最新的指标值
        
        Args:
            df: 包含指标的DataFrame
            
        Returns:
            最新指标值的字典
        """
        if df.empty:
            return {}
        
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) >= 2 else None
        
        period_st = config.SUPERTREND_PERIOD
        mult_st = config.SUPERTREND_MULTIPLIER
        period_bb = config.BOLLINGER_PERIOD
        std_bb = config.BOLLINGER_STD
        period_ema = config.EMA_PERIOD
        
        result = {
            'close': latest['close'],
            'volume': latest['volume'],
            'supertrend': latest[f'SUPERT_{period_st}_{mult_st}'],
            'supertrend_direction': latest[f'SUPERTd_{period_st}_{mult_st}'],  # 1=看多, -1=看空
            'bb_upper': latest[f'BB_UPPER_{period_bb}_{std_bb}'],
            'bb_middle': latest[f'BB_MIDDLE_{period_bb}_{std_bb}'],
            'bb_lower': latest[f'BB_LOWER_{period_bb}_{std_bb}'],
            'bb_bandwidth': latest[f'BB_BANDWIDTH_{period_bb}_{std_bb}'],
            'ema': latest[f'EMA_{period_ema}'],
        }
        
        # 添加前一根K线的数据用于多周期确认
        if prev is not None:
            result['prev_close'] = prev['close']
            result['prev_supertrend_direction'] = prev[f'SUPERTd_{period_st}_{mult_st}']
            result['prev_ema'] = prev[f'EMA_{period_ema}']
        
        return result


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO, format=config.LOG_FORMAT)
    
    # 模拟K线数据
    print("生成测试数据...")
    test_klines = []
    base_price = 50000
    for i in range(100):
        price = base_price + np.random.randn() * 1000
        test_klines.append({
            'timestamp': 1000000000000 + i * 900000,
            'open': price,
            'high': price + abs(np.random.randn() * 500),
            'low': price - abs(np.random.randn() * 500),
            'close': price + np.random.randn() * 300,
            'volume': 100 + abs(np.random.randn() * 50)
        })
    
    # 计算指标
    print("\n计算技术指标...")
    df = TechnicalIndicators.calculate_all_indicators(test_klines)
    
    if df is not None:
        print("✓ 指标计算成功!")
        print(f"\n数据行数: {len(df)}")
        print("\n最新指标值:")
        latest = TechnicalIndicators.get_latest_values(df)
        for key, value in latest.items():
            if isinstance(value, (int, float)):
                print(f"  {key}: {value:.2f}")
            else:
                print(f"  {key}: {value}")
        
        print("\n✓ 所有测试通过!")
    else:
        print("✗ 指标计算失败")
