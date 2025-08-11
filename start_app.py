#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用启动脚本
验证所有组件是否正常工作
"""

import sys
import os
import time

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def check_dependencies():
    """检查依赖"""
    print("🔍 检查依赖...")
    
    try:
        import torch
        print(f"✅ PyTorch: {torch.__version__}")
        
        if torch.cuda.is_available():
            print(f"✅ CUDA: {torch.version.cuda}")
            print(f"✅ GPU: {torch.cuda.get_device_name()}")
        else:
            print("⚠️ CUDA不可用")
            
    except ImportError:
        print("❌ PyTorch未安装")
        return False
    
    try:
        from core.enhanced_ollama_translator import EnhancedOllamaTranslator
        print("✅ 翻译器模块导入成功")
    except ImportError as e:
        print(f"❌ 翻译器模块导入失败: {e}")
        return False
    
    try:
        from utils.config import config
        print("✅ 配置模块导入成功")
    except ImportError as e:
        print(f"❌ 配置模块导入失败: {e}")
        return False
    
    return True

def test_translator():
    """测试翻译器"""
    print("\n🧪 测试翻译器...")
    
    try:
        from core.enhanced_ollama_translator import EnhancedOllamaTranslator
        from utils.config import config
        
        translator_config = config.translator_config.get('enhanced_ollama', {})
        translator = EnhancedOllamaTranslator(translator_config)
        
        if not translator.is_available():
            print("❌ 翻译器不可用 - 请检查Ollama服务")
            return False
        
        print("✅ 翻译器初始化成功")
        
        # 测试翻译
        test_text = "こんにちは"
        print(f"🔄 测试翻译: {test_text}")
        
        start_time = time.time()
        result = translator.translate(test_text, "zh")
        end_time = time.time()
        
        if result:
            print(f"✅ 翻译成功: {result}")
            print(f"⏱️ 耗时: {end_time - start_time:.2f}秒")
            return True
        else:
            print("❌ 翻译失败 - 返回空结果")
            return False
            
    except Exception as e:
        print(f"❌ 翻译测试失败: {e}")
        return False

def check_ollama_service():
    """检查Ollama服务"""
    print("\n🔍 检查Ollama服务...")
    
    try:
        import requests
        # 使用更宽裕的超时，优先从配置读取，否则退回到30秒
        try:
            from utils.config import config
            ollama_cfg = config.get_translator_config("ollama")
            check_timeout = ollama_cfg.get("timeout", 30)
        except Exception:
            check_timeout = 30
        response = requests.get("http://localhost:11434/api/tags", timeout=check_timeout)
        if response.status_code == 200:
            models = response.json().get('models', [])
            print(f"✅ Ollama服务运行正常，已安装模型数: {len(models)}")
            
            # 显示可用模型
            if models:
                print("📋 可用模型:")
                for model in models[:3]:  # 只显示前3个
                    print(f"   - {model.get('name', 'Unknown')}")
                if len(models) > 3:
                    print(f"   ... 还有 {len(models) - 3} 个模型")
            
            return True
        else:
            print(f"❌ Ollama服务响应异常: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到Ollama服务 (http://localhost:11434)")
        print("💡 请确保Ollama已启动: ollama serve")
        return False
    except Exception as e:
        print(f"❌ Ollama服务检查失败: {e}")
        return False

def show_startup_options():
    """显示启动选项"""
    print("\n" + "="*60)
    print("🚀 应用启动选项")
    print("="*60)
    
    print("1. 🖥️  GUI界面 (需要显示环境):")
    print("   python main.py --simple")
    print("   python main.py")
    
    print("\n2. 🌐 Web界面 (推荐):")
    print("   python web_app.py")
    print("   然后访问: http://localhost:5000")
    
    print("\n3. 🧪 命令行测试:")
    print("   python cli_test.py")
    print("   python quick_translation_test.py")
    
    print("\n4. 🔧 系统检查:")
    print("   python check_gpu.py")
    print("   python main.py --check")

def main():
    """主函数"""
    print("🎯 字幕翻译工具 - 启动检查")
    print("="*60)
    
    # 检查依赖
    if not check_dependencies():
        print("\n❌ 依赖检查失败，请先安装必要的依赖")
        return 1
    
    # 检查Ollama服务
    ollama_ok = check_ollama_service()
    
    # 测试翻译器
    translator_ok = test_translator() if ollama_ok else False
    
    print("\n" + "="*60)
    print("📊 检查结果汇总")
    print("="*60)
    print(f"依赖检查: ✅ 通过")
    print(f"Ollama服务: {'✅ 正常' if ollama_ok else '❌ 异常'}")
    print(f"翻译功能: {'✅ 正常' if translator_ok else '❌ 异常'}")
    
    if translator_ok:
        print("\n🎉 所有检查通过！应用已准备就绪")
        show_startup_options()
        return 0
    else:
        print("\n⚠️ 部分功能异常，请检查Ollama服务状态")
        print("💡 启动Ollama: ollama serve")
        print("💡 安装模型: ollama pull qwen2.5:7b")
        return 1

if __name__ == "__main__":
    sys.exit(main())