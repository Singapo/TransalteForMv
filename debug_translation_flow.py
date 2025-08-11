#!/usr/bin/env python3
"""
调试翻译流程问题
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.config import config
from core.translator_factory import TranslatorManager

def test_translation_flow():
    """测试翻译流程"""
    print("=" * 60)
    print("调试翻译流程问题")
    print("=" * 60)
    
    # 模拟 SimpleWorkerThread 的翻译逻辑
    translator_type = "ollama"  # 这是修复后的映射
    target_language = "zh"
    
    print(f"翻译器类型: {translator_type}")
    print(f"目标语言: {target_language}")
    
    # 创建测试字幕
    test_subtitles = [
        {"start": 0.0, "end": 2.0, "text": "こんにちは"},
        {"start": 2.0, "end": 4.0, "text": "元気ですか？"},
        {"start": 4.0, "end": 6.0, "text": "今日はいい天気ですね"}
    ]
    
    print(f"测试字幕数量: {len(test_subtitles)}")
    
    try:
        # 步骤1: 创建翻译器管理器
        print("\n--- 步骤1: 创建翻译器管理器 ---")
        translator_manager = TranslatorManager(config.translator_config)
        print("翻译器管理器创建成功")
        
        # 步骤2: 获取翻译器
        print("\n--- 步骤2: 获取翻译器 ---")
        translator = translator_manager.get_translator(translator_type)
        print(f"翻译器获取: {'成功' if translator else '失败'}")
        
        if translator:
            print(f"翻译器类型: {type(translator).__name__}")
            
            # 步骤3: 检查可用性
            print("\n--- 步骤3: 检查翻译器可用性 ---")
            is_available = translator.is_available()
            print(f"翻译器可用性: {'可用' if is_available else '不可用'}")
            
            if is_available:
                # 步骤4: 执行翻译
                print("\n--- 步骤4: 执行翻译 ---")
                print("开始翻译字幕...")
                
                translated_subtitles = translator.translate_subtitles(
                    test_subtitles, target_language
                )
                
                print(f"翻译完成，结果数量: {len(translated_subtitles)}")
                
                # 显示翻译结果
                print("\n--- 翻译结果 ---")
                for i, (original, translated) in enumerate(zip(test_subtitles, translated_subtitles)):
                    print(f"{i+1}. 原文: {original['text']}")
                    print(f"   译文: {translated['text']}")
                    print()
                
            else:
                print("翻译器不可用，将返回原字幕")
                if hasattr(translator, 'get_status_info'):
                    try:
                        status_info = translator.get_status_info()
                        print(f"状态信息: {status_info}")
                    except Exception as e:
                        print(f"获取状态信息失败: {e}")
        else:
            print("无法获取翻译器")
            
    except Exception as e:
        print(f"翻译流程出错: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

if __name__ == "__main__":
    test_translation_flow()