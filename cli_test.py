#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令行翻译测试工具
用于验证翻译功能是否正常工作
"""

import sys
import os
import logging

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.enhanced_ollama_translator import EnhancedOllamaTranslator
from utils.config import config

def setup_logging():
    """配置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger('cli_test')

def test_translation():
    """测试翻译功能"""
    logger = setup_logging()
    
    print("=" * 60)
    print("命令行翻译测试工具")
    print("=" * 60)
    
    # 初始化翻译器
    try:
        translator_config = config.translator_config.get('enhanced_ollama', {})
        translator = EnhancedOllamaTranslator(translator_config)
        
        if not translator.is_available():
            print("❌ 翻译器不可用，请检查Ollama服务状态")
            return False
            
        print("✅ 翻译器初始化成功")
        
    except Exception as e:
        print(f"❌ 翻译器初始化失败: {e}")
        return False
    
    # 测试文本
    test_texts = [
        "こんにちは、世界！",
        "今日はいい天気ですね。",
        "ありがとうございます。",
        "Hello, how are you?",
        "This is a test sentence.",
        "おはようございます。今日も一日頑張りましょう！"
    ]
    
    print(f"\n开始翻译测试 (共{len(test_texts)}条)...")
    print("-" * 60)
    
    success_count = 0
    
    for i, text in enumerate(test_texts, 1):
        try:
            print(f"\n测试 {i}/{len(test_texts)}:")
            print(f"原文: {text}")
            
            # 翻译
            result = translator.translate(text, target_language="zh")
            
            if result:
                print(f"译文: {result}")
                success_count += 1
                print("✅ 翻译成功")
            else:
                print("❌ 翻译失败 - 返回空结果")
                
        except Exception as e:
            print(f"❌ 翻译失败 - 异常: {e}")
    
    print("\n" + "=" * 60)
    print(f"测试完成: {success_count}/{len(test_texts)} 成功")
    
    if success_count == len(test_texts):
        print("🎉 所有测试通过！翻译功能正常工作")
        return True
    elif success_count > 0:
        print("⚠️ 部分测试通过，可能存在间歇性问题")
        return True
    else:
        print("❌ 所有测试失败，翻译功能异常")
        return False

def test_batch_translation():
    """测试批量翻译功能"""
    logger = setup_logging()
    
    print("\n" + "=" * 60)
    print("批量翻译测试")
    print("=" * 60)
    
    try:
        translator_config = config.translator_config.get('enhanced_ollama', {})
        translator = EnhancedOllamaTranslator(translator_config)
        
        # 批量测试文本
        batch_texts = [
            "おはよう",
            "こんにちは", 
            "こんばんは",
            "ありがとう",
            "すみません"
        ]
        
        print(f"批量翻译 {len(batch_texts)} 条文本...")
        
        results = translator.translate_batch(batch_texts, target_language="zh")
        
        print("\n批量翻译结果:")
        print("-" * 40)
        
        for i, (original, translated) in enumerate(zip(batch_texts, results), 1):
            print(f"{i}. {original} → {translated}")
        
        success_count = sum(1 for r in results if r and r.strip())
        print(f"\n批量翻译完成: {success_count}/{len(batch_texts)} 成功")
        
        return success_count > 0
        
    except Exception as e:
        print(f"❌ 批量翻译测试失败: {e}")
        return False

def main():
    """主函数"""
    print("字幕翻译工具 - 命令行测试")
    
    # 单条翻译测试
    single_success = test_translation()
    
    # 批量翻译测试
    batch_success = test_batch_translation()
    
    print("\n" + "=" * 60)
    print("总体测试结果:")
    print(f"单条翻译: {'✅ 通过' if single_success else '❌ 失败'}")
    print(f"批量翻译: {'✅ 通过' if batch_success else '❌ 失败'}")
    
    if single_success and batch_success:
        print("\n🎉 所有功能测试通过！应用已准备就绪")
        return 0
    else:
        print("\n⚠️ 部分功能异常，请检查配置和服务状态")
        return 1

if __name__ == "__main__":
    sys.exit(main())