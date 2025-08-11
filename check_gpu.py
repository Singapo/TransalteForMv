#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPU加速状态检查脚本
"""

import torch
import sys

def check_gpu_status():
    """检查GPU加速状态"""
    print("=" * 50)
    print("GPU加速状态检查")
    print("=" * 50)
    
    # 检查PyTorch版本
    print(f"PyTorch版本: {torch.__version__}")
    
    # 检查CUDA可用性
    cuda_available = torch.cuda.is_available()
    print(f"CUDA可用: {cuda_available}")
    
    if cuda_available:
        # CUDA版本
        cuda_version = torch.version.cuda
        print(f"CUDA版本: {cuda_version}")
        
        # GPU数量
        gpu_count = torch.cuda.device_count()
        print(f"GPU数量: {gpu_count}")
        
        # GPU详细信息
        for i in range(gpu_count):
            gpu_name = torch.cuda.get_device_name(i)
            print(f"GPU {i}: {gpu_name}")
            
            # GPU内存信息
            gpu_memory = torch.cuda.get_device_properties(i).total_memory / 1024**3
            print(f"  显存: {gpu_memory:.1f} GB")
        
        # 当前设备
        current_device = torch.cuda.current_device()
        print(f"当前设备: GPU {current_device}")
        
        # 测试GPU计算
        try:
            test_tensor = torch.randn(1000, 1000).cuda()
            result = torch.mm(test_tensor, test_tensor)
            print("✅ GPU计算测试: 成功")
        except Exception as e:
            print(f"❌ GPU计算测试: 失败 - {e}")
    else:
        print("❌ 未检测到可用的GPU")
        print("可能的原因:")
        print("1. 未安装CUDA版本的PyTorch")
        print("2. CUDA驱动未正确安装")
        print("3. GPU不支持CUDA")
    
    print("=" * 50)
    return cuda_available

def check_ollama_gpu():
    """检查Ollama是否支持GPU"""
    print("Ollama GPU支持检查")
    print("-" * 30)
    
    try:
        import subprocess
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ Ollama已安装并运行")
            
            # 检查是否有GPU模型
            models = result.stdout
            print("已安装的模型:")
            print(models if models.strip() else "无已安装模型")
        else:
            print("❌ Ollama未运行或未安装")
    except subprocess.TimeoutExpired:
        print("⚠️ Ollama响应超时")
    except FileNotFoundError:
        print("❌ Ollama未安装")
    except Exception as e:
        print(f"❌ 检查Ollama时出错: {e}")

if __name__ == "__main__":
    gpu_available = check_gpu_status()
    print()
    check_ollama_gpu()
    
    if gpu_available:
        print("\n🎉 GPU加速已启用！")
    else:
        print("\n⚠️ GPU加速未启用，将使用CPU模式")