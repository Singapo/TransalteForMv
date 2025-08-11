#!/usr/bin/env python3
"""
调试翻译器可用性问题
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.config import config
from core.translator_factory import TranslatorManager

def test_translator_availability():
    """测试翻译器可用性"""
    print("=" * 60)
    print("调试翻译器可用性问题")
    print("=" * 60)
    
    # 初始化翻译器管理器
    translator_manager = TranslatorManager(config.translator_config)
    
    # 测试所有翻译器
    translator_types = ["ollama", "enhanced_ollama", "openai", "google"]
    
    for translator_type in translator_types:
        print(f"\n--- 测试 {translator_type} 翻译器 ---")
        
        try:
            # 获取翻译器
            translator = translator_manager.get_translator(translator_type)
            print(f"翻译器获取: {'成功' if translator else '失败'}")
            
            if translator:
                # 检查可用性
                is_available = translator.is_available()
                print(f"可用性检查: {'可用' if is_available else '不可用'}")
                
                # 如果有详细状态信息，显示它
                if hasattr(translator, 'get_status_info'):
                    try:
                        status_info = translator.get_status_info()
                        print(f"状态信息: {status_info}")
                    except Exception as e:
                        print(f"获取状态信息失败: {e}")
                
                # 如果有测试连接方法，测试它
                if hasattr(translator, 'test_connection'):
                    try:
                        test_result = translator.test_connection()
                        print(f"连接测试: {test_result}")
                    except Exception as e:
                        print(f"连接测试失败: {e}")
            
        except Exception as e:
            print(f"测试 {translator_type} 翻译器时出错: {e}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

if __name__ == "__main__":
    test_translator_availability()