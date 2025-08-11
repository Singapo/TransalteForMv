#!/usr/bin/env python3
"""
测试翻译器是否只返回单一结果
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.translator_factory import TranslatorFactory
from utils.config import Config

def test_single_result():
    """测试翻译器是否只返回单一结果"""
    print("=" * 60)
    print("测试翻译器单一结果限制")
    print("=" * 60)
    
    # 加载配置
    config = Config()
    
    # 测试用例 - 可能产生多种翻译的文本
    test_cases = [
        "はい、そうです。",  # 简单确认
        "ありがとうございます。",  # 感谢
        "すみません。",  # 道歉/打扰
        "お疲れ様でした。",  # 辛苦了
        "いらっしゃいませ。",  # 欢迎光临
    ]
    
    # 测试ollama翻译器
    print("\n🔍 测试 ollama 翻译器:")
    print("-" * 40)
    
    try:
        translator = TranslatorFactory.create_translator('ollama', config)
        
        for i, text in enumerate(test_cases, 1):
            print(f"\n测试 {i}: {text}")
            result = translator.translate_text(text, target_language="中文")
            
            # 检查结果是否包含多种选项的标识符
            multi_option_indicators = [
                "或者", "或", "也可以", "另外", "还可以", "可以说", 
                "1.", "2.", "3.", "①", "②", "③", 
                "选项", "方案", "版本", "翻译"
            ]
            
            has_multiple = any(indicator in result for indicator in multi_option_indicators)
            
            print(f"翻译结果: {result}")
            print(f"是否包含多选项: {'❌ 是' if has_multiple else '✅ 否'}")
            
            if has_multiple:
                print("⚠️  警告: 检测到可能的多选项翻译!")
                
    except Exception as e:
        print(f"❌ ollama翻译器测试失败: {e}")
    
    # 测试enhanced_ollama翻译器
    print("\n🔍 测试 enhanced_ollama 翻译器:")
    print("-" * 40)
    
    try:
        translator = TranslatorFactory.create_translator('enhanced_ollama', config)
        
        for i, text in enumerate(test_cases, 1):
            print(f"\n测试 {i}: {text}")
            result = translator.translate_text(text, target_language="中文")
            
            # 检查结果是否包含多种选项的标识符
            multi_option_indicators = [
                "或者", "或", "也可以", "另外", "还可以", "可以说", 
                "1.", "2.", "3.", "①", "②", "③", 
                "选项", "方案", "版本", "翻译"
            ]
            
            has_multiple = any(indicator in result for indicator in multi_option_indicators)
            
            print(f"翻译结果: {result}")
            print(f"是否包含多选项: {'❌ 是' if has_multiple else '✅ 否'}")
            
            if has_multiple:
                print("⚠️  警告: 检测到可能的多选项翻译!")
                
    except Exception as e:
        print(f"❌ enhanced_ollama翻译器测试失败: {e}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

if __name__ == "__main__":
    test_single_result()