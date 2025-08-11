#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用启动器
提供多种启动方式
"""

import sys
import os
import subprocess
import time

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def print_banner():
    """打印启动横幅"""
    print("=" * 60)
    print("🎯 字幕翻译工具 v4.0")
    print("=" * 60)

def check_basic_requirements():
    """检查基本要求"""
    print("🔍 检查基本要求...")
    
    # 检查Python版本
    if sys.version_info < (3, 7):
        print("❌ Python版本过低，需要3.7+")
        return False
    
    print(f"✅ Python版本: {sys.version.split()[0]}")
    
    # 检查核心模块
    try:
        from core.enhanced_ollama_translator import EnhancedOllamaTranslator
        from utils.config import config
        print("✅ 核心模块导入成功")
        return True
    except ImportError as e:
        print(f"❌ 核心模块导入失败: {e}")
        return False

def test_translation():
    """快速翻译测试"""
    print("\n🧪 快速翻译测试...")
    
    try:
        from core.enhanced_ollama_translator import EnhancedOllamaTranslator
        from utils.config import config
        
        translator_config = config.translator_config.get('enhanced_ollama', {})
        translator = EnhancedOllamaTranslator(translator_config)
        
        if not translator.is_available():
            print("❌ 翻译器不可用")
            return False
        
        # 测试翻译
        result = translator.translate("こんにちは", "zh")
        if result:
            print(f"✅ 翻译测试成功: こんにちは → {result}")
            return True
        else:
            print("❌ 翻译测试失败")
            return False
            
    except Exception as e:
        print(f"❌ 翻译测试异常: {e}")
        return False

def show_options():
    """显示启动选项"""
    print("\n" + "=" * 60)
    print("🚀 启动选项")
    print("=" * 60)
    
    print("1. 🖥️  GUI界面:")
    print("   python main.py --simple")
    
    print("\n2. 🌐 Web界面:")
    print("   python simple_web.py")
    print("   访问: http://localhost:8000")
    
    print("\n3. 🧪 命令行测试:")
    print("   python quick_translation_test.py")
    
    print("\n4. 🔧 系统检查:")
    print("   python check_gpu.py")

def launch_web_server():
    """启动Web服务器"""
    print("\n🌐 启动Web服务器...")
    
    try:
        # 使用subprocess启动Web服务器
        process = subprocess.Popen([
            sys.executable, "simple_web.py"
        ], cwd=os.path.dirname(os.path.abspath(__file__)))
        
        print("✅ Web服务器已启动")
        print("📱 请在浏览器中访问: http://localhost:8000")
        print("🔄 按 Ctrl+C 停止服务")
        
        # 等待用户中断
        try:
            process.wait()
        except KeyboardInterrupt:
            print("\n正在停止服务器...")
            process.terminate()
            process.wait()
            print("✅ 服务器已停止")
            
    except Exception as e:
        print(f"❌ 启动Web服务器失败: {e}")

def main():
    """主函数"""
    print_banner()
    
    # 检查基本要求
    if not check_basic_requirements():
        print("\n❌ 基本要求检查失败")
        return 1
    
    # 测试翻译功能
    translation_ok = test_translation()
    
    print("\n" + "=" * 60)
    print("📊 状态汇总")
    print("=" * 60)
    print(f"基本要求: ✅ 通过")
    print(f"翻译功能: {'✅ 正常' if translation_ok else '❌ 异常'}")
    
    if translation_ok:
        print("\n🎉 应用已准备就绪！")
        
        # 询问启动方式
        print("\n请选择启动方式:")
        print("1. Web界面 (推荐)")
        print("2. 显示所有选项")
        print("3. 退出")
        
        try:
            choice = input("\n请输入选择 (1-3): ").strip()
            
            if choice == "1":
                launch_web_server()
            elif choice == "2":
                show_options()
            elif choice == "3":
                print("再见！")
            else:
                print("无效选择")
                show_options()
                
        except KeyboardInterrupt:
            print("\n\n再见！")
        
        return 0
    else:
        print("\n⚠️ 翻译功能异常")
        print("💡 请检查:")
        print("   - Ollama服务是否运行: ollama serve")
        print("   - 模型是否已安装: ollama pull qwen2.5:7b")
        
        show_options()
        return 1

if __name__ == "__main__":
    sys.exit(main())