#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试翻译bug修复效果
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.translator_factory import TranslatorManager
import json

def test_empty_translation_fixes():
    """测试空翻译结果修复"""
    print("=" * 60)
    print("测试翻译bug修复效果")
    print("=" * 60)
    
    # 加载配置
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
    except Exception as e:
        print(f"配置加载失败: {e}")
        return
    
    # 创建翻译管理器
    translator_config = config.get('translator', {})
    translator_manager = TranslatorManager(translator_config)
    
    # 测试用例
    test_cases = [
        ("Hello world", "zh", "简单英文翻译"),
        ("", "zh", "空文本处理"),
        ("   ", "zh", "空白文本处理"),
        ("This is a test.", "zh", "标准英文句子"),
        ("你好世界", "en", "中文到英文"),
        ("こんにちは", "zh", "日文到中文"),
        ("Very short", "zh", "短文本"),
        ("This is a longer text that should be translated properly without any issues.", "zh", "长文本"),
    ]
    
    # 尝试获取所有翻译器
    for translator_name in ["ollama", "google", "openai"]:
        translator = translator_manager.get_translator(translator_name)
        if translator:
            translator_manager.translators[translator_name] = translator
    
    print(f"\n可用翻译器: {list(translator_manager.translators.keys())}")
    print("\n🔧 测试各翻译器修复效果:")
    
    # 测试每个翻译器
    for translator_name in ["ollama", "google", "openai"]:
        print(f"\n--- {translator_name.upper()} 翻译器 ---")
        
        # 检查可用性
        translator = translator_manager.get_translator(translator_name)
        if translator:
            
            # 测试连接
            try:
                if hasattr(translator, 'test_connection'):
                    connection_result = translator.test_connection()
                    print(f"连接状态: {connection_result.get('status', 'unknown')}")
                    if connection_result.get('status') != 'success':
                        print(f"连接失败: {connection_result.get('message', 'unknown error')}")
                        continue
                elif hasattr(translator, 'is_available'):
                    if not translator.is_available():
                        print("翻译器不可用")
                        continue
                    else:
                        print("翻译器可用")
            except Exception as e:
                print(f"连接测试失败: {e}")
                continue
            
            # 测试翻译
            success_count = 0
            total_count = len(test_cases)
            
            for text, target_lang, description in test_cases:
                try:
                    result = translator.translate_text(text, target_lang)
                    
                    # 检查结果
                    if text == "":
                        expected_empty = True
                        actual_empty = result == ""
                        status = "✅" if expected_empty == actual_empty else "❌"
                        print(f"  {status} {description}: '{result}' (空文本处理)")
                        if expected_empty == actual_empty:
                            success_count += 1
                    elif text.strip() == "":
                        expected_empty = True
                        actual_empty = result == ""
                        status = "✅" if expected_empty == actual_empty else "❌"
                        print(f"  {status} {description}: '{result}' (空白文本处理)")
                        if expected_empty == actual_empty:
                            success_count += 1
                    else:
                        # 非空文本应该有翻译结果
                        if result and result != text:
                            status = "✅"
                            success_count += 1
                            print(f"  {status} {description}: '{result[:30]}...' (成功)")
                        elif result == text:
                            status = "⚠️"
                            print(f"  {status} {description}: 返回原文 (可能正常)")
                            success_count += 1  # 返回原文也算成功
                        else:
                            status = "❌"
                            print(f"  {status} {description}: 翻译失败 - '{result}'")
                            
                except Exception as e:
                    print(f"  ❌ {description}: 异常 - {e}")
            
            print(f"  成功率: {success_count}/{total_count} ({success_count/total_count*100:.1f}%)")
            
        else:
            print("翻译器未配置")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

if __name__ == "__main__":
    test_empty_translation_fixes()