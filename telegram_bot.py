"""
Telegram消息发送模块
"""
import requests
import logging
from typing import Dict, Optional
from datetime import datetime
import config

logger = logging.getLogger(__name__)


class TelegramBot:
    """Telegram Bot消息发送器"""
    
    def __init__(self):
        """初始化Telegram Bot"""
        self.bot_token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID
        self.thread_id = getattr(config, 'TELEGRAM_THREAD_ID', None)  # 获取话题ID
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}"
        
        # 验证配置
        if not self.bot_token or self.bot_token == "YOUR_BOT_TOKEN_HERE":
            logger.warning("Telegram Bot Token未配置")
        if not self.chat_id or self.chat_id == "YOUR_CHAT_ID_HERE":
            logger.warning("Telegram Chat ID未配置")
        
        # 如果配置了话题ID，记录日志
        if self.thread_id:
            logger.info(f"Telegram将发送到话题ID: {self.thread_id}")
    
    def send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        """
        发送文本消息
        
        Args:
            text: 消息文本
            parse_mode: 解析模式，支持 'HTML' 或 'Markdown'
            
        Returns:
            是否发送成功
        """
        try:
            url = f"{self.api_url}/sendMessage"
            payload = {
                'chat_id': self.chat_id,
                'text': text,
                'parse_mode': parse_mode,
                'disable_web_page_preview': True
            }
            
            # 如果配置了话题ID，添加到payload中
            if self.thread_id:
                payload['message_thread_id'] = self.thread_id
            
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            
            logger.info("Telegram消息发送成功")
            return True
            
        except Exception as e:
            logger.error(f"Telegram消息发送失败: {e}")
            return False
    
    def format_signal_message(self, symbol: str, signal_type: str, 
                             price: float, indicators: Dict) -> str:
        """
        格式化信号消息
        
        Args:
            symbol: 交易对符号
            signal_type: 信号类型 ('LONG' 或 'SHORT')
            price: 当前价格
            indicators: 指标数据
            
        Returns:
            格式化后的消息文本
        """
        # 信号类型的emoji和文字
        if signal_type == 'LONG':
            signal_emoji = "🟢"
            signal_text = "做多信号"
            signal_color = "绿色"
        elif signal_type == 'SHORT':
            signal_emoji = "🔴"
            signal_text = "做空信号"
            signal_color = "红色"
        else:
            signal_emoji = "⚪"
            signal_text = "无信号"
            signal_color = "白色"
        
        # 获取当前时间
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 构建消息
        message = f"""
{signal_emoji} <b>{signal_text}</b> {signal_emoji}

<b>交易对:</b> {symbol}
<b>当前价格:</b> {price:.8f}
<b>时间:</b> {current_time}

<b>技术指标:</b>
• EMA60: {indicators.get('ema', 0):.8f}
• 超级趋势: {indicators.get('supertrend', 0):.8f}
• 布林带上轨: {indicators.get('bb_upper', 0):.8f}
• 布林带中轨: {indicators.get('bb_middle', 0):.8f}
• 布林带下轨: {indicators.get('bb_lower', 0):.8f}
• 布林带宽度: {indicators.get('bb_bandwidth', 0):.2f}%

<b>信号条件:</b>
"""
        
        # 添加信号条件说明
        if signal_type == 'LONG':
            message += """✅ 价格在EMA60上方
✅ 超级趋势看多
✅ 价格突破布林带中轨
✅ 成交量放大
✅ 布林带宽度足够"""
        elif signal_type == 'SHORT':
            message += """✅ 价格在EMA60下方
✅ 超级趋势看空
✅ 价格跌破布林带中轨
✅ 成交量放大
✅ 布林带宽度足够"""
        
        message += f"\n\n<i>策略: 超级趋势 + 布林带 + EMA60</i>"
        message += f"\n<i>周期: {config.TIMEFRAME}</i>"
        
        return message
    
    def send_signal(self, symbol: str, signal_type: str, 
                   price: float, indicators: Dict) -> bool:
        """
        发送交易信号
        
        Args:
            symbol: 交易对符号
            signal_type: 信号类型
            price: 当前价格
            indicators: 指标数据
            
        Returns:
            是否发送成功
        """
        message = self.format_signal_message(symbol, signal_type, price, indicators)
        return self.send_message(message)
    
    def send_error(self, error_message: str) -> bool:
        """
        发送错误消息
        
        Args:
            error_message: 错误信息
            
        Returns:
            是否发送成功
        """
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message = f"""
⚠️ <b>系统错误</b> ⚠️

<b>时间:</b> {current_time}
<b>错误信息:</b> {error_message}
"""
        return self.send_message(message)
    
    def send_startup(self) -> bool:
        """
        发送启动消息
        
        Returns:
            是否发送成功
        """
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message = f"""
🚀 <b>信号监控系统已启动</b> 🚀

<b>启动时间:</b> {current_time}
<b>监控周期:</b> {config.TIMEFRAME}
<b>扫描间隔:</b> {config.SCAN_INTERVAL_MINUTES}分钟
<b>监控币种:</b> {config.QUOTE_CURRENCY}交易对

<b>技术指标参数:</b>
• 超级趋势: 周期{config.SUPERTREND_PERIOD}, 倍数{config.SUPERTREND_MULTIPLIER}
• 布林带: 周期{config.BOLLINGER_PERIOD}, 标准差{config.BOLLINGER_STD}
• EMA: {config.EMA_PERIOD}周期

<b>过滤条件:</b>
• 成交量倍数: {config.VOLUME_MULTIPLIER}x
• 布林带宽度倍数: {config.BB_WIDTH_MULTIPLIER}x
• 多周期确认: {config.CONFIRMATION_BARS}根K线

系统正在监控中...
"""
        return self.send_message(message)
    
    def send_summary(self, total_pairs: int, active_signals: int, 
                    long_signals: int, short_signals: int) -> bool:
        """
        发送统计摘要
        
        Args:
            total_pairs: 总交易对数量
            active_signals: 活跃信号数量
            long_signals: 做多信号数量
            short_signals: 做空信号数量
            
        Returns:
            是否发送成功
        """
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message = f"""
📊 <b>信号统计摘要</b> 📊

<b>时间:</b> {current_time}
<b>监控交易对:</b> {total_pairs}
<b>活跃信号:</b> {active_signals}
<b>做多信号:</b> 🟢 {long_signals}
<b>做空信号:</b> 🔴 {short_signals}
"""
        return self.send_message(message)


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO, format=config.LOG_FORMAT)
    
    bot = TelegramBot()
    
    # 测试发送信号
    test_indicators = {
        'ema': 50000.0,
        'supertrend': 49000.0,
        'bb_upper': 51000.0,
        'bb_middle': 50000.0,
        'bb_lower': 49000.0,
        'bb_bandwidth': 2.5
    }
    
    print("测试发送做多信号...")
    # bot.send_signal("BTCUSDT", "LONG", 50500.0, test_indicators)
    
    print("\n如果要实际发送消息，请先配置config.py中的Telegram参数")

