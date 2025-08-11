#!/usr/bin/env python3
"""
全面测试翻译器单一结果限制
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.translator_factory import TranslatorFactory
from utils.config import Config

def comprehensive_test():
    """全面测试单一结果限制"""
    print("=" * 60)
    print("全面测试翻译器单一结果限制")
    print("=" * 60)
    
    # 加载配置
    config = Config()
    
    # 多样化测试用例
    test_cases = [
        {
            "text": "はい、そうです。",
            "description": "简单确认"
        },
        {
            "text": "ありがとうございます。",
            "description": "感谢表达"
        },
        {
            "text": "いらっしゃいませ。",
            "description": "商业问候"
        },
        {
            "text": "お疲れ様でした。",
            "description": "工作问候"
        },
        {
            "text": "すみません、遅れました。",
            "description": "道歉表达"
        }
    ]
    
    # 测试ollama翻译器
    print("\n🔍 测试 ollama 翻译器:")
    print("-" * 40)
    
    try:
        translator = TranslatorFactory.create_translator('ollama', config)
        
        total_tests = len(test_cases)
        passed_tests = 0
        
        for i, test_case in enumerate(test_cases, 1):
            text = test_case["text"]
            desc = test_case["description"]
            
            print(f"\n测试 {i}/{total_tests}: {desc}")
            print(f"原文: {text}")
            
            result = translator.translate_text(text, target_language="中文")
            print(f"翻译: {result}")
            
            # 检查单一结果标准
            issues = []
            
            # 检查多选项标识符
            multi_indicators = [
                "或者", "或", "也可以", "还可以", "另外", "可以说",
                "1.", "2.", "3.", "①", "②", "③",
                "选项", "方案", "版本", "翻译", "意思是", "通常",
                "是一种", "用于", "表示", "听到"
            ]
            
            found_indicators = [ind for ind in multi_indicators if ind in result]
            if found_indicators:
                issues.append(f"包含多选项标识符: {found_indicators}")
            
            # 检查长度合理性
            if len(result) > len(text) * 3:
                issues.append(f"翻译过长 ({len(result)} vs {len(text)})")
            
            # 检查是否包含解释性内容
            if any(word in result for word in ["的意思", "通常在", "是一种"]):
                issues.append("包含解释性内容")
            
            # 检查换行符（应该是单行结果）
            if '\n' in result:
                issues.append("包含多行内容")
            
            if not issues:
                print("✅ 通过 - 符合单一结果要求")
                passed_tests += 1
            else:
                print(f"❌ 失败 - {'; '.join(issues)}")
        
        print(f"\n📊 ollama 翻译器测试结果: {passed_tests}/{total_tests} 通过")
        
    except Exception as e:
        print(f"❌ ollama翻译器测试失败: {e}")
    
    # 测试enhanced_ollama翻译器
    print(f"\n🔍 测试 enhanced_ollama 翻译器:")
    print("-" * 40)
    
    try:
        translator = TranslatorFactory.create_translator('enhanced_ollama', config)
        
        passed_tests = 0
        
        for i, test_case in enumerate(test_cases, 1):
            text = test_case["text"]
            desc = test_case["description"]
            
            print(f"\n测试 {i}/{total_tests}: {desc}")
            print(f"原文: {text}")
            
            result = translator.translate_text(text, target_language="中文")
            print(f"翻译: {result}")
            
            # 检查单一结果标准
            issues = []
            
            # 检查多选项标识符
            found_indicators = [ind for ind in multi_indicators if ind in result]
            if found_indicators:
                issues.append(f"包含多选项标识符: {found_indicators}")
            
            # 检查长度合理性
            if len(result) > len(text) * 3:
                issues.append(f"翻译过长 ({len(result)} vs {len(text)})")
            
            # 检查是否包含解释性内容
            if any(word in result for word in ["的意思", "通常在", "是一种"]):
                issues.append("包含解释性内容")
            
            # 检查换行符
            if '\n' in result:
                issues.append("包含多行内容")
            
            if not issues:
                print("✅ 通过 - 符合单一结果要求")
                passed_tests += 1
            else:
                print(f"❌ 失败 - {'; '.join(issues)}")
        
        print(f"\n📊 enhanced_ollama 翻译器测试结果: {passed_tests}/{total_tests} 通过")
        
    except Exception as e:
        print(f"❌ enhanced_ollama翻译器测试失败: {e}")
    
    print("\n" + "=" * 60)
    print("全面测试完成")
    print("=" * 60)

if __name__ == "__main__":
    comprehensive_test()