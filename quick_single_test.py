#!/usr/bin/env python3
"""
快速测试翻译器单一结果限制
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.translator_factory import TranslatorFactory
from utils.config import Config

def quick_test():
    """快速测试单一结果限制"""
    print("=" * 50)
    print("快速测试翻译器单一结果限制")
    print("=" * 50)
    
    # 加载配置
    config = Config()
    
    # 简单测试用例
    test_text = "はい、そうです。"
    
    print(f"\n测试文本: {test_text}")
    
    # 测试ollama翻译器
    print("\n🔍 测试 ollama 翻译器:")
    print("-" * 30)
    
    try:
        translator = TranslatorFactory.create_translator('ollama', config)
        result = translator.translate_text(test_text, target_language="中文")
        
        print(f"翻译结果: {result}")
        
        # 简单检查是否包含多选项标识符
        multi_indicators = ["或者", "也可以", "1.", "2.", "选项", "意思是", "通常"]
        has_multiple = any(indicator in result for indicator in multi_indicators)
        
        print(f"是否包含多选项: {'❌ 是' if has_multiple else '✅ 否'}")
        
        # 检查结果长度
        print(f"结果长度: {len(result)} 字符")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
    
    print("\n" + "=" * 50)
    print("测试完成")

if __name__ == "__main__":
    quick_test()