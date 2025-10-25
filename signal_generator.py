"""
信号生成和过滤模块
"""
import pandas as pd
import logging
from typing import Optional, Dict, Tuple
import config
from indicators import TechnicalIndicators

logger = logging.getLogger(__name__)


class SignalGenerator:
    """交易信号生成器"""
    
    @staticmethod
    def check_volume_filter(df: pd.DataFrame) -> bool:
        """
        检查成交量过滤条件
        
        Args:
            df: 包含成交量数据的DataFrame
            
        Returns:
            是否通过成交量过滤
        """
        if len(df) < config.VOLUME_PERIOD:
            return False
        
        # 当前成交量
        current_volume = df['volume'].iloc[-1]
        
        # 最近N根K线的平均成交量
        avg_volume = df['volume'].iloc[-config.VOLUME_PERIOD:].mean()
        
        # 当前成交量需要大于平均成交量的指定倍数
        return current_volume > avg_volume * config.VOLUME_MULTIPLIER
    
    @staticmethod
    def check_bb_width_filter(df: pd.DataFrame) -> bool:
        """
        检查布林带宽度过滤条件（避免震荡区间）
        
        Args:
            df: 包含布林带数据的DataFrame
            
        Returns:
            是否通过布林带宽度过滤
        """
        if len(df) < config.BB_WIDTH_PERIOD:
            return False
        
        period_bb = config.BOLLINGER_PERIOD
        std_bb = config.BOLLINGER_STD
        bb_width_col = f'BB_BANDWIDTH_{period_bb}_{std_bb}'
        
        # 当前布林带宽度
        current_width = df[bb_width_col].iloc[-1]
        
        # 最近N根K线的平均布林带宽度
        avg_width = df[bb_width_col].iloc[-config.BB_WIDTH_PERIOD:].mean()
        
        # 当前宽度需要大于平均宽度的指定倍数（避免震荡）
        return current_width > avg_width * config.BB_WIDTH_MULTIPLIER
    
    @staticmethod
    def check_long_conditions(df: pd.DataFrame, current_idx: int = -1) -> bool:
        """
        检查做多信号条件
        
        条件：
        1. 价格在EMA60上方
        2. 超级趋势显示看多（方向为1）
        3. 价格突破布林带中轨向上
        
        Args:
            df: 包含所有指标的DataFrame
            current_idx: 当前K线索引，默认-1（最新）
            
        Returns:
            是否满足做多条件
        """
        period_st = config.SUPERTREND_PERIOD
        mult_st = config.SUPERTREND_MULTIPLIER
        period_bb = config.BOLLINGER_PERIOD
        std_bb = config.BOLLINGER_STD
        period_ema = config.EMA_PERIOD
        
        current = df.iloc[current_idx]
        
        # 条件1: 价格在EMA60上方
        condition1 = current['close'] > current[f'EMA_{period_ema}']
        
        # 条件2: 超级趋势看多（方向为1）
        condition2 = current[f'SUPERTd_{period_st}_{mult_st}'] == 1
        
        # 条件3: 价格突破布林带中轨向上
        condition3 = current['close'] > current[f'BB_MIDDLE_{period_bb}_{std_bb}']
        
        return condition1 and condition2 and condition3
    
    @staticmethod
    def check_short_conditions(df: pd.DataFrame, current_idx: int = -1) -> bool:
        """
        检查做空信号条件
        
        条件：
        1. 价格在EMA60下方
        2. 超级趋势显示看空（方向为-1）
        3. 价格跌破布林带中轨向下
        
        Args:
            df: 包含所有指标的DataFrame
            current_idx: 当前K线索引，默认-1（最新）
            
        Returns:
            是否满足做空条件
        """
        period_st = config.SUPERTREND_PERIOD
        mult_st = config.SUPERTREND_MULTIPLIER
        period_bb = config.BOLLINGER_PERIOD
        std_bb = config.BOLLINGER_STD
        period_ema = config.EMA_PERIOD
        
        current = df.iloc[current_idx]
        
        # 条件1: 价格在EMA60下方
        condition1 = current['close'] < current[f'EMA_{period_ema}']
        
        # 条件2: 超级趋势看空（方向为-1）
        condition2 = current[f'SUPERTd_{period_st}_{mult_st}'] == -1
        
        # 条件3: 价格跌破布林带中轨向下
        condition3 = current['close'] < current[f'BB_MIDDLE_{period_bb}_{std_bb}']
        
        return condition1 and condition2 and condition3
    
    @staticmethod
    def check_multi_period_confirmation(df: pd.DataFrame, signal_type: str) -> bool:
        """
        检查多周期确认
        
        Args:
            df: 包含所有指标的DataFrame
            signal_type: 信号类型 ('LONG' 或 'SHORT')
            
        Returns:
            是否通过多周期确认
        """
        if len(df) < config.CONFIRMATION_BARS:
            return False
        
        # 检查最近N根K线是否都满足条件
        for i in range(config.CONFIRMATION_BARS):
            idx = -(i + 1)
            
            if signal_type == 'LONG':
                if not SignalGenerator.check_long_conditions(df, idx):
                    return False
            elif signal_type == 'SHORT':
                if not SignalGenerator.check_short_conditions(df, idx):
                    return False
        
        return True
    
    @staticmethod
    def generate_signal(df: pd.DataFrame) -> Tuple[str, Dict]:
        """
        生成交易信号
        
        Args:
            df: 包含所有指标的DataFrame
            
        Returns:
            (信号类型, 指标数据字典)
            信号类型: 'LONG', 'SHORT', 'NONE'
        """
        if df is None or df.empty:
            return 'NONE', {}
        
        # 获取最新指标值
        indicators = TechnicalIndicators.get_latest_values(df)
        
        # 1. 检查成交量过滤
        if not SignalGenerator.check_volume_filter(df):
            logger.debug("未通过成交量过滤")
            return 'NONE', indicators
        
        # 2. 检查布林带宽度过滤
        if not SignalGenerator.check_bb_width_filter(df):
            logger.debug("未通过布林带宽度过滤（震荡区间）")
            return 'NONE', indicators
        
        # 3. 检查做多信号
        if SignalGenerator.check_long_conditions(df):
            # 多周期确认
            if SignalGenerator.check_multi_period_confirmation(df, 'LONG'):
                logger.info("生成做多信号")
                return 'LONG', indicators
            else:
                logger.debug("做多信号未通过多周期确认")
        
        # 4. 检查做空信号
        if SignalGenerator.check_short_conditions(df):
            # 多周期确认
            if SignalGenerator.check_multi_period_confirmation(df, 'SHORT'):
                logger.info("生成做空信号")
                return 'SHORT', indicators
            else:
                logger.debug("做空信号未通过多周期确认")
        
        return 'NONE', indicators
    
    @staticmethod
    def analyze_symbol(klines: list) -> Tuple[str, Dict]:
        """
        分析单个交易对并生成信号
        
        Args:
            klines: K线数据列表
            
        Returns:
            (信号类型, 指标数据字典)
        """
        # 计算所有技术指标
        df = TechnicalIndicators.calculate_all_indicators(klines)
        
        if df is None:
            return 'NONE', {}
        
        # 生成信号
        signal_type, indicators = SignalGenerator.generate_signal(df)
        
        return signal_type, indicators


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.DEBUG, format=config.LOG_FORMAT)
    
    import numpy as np
    
    # 生成模拟的上涨趋势数据（应该产生做多信号）
    print("测试1: 上涨趋势（应该产生做多信号）")
    test_klines = []
    base_price = 50000
    for i in range(100):
        price = base_price + i * 100 + np.random.randn() * 200  # 上涨趋势
        test_klines.append({
            'timestamp': 1000000000000 + i * 900000,
            'open': price,
            'high': price + abs(np.random.randn() * 300),
            'low': price - abs(np.random.randn() * 300),
            'close': price + np.random.randn() * 100,
            'volume': 150 + abs(np.random.randn() * 50)  # 较大成交量
        })
    
    signal_type, indicators = SignalGenerator.analyze_symbol(test_klines)
    print(f"信号类型: {signal_type}")
    print(f"当前价格: {indicators.get('close', 0):.2f}")
    print(f"EMA60: {indicators.get('ema', 0):.2f}")
    
    # 生成模拟的下跌趋势数据（应该产生做空信号）
    print("\n测试2: 下跌趋势（应该产生做空信号）")
    test_klines = []
    base_price = 50000
    for i in range(100):
        price = base_price - i * 100 + np.random.randn() * 200  # 下跌趋势
        test_klines.append({
            'timestamp': 1000000000000 + i * 900000,
            'open': price,
            'high': price + abs(np.random.randn() * 300),
            'low': price - abs(np.random.randn() * 300),
            'close': price + np.random.randn() * 100,
            'volume': 150 + abs(np.random.randn() * 50)  # 较大成交量
        })
    
    signal_type, indicators = SignalGenerator.analyze_symbol(test_klines)
    print(f"信号类型: {signal_type}")
    print(f"当前价格: {indicators.get('close', 0):.2f}")
    print(f"EMA60: {indicators.get('ema', 0):.2f}")

