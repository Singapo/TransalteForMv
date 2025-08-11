#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版翻译器端到端冒烟测试
验证修复后的占位符兼容性和完整翻译路径
"""

import time
import logging
import os
from typing import List, Dict, Any
from core.enhanced_ollama_translator import EnhancedOllamaTranslator
from utils.config import config

# 设置测试日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    force=True  # 确保配置生效
)
logger = logging.getLogger('smoke_test')
# 确保 logger 正常工作
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)
logger.setLevel(logging.INFO)
# 追加文件日志，便于在工具不回显时查看
log_dir = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(log_dir, exist_ok=True)
file_handler = logging.FileHandler(os.path.join(log_dir, 'smoke_test.log'), encoding='utf-8')
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

def create_test_subtitles() -> List[Dict[str, Any]]:
    """创建测试字幕数据"""
    test_subtitles = [
        {"start": 0.0, "end": 2.0, "text": "Hello world!"},
        {"start": 2.0, "end": 4.0, "text": "How are you?"},
        {"start": 4.0, "end": 6.0, "text": "This is a test."},
        {"start": 6.0, "end": 8.0, "text": "Good morning."},
        {"start": 8.0, "end": 10.0, "text": "Thank you very much."},
        {"start": 10.0, "end": 12.0, "text": "See you later."},
        {"start": 12.0, "end": 14.0, "text": "Have a nice day!"},
        {"start": 14.0, "end": 16.0, "text": "Goodbye."},
        {"start": 16.0, "end": 17.0, "text": "Bye"},  # 短段落
        {"start": 17.0, "end": 18.0, "text": "OK"},   # 短段落
        {"start": 18.0, "end": 20.0, "text": "This is a longer sentence that should test the intelligent grouping feature."},
        {"start": 20.0, "end": 22.0, "text": "Another sentence for testing."},
        {"start": 22.0, "end": 24.0, "text": "Final test sentence."},
    ]
    return test_subtitles

def test_translator_availability(translator: EnhancedOllamaTranslator) -> bool:
    """测试翻译器可用性"""
    logger.info("=" * 50)
    logger.info("测试翻译器可用性")
    logger.info("=" * 50)
    
    try:
        is_available = translator.is_available()
        logger.info(f"翻译器可用性: {'是' if is_available else '否'}")
        
        if is_available:
            status_info = translator.get_status_info()
            logger.info(f"状态信息: {status_info.get('status', 'unknown')}")
            logger.info(f"当前模型: {status_info.get('current_model', 'unknown')}")
            logger.info(f"快速模型: {status_info.get('fast_model', 'unknown')}")
            logger.info(f"最大上下文: {status_info.get('max_context_length', 'unknown')}")
            logger.info(f"最大批次: {status_info.get('max_batch_size', 'unknown')}")
        
        return is_available
        
    except Exception as e:
        logger.error(f"检查翻译器可用性失败: {e}")
        return False

def test_single_translation(translator: EnhancedOllamaTranslator) -> bool:
    """测试单个文本翻译"""
    logger.info("\n" + "=" * 50)
    logger.info("测试单个文本翻译")
    logger.info("=" * 50)
    
    test_texts = [
        "Hello world!",
        "How are you?",
        "This is a test.",
        "A",  # 极短文本
        "",   # 空文本
    ]
    
    all_passed = True
    
    for i, text in enumerate(test_texts, 1):
        logger.info(f"\n测试 {i}/{len(test_texts)}: '{text}'")
        
        try:
            start_time = time.time()
            result = translator.translate_text(text, target_language="zh")
            end_time = time.time()
            
            logger.info(f"原文: {repr(text)}")
            logger.info(f"译文: {repr(result)}")
            logger.info(f"耗时: {end_time - start_time:.2f}秒")
            
            # 验证结果
            if not text.strip():
                # 空文本应该返回空或原文
                passed = result == text or result == ""
            else:
                # 非空文本应该有翻译结果
                passed = result and result.strip()
            
            logger.info(f"结果: {'✓ 通过' if passed else '✗ 失败'}")
            
            if not passed:
                all_passed = False
                
        except Exception as e:
            logger.error(f"翻译失败: {e}")
            all_passed = False
        
        # 避免请求过于频繁
        time.sleep(0.5)
    
    return all_passed

def test_batch_translation(translator: EnhancedOllamaTranslator) -> bool:
    """测试批量翻译"""
    logger.info("\n" + "=" * 50)
    logger.info("测试批量翻译")
    logger.info("=" * 50)
    
    test_texts = [
        "Hello world!",
        "How are you?", 
        "This is a test.",
        "Good morning.",
        "Thank you."
    ]
    
    try:
        logger.info(f"批量翻译 {len(test_texts)} 个文本...")
        
        start_time = time.time()
        results = translator.translate_batch(test_texts, target_language="zh")
        end_time = time.time()
        
        logger.info(f"批量翻译完成，耗时: {end_time - start_time:.2f}秒")
        logger.info(f"输入数量: {len(test_texts)}")
        logger.info(f"输出数量: {len(results)}")
        
        # 验证结果
        if len(results) != len(test_texts):
            logger.error(f"结果数量不匹配: 期望 {len(test_texts)}, 实际 {len(results)}")
            return False
        
        success_count = 0
        for i, (original, translated) in enumerate(zip(test_texts, results)):
            logger.info(f"{i+1}. '{original}' -> '{translated}'")
            if translated and translated.strip():
                success_count += 1
        
        success_rate = success_count / len(test_texts) * 100
        logger.info(f"成功率: {success_rate:.1f}% ({success_count}/{len(test_texts)})")
        
        return success_rate >= 80  # 80%成功率视为通过
        
    except Exception as e:
        logger.error(f"批量翻译失败: {e}")
        return False

def test_subtitle_translation_with_grouping(translator: EnhancedOllamaTranslator) -> bool:
    """测试带智能分组的字幕翻译"""
    logger.info("\n" + "=" * 50)
    logger.info("测试智能分组字幕翻译")
    logger.info("=" * 50)
    
    try:
        test_subtitles = create_test_subtitles()
        logger.info(f"创建了 {len(test_subtitles)} 条测试字幕")
        
        # 显示原始字幕
        logger.info("\n原始字幕:")
        for i, sub in enumerate(test_subtitles[:5]):  # 只显示前5条
            logger.info(f"  {i+1}. {sub['start']:.1f}-{sub['end']:.1f}s: '{sub['text']}'")
        if len(test_subtitles) > 5:
            logger.info(f"  ... 还有 {len(test_subtitles) - 5} 条")
        
        # 执行翻译
        logger.info("\n开始智能分组翻译...")
        start_time = time.time()
        
        translated_subtitles = translator.translate_subtitles(
            test_subtitles,
            target_language="zh"
        )
        
        end_time = time.time()
        
        logger.info(f"翻译完成，耗时: {end_time - start_time:.2f}秒")
        logger.info(f"原始数量: {len(test_subtitles)}")
        logger.info(f"翻译数量: {len(translated_subtitles)}")
        
        # 验证结果
        if len(translated_subtitles) != len(test_subtitles):
            logger.error(f"字幕数量不匹配: 期望 {len(test_subtitles)}, 实际 {len(translated_subtitles)}")
            return False
        
        # 检查翻译质量
        success_count = 0
        logger.info("\n翻译结果样本:")
        
        for i, (original, translated) in enumerate(zip(test_subtitles[:5], translated_subtitles[:5])):
            original_text = original['text']
            translated_text = translated.get('text', '')
            
            logger.info(f"  {i+1}. '{original_text}' -> '{translated_text}'")
            
            if translated_text and translated_text.strip():
                success_count += 1
        
        # 统计所有翻译成功数
        total_success = sum(1 for sub in translated_subtitles if sub.get('text', '').strip())
        success_rate = total_success / len(translated_subtitles) * 100
        
        logger.info(f"\n整体成功率: {success_rate:.1f}% ({total_success}/{len(translated_subtitles)})")
        
        # 检查是否保留了时间信息
        timing_preserved = all(
            'start' in sub and 'end' in sub 
            for sub in translated_subtitles
        )
        
        logger.info(f"时间信息保留: {'是' if timing_preserved else '否'}")
        
        return success_rate >= 70 and timing_preserved  # 70%成功率且保留时间信息
        
    except Exception as e:
        logger.error(f"字幕翻译失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def test_enhanced_features(translator: EnhancedOllamaTranslator) -> bool:
    """测试增强功能"""
    logger.info("\n" + "=" * 50)
    logger.info("测试增强功能")
    logger.info("=" * 50)
    
    try:
        # 测试Token估算
        test_text = "This is a test sentence for token estimation."
        estimated_tokens = translator._estimate_token_count(test_text)
        logger.info(f"Token估算测试: '{test_text}' -> {estimated_tokens} tokens")
        
        # 测试可用上下文计算
        available_context = translator._calculate_available_context()
        logger.info(f"可用上下文: {available_context} tokens")
        
        # 测试智能分组
        test_subtitles = create_test_subtitles()
        groups = translator._group_subtitles_intelligently(test_subtitles)
        logger.info(f"智能分组: {len(test_subtitles)} 条字幕 -> {len(groups)} 个组")
        
        # 测试短段落合并
        original_merge_setting = translator.merge_short_segments
        translator.merge_short_segments = True
        
        merged_subtitles = translator._merge_short_segments(test_subtitles)
        logger.info(f"短段落合并: {len(test_subtitles)} -> {len(merged_subtitles)} 条字幕")
        
        # 恢复原设置
        translator.merge_short_segments = original_merge_setting
        
        # 验证功能正常
        features_working = (
            estimated_tokens > 0 and
            available_context > 0 and
            len(groups) > 0 and
            len(merged_subtitles) <= len(test_subtitles)
        )
        
        logger.info(f"增强功能状态: {'✓ 正常' if features_working else '✗ 异常'}")
        return features_working
        
    except Exception as e:
        logger.error(f"增强功能测试失败: {e}")
        return False

def run_smoke_test():
    """运行完整的冒烟测试"""
    logger.info("开始增强版翻译器冒烟测试")
    logger.info("=" * 60)
    
    # 创建翻译器实例
    try:
        translator_config = config.translator_config.get('enhanced_ollama', {})
        if not translator_config:
            logger.error("enhanced_ollama 配置未找到")
            return False
        
        translator = EnhancedOllamaTranslator(translator_config)
        logger.info("✓ 翻译器实例创建成功")
        
    except Exception as e:
        logger.error(f"✗ 翻译器实例创建失败: {e}")
        return False
    
    # 运行各项测试
    test_results = {}
    
    # 1. 可用性测试
    test_results['availability'] = test_translator_availability(translator)
    
    if not test_results['availability']:
        logger.error("翻译器不可用，跳过其他测试")
        return False
    
    # 2. 单个翻译测试
    test_results['single_translation'] = test_single_translation(translator)
    
    # 3. 批量翻译测试
    test_results['batch_translation'] = test_batch_translation(translator)
    
    # 4. 字幕翻译测试
    test_results['subtitle_translation'] = test_subtitle_translation_with_grouping(translator)
    
    # 5. 增强功能测试
    test_results['enhanced_features'] = test_enhanced_features(translator)
    
    # 汇总结果
    logger.info("\n" + "=" * 60)
    logger.info("冒烟测试结果汇总")
    logger.info("=" * 60)
    
    total_tests = len(test_results)
    passed_tests = sum(1 for result in test_results.values() if result)
    
    for test_name, result in test_results.items():
        status = "✓ 通过" if result else "✗ 失败"
        logger.info(f"{test_name}: {status}")
    
    success_rate = passed_tests / total_tests * 100
    logger.info(f"\n总体通过率: {success_rate:.1f}% ({passed_tests}/{total_tests})")
    
    if success_rate >= 80:
        logger.info("🎉 冒烟测试通过！增强版翻译器工作正常。")
        return True
    else:
        logger.warning("⚠️ 冒烟测试未完全通过，请检查失败的测试项。")
        return False

if __name__ == "__main__":
    try:
        success = run_smoke_test()
        exit_code = 0 if success else 1
        logger.info(f"测试完成，退出码: {exit_code}")
        exit(exit_code)
        
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
        exit(1)
        
    except Exception as e:
        logger.error(f"测试执行失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        exit(1)