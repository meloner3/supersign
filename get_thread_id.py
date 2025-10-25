"""
获取Telegram话题ID的辅助脚本
"""
import requests
import json
import config

def get_thread_id():
    """获取Telegram群组中的话题ID"""
    
    bot_token = config.TELEGRAM_BOT_TOKEN
    
    print("=" * 60)
    print("Telegram话题ID获取工具")
    print("=" * 60)
    print()
    
    # 获取最近的更新
    url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
    
    try:
        print("正在获取Telegram更新...")
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if not data.get('ok'):
            print(f"❌ 错误: {data.get('description', '未知错误')}")
            return
        
        results = data.get('result', [])
        
        if not results:
            print("⚠️  没有找到任何消息")
            print()
            print("请按照以下步骤操作：")
            print("1. 在你想要的话题中发送一条消息（任意内容）")
            print("2. 等待几秒钟")
            print("3. 重新运行此脚本")
            return
        
        # 查找包含话题ID的消息
        topics_found = {}
        
        for update in results:
            if 'message' in update:
                msg = update['message']
                chat_id = msg.get('chat', {}).get('id')
                
                # 检查是否有话题ID
                if 'message_thread_id' in msg:
                    thread_id = msg['message_thread_id']
                    chat_title = msg.get('chat', {}).get('title', '未知群组')
                    
                    # 尝试获取话题名称
                    topic_name = "未知话题"
                    if 'forum_topic_created' in msg:
                        topic_name = msg['forum_topic_created'].get('name', '未知话题')
                    elif 'reply_to_message' in msg:
                        # 从回复消息中获取话题信息
                        if 'forum_topic_created' in msg['reply_to_message']:
                            topic_name = msg['reply_to_message']['forum_topic_created'].get('name', '未知话题')
                    
                    # 获取消息文本
                    text = msg.get('text', msg.get('caption', ''))[:50]
                    
                    key = f"{chat_id}_{thread_id}"
                    if key not in topics_found:
                        topics_found[key] = {
                            'chat_id': chat_id,
                            'chat_title': chat_title,
                            'thread_id': thread_id,
                            'topic_name': topic_name,
                            'text': text
                        }
        
        if topics_found:
            print(f"✅ 找到 {len(topics_found)} 个话题：")
            print()
            
            for i, (key, info) in enumerate(topics_found.items(), 1):
                print(f"话题 {i}:")
                print(f"  群组名称: {info['chat_title']}")
                print(f"  群组ID: {info['chat_id']}")
                print(f"  话题ID: {info['thread_id']}")
                print(f"  话题名称: {info['topic_name']}")
                print(f"  消息内容: {info['text']}")
                print()
                print(f"  配置方法：在 config.py 中设置")
                print(f"  TELEGRAM_CHAT_ID = \"{info['chat_id']}\"")
                print(f"  TELEGRAM_THREAD_ID = {info['thread_id']}")
                print()
                print("-" * 60)
                print()
        else:
            print("⚠️  没有找到包含话题ID的消息")
            print()
            print("可能的原因：")
            print("1. 群组没有启用话题功能")
            print("2. 最近的消息都不在话题中")
            print()
            print("解决方法：")
            print("1. 在群组设置中启用 'Topics' 功能")
            print("2. 在你想要的话题中发送一条消息")
            print("3. 重新运行此脚本")
        
        # 显示当前配置
        print()
        print("=" * 60)
        print("当前配置:")
        print(f"  TELEGRAM_CHAT_ID = \"{config.TELEGRAM_CHAT_ID}\"")
        print(f"  TELEGRAM_THREAD_ID = {config.TELEGRAM_THREAD_ID}")
        print("=" * 60)
        
    except requests.exceptions.RequestException as e:
        print(f"❌ 网络请求失败: {e}")
    except Exception as e:
        print(f"❌ 发生错误: {e}")


if __name__ == "__main__":
    get_thread_id()

