#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速翻译测试脚本 - 诊断当前翻译问题
"""

import time
from core.translator_factory import TranslatorManager
from utils.config import config

def test_current_translation_issue():
    """测试当前翻译问题"""
    print("=" * 50)
    print("快速翻译诊断测试")
    print("=" * 50)
    
    # 初始化翻译管理器
    translator_config = config.translator_config
    translator_manager = TranslatorManager(translator_config)
    
    # 获取Ollama翻译器
    ollama_translator = translator_manager.get_translator('ollama')
    if not ollama_translator:
        print("❌ Ollama翻译器未配置")
        return
    
    print("✅ Ollama翻译器已初始化")
    
    # 测试从日志中看到的问题文本类型
    test_texts = [
        "おぉー",  # 简单的日文感叹词
        "おっ",   # 另一个感叹词
        "thought", # 英文单词
        "東ストック", # 日文词汇
        "うおう",  # 感叹词
        "したい if", # 混合文本
        "",        # 空文本
        " ",       # 空白文本
    ]
    
    print(f"\n开始测试问题文本 (共{len(test_texts)}个)...")
    print("-" * 50)
    
    for i, text in enumerate(test_texts, 1):
        print(f"\n测试 {i}/{len(test_texts)}:")
        print(f"原文: '{text}' (长度: {len(text)})")
        
        if not text.strip():
            print("⚠️ 空文本，跳过翻译")
            continue
        
        start_time = time.time()
        try:
            result = ollama_translator.translate_text(text, target_language="中文")
            end_time = time.time()
            
            if result and result.strip():
                print(f"✅ 译文: {result}")
                print(f"⏱️ 耗时: {end_time - start_time:.2f}秒")
            else:
                print("❌ 翻译结果为空")
                print(f"⏱️ 耗时: {end_time - start_time:.2f}秒")
        except Exception as e:
            end_time = time.time()
            print(f"❌ 翻译失败: {e}")
            print(f"⏱️ 耗时: {end_time - start_time:.2f}秒")
        
        # 添加延迟避免请求过于频繁
        time.sleep(1)
    
    print("\n" + "=" * 50)
    print("诊断建议:")
    print("1. 如果短文本翻译失败，考虑启用快速模式")
    print("2. 如果所有翻译都失败，检查Ollama服务状态")
    print("3. 如果部分成功，可能是请求频率过高")
    print("4. 空文本和过短文本应该被过滤")

if __name__ == "__main__":
    test_current_translation_issue()