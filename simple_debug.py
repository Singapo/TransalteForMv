#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的翻译调试脚本
"""

import os
import sys
import traceback

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from core.translator_factory import TranslatorManager
    from utils.config import config
    print("✓ 成功导入模块")
except Exception as e:
    print(f"✗ 导入模块失败: {e}")
    traceback.print_exc()
    sys.exit(1)

def test_translator(translator_type: str):
    """测试单个翻译器"""
    print(f"\n--- 测试 {translator_type} 翻译器 ---")
    
    try:
        # 创建翻译器管理器
        translator_manager = TranslatorManager(config.translator_config)
        print(f"✓ 创建翻译器管理器成功")
        
        # 获取翻译器
        translator = translator_manager.get_translator(translator_type)
        if not translator:
            print(f"✗ 无法创建 {translator_type} 翻译器")
            return
        
        print(f"✓ 创建 {translator_type} 翻译器成功")
        
        # 检查可用性
        is_available = translator.is_available()
        print(f"{'✓' if is_available else '✗'} 翻译器可用性: {is_available}")
        
        if not is_available:
            print(f"  {translator_type} 翻译器不可用，跳过测试")
            return
        
        # 测试连接
        if hasattr(translator, 'test_connection'):
            try:
                test_result = translator.test_connection()
                print(f"✓ 连接测试: {test_result.get('status', 'unknown')}")
                if test_result.get('message'):
                    print(f"  消息: {test_result['message']}")
            except Exception as e:
                print(f"✗ 连接测试失败: {e}")
        
        # 测试翻译
        test_texts = [
            "Hello",
            "Hello, world!",
            "This is a test.",
            "",  # 空文本
            "   ",  # 空白文本
        ]
        
        print("\n翻译测试:")
        for i, text in enumerate(test_texts):
            try:
                print(f"  测试 {i+1}: '{text}' -> ", end="")
                result = translator.translate_text(text, "zh")
                
                if not result:
                    print("空结果 ✗")
                elif result == text:
                    print(f"未翻译 ('{result}') ⚠")
                else:
                    print(f"'{result}' ✓")
                    
            except Exception as e:
                print(f"错误: {e} ✗")
        
        # 测试批量翻译
        print("\n批量翻译测试:")
        try:
            batch_texts = ["Hello", "World", "Test"]
            results = translator.translate_batch(batch_texts, "zh")
            print(f"  输入: {batch_texts}")
            print(f"  输出: {results}")
            
            empty_count = sum(1 for r in results if not r or r.strip() == "")
            if empty_count > 0:
                print(f"  ✗ 发现 {empty_count} 个空结果")
            else:
                print(f"  ✓ 批量翻译成功")
                
        except Exception as e:
            print(f"  ✗ 批量翻译失败: {e}")
        
    except Exception as e:
        print(f"✗ 测试 {translator_type} 翻译器时发生错误: {e}")
        traceback.print_exc()

def main():
    """主函数"""
    print("简化翻译调试工具")
    print("=" * 40)
    
    # 检查配置
    try:
        print(f"配置文件: {config.translator_config}")
        print("✓ 配置加载成功")
    except Exception as e:
        print(f"✗ 配置加载失败: {e}")
        return
    
    # 测试所有翻译器
    translators = ["ollama", "openai", "google"]
    
    for translator_type in translators:
        test_translator(translator_type)
    
    print("\n" + "=" * 40)
    print("调试完成")

if __name__ == "__main__":
    main()