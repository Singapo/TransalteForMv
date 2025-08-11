#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
字幕提取翻译工具 - 主程序入口
支持从视频/音频文件中提取字幕并进行多语言翻译
"""

import sys
import os
import argparse
import logging
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 配置全局日志
def setup_logging():
    """配置全局日志系统"""
    log_dir = os.path.join(os.path.dirname(__file__), 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # 配置根日志器
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, 'translate_app.log'), encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # 设置各模块的日志级别
    logging.getLogger('enhanced_ollama_translator').setLevel(logging.DEBUG)
    logging.getLogger('ollama_translator').setLevel(logging.INFO)
    logging.getLogger('google_translator').setLevel(logging.INFO)
    logging.getLogger('openai_translator').setLevel(logging.INFO)
    logging.getLogger('subtitle_extractor').setLevel(logging.INFO)
    logging.getLogger('subtitle_manager').setLevel(logging.INFO)
    
    logger = logging.getLogger('main')
    logger.info("日志系统初始化完成")
    return logger

# 初始化日志
logger = setup_logging()

from ui.main_window import MainWindow
from ui.main_window_simple import SimpleMainWindow
from utils.config import config

def check_dependencies():
    """检查必要的依赖"""
    missing_deps = []
    
    try:
        import whisper
    except ImportError:
        missing_deps.append("openai-whisper")
    
    try:
        import torch
    except ImportError:
        missing_deps.append("torch")
    
    try:
        import requests
    except ImportError:
        missing_deps.append("requests")
    
    try:
        from PyQt5 import QtWidgets
    except ImportError:
        missing_deps.append("PyQt5")
    
    if missing_deps:
        logger.error("缺少以下依赖包:")
        for dep in missing_deps:
            logger.error(f"  - {dep}")
        logger.error("请运行以下命令安装: pip install -r requirements.txt")
        return False
    
    return True

def check_ffmpeg():
    """检查FFmpeg是否可用"""
    from core.audio_extractor import AudioExtractor
    extractor = AudioExtractor()
    return extractor.check_ffmpeg_available()

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="字幕提取翻译工具")
    parser.add_argument("--simple", action="store_true", help="使用简化版界面")
    parser.add_argument("--check", action="store_true", help="检查系统环境")
    parser.add_argument("--config", type=str, help="指定配置文件路径")
    
    args = parser.parse_args()
    
    # 检查环境
    if args.check:
        logger.info("正在检查系统环境...")
        
        # 检查Python版本
        python_version = sys.version_info
        logger.info(f"Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
        if python_version < (3, 8):
            logger.warning("建议使用Python 3.8或更高版本")
        
        # 检查依赖
        if check_dependencies():
            logger.info("✓ Python依赖检查通过")
        else:
            logger.error("✗ Python依赖检查失败")
            return 1
        
        # 检查FFmpeg
        if check_ffmpeg():
            logger.info("✓ FFmpeg检查通过")
        else:
            logger.error("✗ FFmpeg检查失败")
            logger.error("请确保FFmpeg已安装并在PATH中")
            return 1
        
        logger.info("环境检查完成!")
        return 0
    
    # 检查基本依赖
    if not check_dependencies():
        return 1
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("字幕提取翻译工具")
    app.setApplicationVersion("1.0.0")
    
    # 设置应用样式
    app.setStyle('Fusion')
    
    # 检查FFmpeg
    if not check_ffmpeg():
        QMessageBox.critical(
            None,
            "环境检查失败",
            "FFmpeg未找到或不可用。\n\n"
            "请确保FFmpeg已安装并在系统PATH中。\n"
            "您可以从 https://ffmpeg.org/download.html 下载FFmpeg。"
        )
        return 1
    
    try:
        # 选择界面
        if args.simple:
            window = SimpleMainWindow()
            logger.info("启动简化版界面...")
        else:
            window = MainWindow()
            logger.info("启动完整版界面...")
        
        window.show()
        
        # 显示启动信息
        logger.info("字幕提取翻译工具已启动")
        logger.info(f"配置文件: {config.config_path}")
        logger.info("准备就绪!")
        
        return app.exec_()
        
    except Exception as e:
        QMessageBox.critical(
            None,
            "启动失败",
            f"应用启动失败:\n{str(e)}\n\n"
            "请检查配置文件和依赖是否正确安装。"
        )
        logger.error(f"启动失败: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())