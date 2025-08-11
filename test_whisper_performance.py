#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Whisper性能测试脚本 - 测试不同模型和设备的字幕提取性能
"""

import time
import json
import torch
import whisper
import numpy as np
import os
from core.subtitle_extractor import SubtitleExtractor
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("whisper_test")

def test_whisper_models():
    """测试不同Whisper模型的性能"""
    print("="*50)
    print("Whisper模型性能测试")
    print("="*50)
    
    # 检查CUDA可用性
    cuda_available = torch.cuda.is_available()
    print(f"CUDA可用: {cuda_available}")
    if cuda_available:
        device_name = torch.cuda.get_device_name()
        memory_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
        print(f"GPU设备: {device_name}")
        print(f"显存: {memory_gb:.1f} GB")
    
    # 加载配置
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    whisper_config = config.get('whisper', {})
    print(f"配置的设备: {whisper_config.get('device', 'cpu')}")
    print(f"配置的模型: {whisper_config.get('model', 'base')}")
    
    # 创建测试音频（5秒静音）
    sample_rate = 16000
    duration = 10  # 10秒
    test_audio = np.zeros(sample_rate * duration, dtype=np.float32)
    
    # 测试不同模型
    models_to_test = ["tiny", "base"]
    devices_to_test = ["cpu"]
    if cuda_available:
        devices_to_test.append("cuda")
    
    results = []
    
    for model_name in models_to_test:
        for device in devices_to_test:
            print(f"\n测试 {model_name} 模型在 {device} 上的性能...")
            
            try:
                # 加载模型
                start_load = time.time()
                model = whisper.load_model(model_name, device=device)
                load_time = time.time() - start_load
                print(f"模型加载时间: {load_time:.2f}秒")
                
                # 转录测试
                start_time = time.time()
                result = model.transcribe(test_audio)
                process_time = time.time() - start_time
                
                # 计算性能指标
                real_time_factor = duration / process_time
                
                print(f"处理时间: {process_time:.2f}秒")
                print(f"实时倍率: {real_time_factor:.2f}x")
                
                results.append({
                    "model": model_name,
                    "device": device,
                    "load_time": load_time,
                    "process_time": process_time,
                    "real_time_factor": real_time_factor
                })
                
            except Exception as e:
                print(f"测试失败: {e}")
    
    # 显示结果比较
    print("\n"+"="*50)
    print("性能比较结果")
    print("="*50)
    print(f"{'模型':^10} | {'设备':^8} | {'加载时间(秒)':^12} | {'处理时间(秒)':^12} | {'实时倍率':^10}")
    print("-"*60)
    
    for r in results:
        print(f"{r['model']:^10} | {r['device']:^8} | {r['load_time']:^12.2f} | {r['process_time']:^12.2f} | {r['real_time_factor']:^10.2f}x")
    
    # 如果有GPU测试，计算加速比
    if cuda_available and len(results) >= 2:
        for model_name in models_to_test:
            cpu_result = next((r for r in results if r["model"] == model_name and r["device"] == "cpu"), None)
            gpu_result = next((r for r in results if r["model"] == model_name and r["device"] == "cuda"), None)
            
            if cpu_result and gpu_result:
                speedup = cpu_result["process_time"] / gpu_result["process_time"]
                print(f"\n{model_name} 模型 GPU 加速比: {speedup:.2f}x")

def test_subtitle_extractor():
    """测试SubtitleExtractor的性能"""
    print("\n"+"="*50)
    print("SubtitleExtractor性能测试")
    print("="*50)
    
    # 加载配置
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    try:
        # 初始化提取器
        extractor = SubtitleExtractor(config)
        print("SubtitleExtractor初始化成功")
        
        # 加载模型
        whisper_config = config.get('whisper', {})
        model_name = whisper_config.get('model', 'base')
        
        if extractor.load_model(model_name):
            print(f"模型加载成功: {model_name}")
            print(f"模型设备: {extractor.model.device}")
            
            # 创建测试音频文件
            sample_rate = 16000
            duration = 10  # 10秒
            test_audio = np.zeros(sample_rate * duration, dtype=np.float32)
            test_audio_path = "test_audio_temp.wav"
            
            import soundfile as sf
            sf.write(test_audio_path, test_audio, sample_rate)
            
            try:
                # 测试不同质量模式
                quality_modes = ["fast", "balanced", "good"]
                
                print("\n质量模式性能比较:")
                print(f"{'质量模式':^10} | {'模型':^8} | {'处理时间(秒)':^12} | {'实时倍率':^10}")
                print("-"*50)
                
                for mode in quality_modes:
                    try:
                        start_time = time.time()
                        subtitles = extractor.extract_subtitle_with_quality_options(
                            test_audio_path, language="ja", quality_mode=mode
                        )
                        process_time = time.time() - start_time
                        
                        real_time_factor = duration / process_time
                        model_used = extractor.quality_modes.get(mode, "unknown")
                        
                        print(f"{mode:^10} | {model_used:^8} | {process_time:^12.2f} | {real_time_factor:^10.2f}x")
                    except Exception as e:
                        print(f"{mode} 模式测试失败: {e}")
                
            finally:
                # 清理测试文件
                if os.path.exists(test_audio_path):
                    os.remove(test_audio_path)
        else:
            print("模型加载失败")
            
    except Exception as e:
        print(f"SubtitleExtractor测试失败: {e}")

if __name__ == "__main__":
    test_whisper_models()
    test_subtitle_extractor()