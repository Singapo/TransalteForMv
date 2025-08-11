#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
成人内容翻译速度和效果测试脚本
"""

import time
import json
from core.translator_factory import TranslatorFactory

def test_adult_translation():
    """测试成人内容翻译的速度和效果"""
    print("="*60)
    print("成人内容翻译速度和效果测试")
    print("="*60)
    
    # 加载配置
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 测试文本（模拟成人影片台词）
    test_texts = [
        "気持ちいい...",
        "もっと激しく...",
        "あなたが好き...",
        "一緒にいたい...",
        "触って...",
        "愛してる...",
        "もう我慢できない...",
        "あなたのものになりたい...",
        "今夜は特別な夜にしましょう...",
        "あなたと一緒にいると幸せ..."
    ]
    
    # 测试不同翻译器
    translators_to_test = ["ollama", "enhanced_ollama"]
    
    for translator_name in translators_to_test:
        print(f"\n{'='*20} {translator_name.upper()} 翻译器测试 {'='*20}")
        
        try:
            # 创建翻译器
            translator = TranslatorFactory.create_translator(translator_name, config)
            
            total_time = 0
            total_chars = 0
            
            print(f"{'原文':^20} | {'翻译结果':^30} | {'耗时(秒)':^10}")
            print("-" * 70)
            
            for text in test_texts:
                start_time = time.time()
                
                # 执行翻译
                result = translator.translate_text(text, target_language="中文")
                
                end_time = time.time()
                translation_time = end_time - start_time
                
                total_time += translation_time
                total_chars += len(text)
                
                # 显示结果
                print(f"{text:^20} | {result[:30]:^30} | {translation_time:^10.2f}")
            
            # 计算平均速度
            avg_time_per_text = total_time / len(test_texts)
            chars_per_second = total_chars / total_time
            
            print(f"\n{translator_name} 性能统计:")
            print(f"总耗时: {total_time:.2f}秒")
            print(f"平均每条翻译耗时: {avg_time_per_text:.2f}秒")
            print(f"翻译速度: {chars_per_second:.1f}字符/秒")
            
            # 速度评估
            if avg_time_per_text < 2.0:
                print("✅ 翻译速度: 优秀")
            elif avg_time_per_text < 4.0:
                print("✅ 翻译速度: 良好")
            elif avg_time_per_text < 6.0:
                print("⚠️ 翻译速度: 一般")
            else:
                print("❌ 翻译速度: 较慢")
                
        except Exception as e:
            print(f"❌ {translator_name} 翻译器测试失败: {e}")

def test_batch_translation():
    """测试批量翻译性能"""
    print(f"\n{'='*60}")
    print("批量翻译性能测试")
    print("="*60)
    
    # 加载配置
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 批量测试文本
    batch_texts = [
        "1. 気持ちいい...",
        "2. もっと激しく...", 
        "3. あなたが好き...",
        "4. 一緒にいたい...",
        "5. 触って...",
        "6. 愛してる...",
        "7. もう我慢できない...",
        "8. あなたのものになりたい...",
        "9. 今夜は特別な夜にしましょう...",
        "10. あなたと一緒にいると幸せ..."
    ]
    
    try:
        # 使用enhanced_ollama进行批量翻译
        translator = TranslatorFactory.create_translator("enhanced_ollama", config)
        
        print("开始批量翻译测试...")
        start_time = time.time()
        
        # 批量翻译
        batch_text = "\n".join(batch_texts)
        result = translator.translate_batch(batch_texts, target_language="中文")
        
        end_time = time.time()
        batch_time = end_time - start_time
        
        print(f"批量翻译耗时: {batch_time:.2f}秒")
        print(f"平均每条耗时: {batch_time/len(batch_texts):.2f}秒")
        
        print("\n批量翻译结果:")
        for i, translation in enumerate(result):
            print(f"{i+1:2d}. {translation}")
            
    except Exception as e:
        print(f"❌ 批量翻译测试失败: {e}")

def test_translation_quality():
    """测试翻译质量"""
    print(f"\n{'='*60}")
    print("翻译质量测试")
    print("="*60)
    
    # 加载配置
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # 质量测试文本（包含不同类型的成人内容）
    quality_tests = [
        {
            "text": "あなたと一緒にいると、心が躍ります",
            "type": "情感表达"
        },
        {
            "text": "もっと近くに来て...",
            "type": "暗示性语言"
        },
        {
            "text": "今夜は忘れられない夜にしましょう",
            "type": "情境描述"
        },
        {
            "text": "あなたの優しい手が好き",
            "type": "身体接触"
        }
    ]
    
    try:
        translator = TranslatorFactory.create_translator("enhanced_ollama", config)
        
        print(f"{'类型':^15} | {'原文':^25} | {'翻译结果':^30}")
        print("-" * 80)
        
        for test in quality_tests:
            result = translator.translate_text(test["text"], target_language="中文")
            print(f"{test['type']:^15} | {test['text']:^25} | {result:^30}")
            
    except Exception as e:
        print(f"❌ 翻译质量测试失败: {e}")

if __name__ == "__main__":
    test_adult_translation()
    test_batch_translation()
    test_translation_quality()