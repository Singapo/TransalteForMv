#!/usr/bin/env python3
"""
字幕提取速度测试脚本
"""

import time
import os
import torch
import whisper
from core.subtitle_extractor import SubtitleExtractor
from utils.config import Config

def test_subtitle_extraction_speed():
    """测试字幕提取速度"""
    print("=" * 60)
    print("字幕提取速度测试")
    print("=" * 60)
    
    # 检查测试音频文件
    test_files = [
        "temp_hhd800.com@mida00261_4K60fps.wav",
        "temp_output.wav"
    ]
    
    test_audio = None
    for file in test_files:
        if os.path.exists(file):
            test_audio = file
            break
    
    if not test_audio:
        print("❌ 未找到测试音频文件")
        return
    
    # 获取音频文件信息
    file_size = os.path.getsize(test_audio) / (1024 * 1024)  # MB
    print(f"测试文件: {test_audio}")
    print(f"文件大小: {file_size:.2f} MB")
    
    # 加载配置
    config = Config()
    
    # 测试不同质量模式
    quality_modes = [
        ("fast", "tiny"),
        ("balanced", "base"),
        ("good", "small"),
        ("best", "medium")
    ]
    
    results = {}
    
    for mode_name, model_name in quality_modes:
        print(f"\n{'='*40}")
        print(f"测试模式: {mode_name} (模型: {model_name})")
        print(f"{'='*40}")
        
        try:
            # 创建字幕提取器
            extractor = SubtitleExtractor(config)
            
            # 测试提取速度
            start_time = time.time()
            subtitles = extractor.extract_subtitle_with_quality_options(
                test_audio, 
                language="ja", 
                quality_mode=mode_name
            )
            end_time = time.time()
            
            extraction_time = end_time - start_time
            subtitle_count = len(subtitles)
            
            print(f"✅ 提取完成")
            print(f"提取时间: {extraction_time:.2f}秒")
            print(f"字幕条数: {subtitle_count}")
            print(f"处理速度: {file_size/extraction_time:.2f} MB/秒")
            
            # 显示前几条字幕
            print(f"前3条字幕:")
            for i, subtitle in enumerate(subtitles[:3]):
                print(f"  {i+1}. [{subtitle['start']:.1f}s-{subtitle['end']:.1f}s] {subtitle['text'][:50]}...")
            
            results[mode_name] = {
                'time': extraction_time,
                'count': subtitle_count,
                'speed': file_size/extraction_time,
                'model': model_name,
                'success': True
            }
            
        except Exception as e:
            print(f"❌ 测试失败: {e}")
            results[mode_name] = {
                'success': False,
                'error': str(e)
            }
    
    # 显示性能对比
    print(f"\n{'='*60}")
    print("性能对比总结")
    print(f"{'='*60}")
    
    print(f"{'模式':<12} {'模型':<8} {'时间(秒)':<10} {'字幕数':<8} {'速度(MB/s)':<12}")
    print("-" * 60)
    
    for mode_name, result in results.items():
        if result['success']:
            print(f"{mode_name:<12} {result['model']:<8} {result['time']:<10.2f} {result['count']:<8} {result['speed']:<12.2f}")
        else:
            print(f"{mode_name:<12} 失败")
    
    # 性能建议
    print(f"\n{'='*40}")
    print("性能分析和建议")
    print(f"{'='*40}")
    
    if 'balanced' in results and results['balanced']['success']:
        balanced_time = results['balanced']['time']
        if balanced_time > 60:
            print("⚠️ 提取速度较慢，可能原因：")
            print("  1. 音频文件较大")
            print("  2. CPU/GPU性能不足")
            print("  3. 模型加载时间较长")
            print("  4. 内存不足导致交换")
        elif balanced_time > 30:
            print("⚠️ 提取速度一般，建议：")
            print("  1. 使用更快的模式(fast)")
            print("  2. 确保GPU加速已启用")
        else:
            print("✅ 提取速度正常")
    
    return results

def test_gpu_status():
    """测试GPU状态"""
    print(f"\n{'='*40}")
    print("GPU状态检查")
    print(f"{'='*40}")
    
    print(f"CUDA可用: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU设备: {torch.cuda.get_device_name()}")
        print(f"显存使用: {torch.cuda.memory_allocated()/1024**3:.2f} GB")
        print(f"显存总量: {torch.cuda.get_device_properties(0).total_memory/1024**3:.2f} GB")
    
    # 测试Whisper模型设备
    try:
        print("\n测试Whisper模型设备...")
        model = whisper.load_model("base", device="auto")
        device = next(model.parameters()).device
        print(f"Whisper模型设备: {device}")
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception as e:
        print(f"Whisper模型测试失败: {e}")

if __name__ == "__main__":
    test_gpu_status()
    test_subtitle_extraction_speed()