#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPU翻译性能测试脚本
"""

import time
import torch
from core.translator_factory import TranslatorManager
from utils.config import config

def test_gpu_translation():
    """测试GPU翻译性能"""
    print("=" * 60)
    print("GPU翻译性能测试")
    print("=" * 60)
    
    # 检查GPU状态
    print(f"PyTorch版本: {torch.__version__}")
    print(f"CUDA可用: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        print(f"显存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
    print("-" * 60)
    
    # 加载配置
    translator_config = config.translator_config
    
    # 初始化翻译管理器
    translator_manager = TranslatorManager(translator_config)
    
    # 获取Ollama翻译器
    ollama_translator = translator_manager.get_translator('ollama')
    if not ollama_translator:
        print("❌ Ollama翻译器未配置")
        return
    
    print("✅ Ollama翻译器已初始化")
    
    # 测试文本
    test_texts = [
        "Hello, how are you today?",
        "This is a test of the translation system.",
        "Machine learning and artificial intelligence are transforming the world.",
        "The quick brown fox jumps over the lazy dog. This is a longer sentence to test translation performance.",
        "In the field of computer science, GPU acceleration has become increasingly important for deep learning applications."
    ]
    
    print(f"\n开始翻译测试 (共{len(test_texts)}个文本)...")
    print("-" * 60)
    
    total_start_time = time.time()
    success_count = 0
    
    for i, text in enumerate(test_texts, 1):
        print(f"\n测试 {i}/{len(test_texts)}:")
        print(f"原文: {text}")
        
        start_time = time.time()
        try:
            result = ollama_translator.translate_text(text, target_language="中文")
            end_time = time.time()
            
            if result and result.strip():
                print(f"译文: {result}")
                print(f"⏱️ 耗时: {end_time - start_time:.2f}秒")
                success_count += 1
            else:
                print("❌ 翻译结果为空")
        except Exception as e:
            end_time = time.time()
            print(f"❌ 翻译失败: {e}")
            print(f"⏱️ 耗时: {end_time - start_time:.2f}秒")
    
    total_end_time = time.time()
    total_time = total_end_time - total_start_time
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    print(f"总测试数量: {len(test_texts)}")
    print(f"成功翻译: {success_count}")
    print(f"成功率: {success_count/len(test_texts)*100:.1f}%")
    print(f"总耗时: {total_time:.2f}秒")
    print(f"平均耗时: {total_time/len(test_texts):.2f}秒/条")
    
    if torch.cuda.is_available():
        print(f"\n🚀 GPU加速状态: 已启用")
        print(f"💡 提示: 如果看到兼容性警告，这是正常的，GPU仍在工作")
    else:
        print(f"\n⚠️ GPU加速状态: 未启用")

if __name__ == "__main__":
    test_gpu_translation()