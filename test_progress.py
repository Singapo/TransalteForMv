#!/usr/bin/env python3
"""测试进度条功能的简单脚本"""

import sys
import os
import time
from typing import List, Dict, Any

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

from core.enhanced_ollama_translator import EnhancedOllamaTranslator
from utils.config import config

def progress_callback(current: int, total: int, status: str):
    """进度回调函数"""
    percent = int((current / total) * 100) if total > 0 else 0
    print(f"[{percent:3d}%] {current:3d}/{total:3d} - {status}")

def test_progress_with_ollama():
    """测试Ollama翻译器的进度回调"""
    print("测试Ollama翻译器进度回调功能...")
    
    # 创建测试字幕数据
    test_subtitles = [
        {"start": 0.0, "end": 2.0, "text": "こんにちは"},
        {"start": 2.0, "end": 4.0, "text": "私の名前は田中です"},
        {"start": 4.0, "end": 6.0, "text": "よろしくお願いします"},
        {"start": 6.0, "end": 8.0, "text": "今日は良い天気ですね"},
        {"start": 8.0, "end": 10.0, "text": "映画を見に行きませんか？"},
    ]
    
    # 初始化翻译器
    translator_config = config.translator_config.get('ollama', {})
    translator = EnhancedOllamaTranslator(translator_config)
    
    # 检查翻译器是否可用
    if not translator.is_available():
        print("❌ Ollama翻译器不可用，请检查Ollama服务是否运行")
        return False
    
    print("✅ Ollama翻译器可用，开始测试...")
    print("-" * 50)
    
    try:
        # 测试带进度回调的翻译
        start_time = time.time()
        translated_subtitles = translator.translate_subtitles(
            test_subtitles, 
            target_language="zh",
            progress_callback=progress_callback
        )
        end_time = time.time()
        
        print("-" * 50)
        print(f"✅ 翻译完成！耗时: {end_time - start_time:.2f}秒")
        print("\n翻译结果:")
        for i, (orig, trans) in enumerate(zip(test_subtitles, translated_subtitles)):
            print(f"{i+1}. 原文: {orig['text']}")
            print(f"   译文: {trans['text']}")
            print()
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_progress_with_batch():
    """测试批量翻译的进度回调"""
    print("\n" + "="*60)
    print("测试批量翻译进度回调功能...")
    
    # 创建更多测试数据
    test_texts = [
        "おはようございます",
        "今日はどうですか？",
        "コーヒーを飲みませんか？",
        "美しい桜の花",
        "新しい本を読みました",
        "友達と映画を見ました",
        "明日は雨が降るでしょう",
        "この料理はとても美味しいです"
    ]
    
    # 初始化翻译器
    translator_config = config.translator_config.get('ollama', {})
    translator = EnhancedOllamaTranslator(translator_config)
    
    if not translator.is_available():
        print("❌ Ollama翻译器不可用")
        return False
    
    print("✅ 开始批量翻译测试...")
    print("-" * 50)
    
    try:
        start_time = time.time()
        translated_texts = translator.translate_batch(
            test_texts,
            target_language="zh",
            progress_callback=progress_callback
        )
        end_time = time.time()
        
        print("-" * 50)
        print(f"✅ 批量翻译完成！耗时: {end_time - start_time:.2f}秒")
        print("\n批量翻译结果:")
        for i, (orig, trans) in enumerate(zip(test_texts, translated_texts)):
            print(f"{i+1}. 原文: {orig}")
            print(f"   译文: {trans}")
            print()
        
        return True
        
    except Exception as e:
        print(f"❌ 批量翻译测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("字幕翻译进度条功能测试")
    print("="*60)
    
    # 测试字幕翻译进度
    success1 = test_progress_with_ollama()
    
    # 测试批量翻译进度
    success2 = test_progress_with_batch()
    
    print("\n" + "="*60)
    if success1 and success2:
        print("🎉 所有测试通过！进度条功能正常工作")
    else:
        print("⚠️  部分测试失败，请检查配置和服务状态")
    
    print("\n提示: 在实际UI中，这些进度信息会显示在进度条和状态标签中")