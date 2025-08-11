#!/usr/bin/env python3
"""
GPU加速测试脚本 - 验证Whisper是否使用GPU
"""

import torch
import whisper
import time
import os
import sys
from utils.config import Config

def test_whisper_gpu():
    """测试Whisper GPU加速"""
    print("=" * 60)
    print("Whisper GPU加速测试")
    print("=" * 60)
    
    # 检查CUDA可用性
    print(f"CUDA可用: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"CUDA设备数量: {torch.cuda.device_count()}")
        print(f"当前CUDA设备: {torch.cuda.current_device()}")
        print(f"设备名称: {torch.cuda.get_device_name()}")
        print(f"显存总量: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
    
    # 加载配置
    config = Config()
    
    # 测试不同设备设置
    devices_to_test = ['cpu']
    if torch.cuda.is_available():
        devices_to_test.append('cuda')
    
    # 创建测试音频文件（如果不存在）
    test_audio = "temp_test_audio.wav"
    if not os.path.exists(test_audio):
        print(f"\n警告: 测试音频文件 {test_audio} 不存在")
        print("请确保有音频文件用于测试")
        return
    
    results = {}
    
    for device in devices_to_test:
        print(f"\n{'='*40}")
        print(f"测试设备: {device}")
        print(f"{'='*40}")
        
        try:
            # 加载模型
            print(f"正在加载Whisper模型到 {device}...")
            start_time = time.time()
            model = whisper.load_model("base", device=device)
            load_time = time.time() - start_time
            print(f"模型加载时间: {load_time:.2f}秒")
            
            # 检查模型设备
            model_device = next(model.parameters()).device
            print(f"模型实际设备: {model_device}")
            
            # 执行转录测试
            print("开始转录测试...")
            start_time = time.time()
            result = model.transcribe(test_audio, language="ja", verbose=False)
            transcribe_time = time.time() - start_time
            
            print(f"转录时间: {transcribe_time:.2f}秒")
            print(f"识别文本: {result['text'][:100]}...")
            
            results[device] = {
                'load_time': load_time,
                'transcribe_time': transcribe_time,
                'success': True,
                'device': str(model_device)
            }
            
            # 清理内存
            del model
            if device == 'cuda':
                torch.cuda.empty_cache()
                
        except Exception as e:
            print(f"设备 {device} 测试失败: {e}")
            results[device] = {
                'success': False,
                'error': str(e)
            }
    
    # 显示结果对比
    print(f"\n{'='*60}")
    print("测试结果对比")
    print(f"{'='*60}")
    
    for device, result in results.items():
        if result['success']:
            print(f"{device.upper()}:")
            print(f"  模型加载时间: {result['load_time']:.2f}秒")
            print(f"  转录时间: {result['transcribe_time']:.2f}秒")
            print(f"  实际设备: {result['device']}")
        else:
            print(f"{device.upper()}: 失败 - {result['error']}")
    
    # 性能对比
    if 'cpu' in results and 'cuda' in results and results['cpu']['success'] and results['cuda']['success']:
        cpu_time = results['cpu']['transcribe_time']
        gpu_time = results['cuda']['transcribe_time']
        speedup = cpu_time / gpu_time
        print(f"\nGPU加速比: {speedup:.2f}x")
        if speedup > 1.5:
            print("✅ GPU加速效果显著")
        elif speedup > 1.1:
            print("⚠️ GPU加速效果一般")
        else:
            print("❌ GPU加速效果不明显")

def test_subtitle_extractor_gpu():
    """测试字幕提取器的GPU配置"""
    print(f"\n{'='*60}")
    print("字幕提取器GPU配置测试")
    print(f"{'='*60}")
    
    try:
        from core.subtitle_extractor import SubtitleExtractor
        
        # 加载配置
        config = Config()
        
        # 创建字幕提取器
        extractor = SubtitleExtractor(config)
        
        # 检查配置的设备
        device_config = config.get('whisper.device', 'cpu')
        print(f"配置的设备: {device_config}")
        
        # 加载模型
        model_name = config.get('whisper.model', 'base')
        print(f"正在加载模型: {model_name}")
        
        success = extractor.load_model(model_name)
        if success:
            print("✅ 模型加载成功")
            
            # 检查实际设备
            if extractor.model:
                actual_device = next(extractor.model.parameters()).device
                print(f"模型实际设备: {actual_device}")
                
                if 'cuda' in str(actual_device):
                    print("✅ 字幕提取器正在使用GPU")
                else:
                    print("⚠️ 字幕提取器正在使用CPU")
        else:
            print("❌ 模型加载失败")
            
    except Exception as e:
        print(f"字幕提取器测试失败: {e}")

if __name__ == "__main__":
    # 检查测试音频文件
    test_files = ["temp_test_audio.wav", "temp_output.wav", "temp_hhd800.com@mida00261_4K60fps.wav"]
    test_audio = None
    
    for file in test_files:
        if os.path.exists(file):
            test_audio = file
            break
    
    if test_audio:
        print(f"使用测试音频文件: {test_audio}")
        # 临时创建符合测试脚本期望的文件名
        if test_audio != "temp_test_audio.wav":
            import shutil
            shutil.copy(test_audio, "temp_test_audio.wav")
        
        test_whisper_gpu()
    else:
        print("未找到测试音频文件，跳过Whisper性能测试")
    
    test_subtitle_extractor_gpu()
    
    # 清理临时文件
    if os.path.exists("temp_test_audio.wav") and test_audio != "temp_test_audio.wav":
        os.remove("temp_test_audio.wav")