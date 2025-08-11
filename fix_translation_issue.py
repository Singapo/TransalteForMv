#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复翻译结果为空问题的脚本
"""

import os
import shutil
from datetime import datetime

def backup_original_file():
    """备份原始文件"""
    original_file = "d:\\XiangMu\\translateV4\\core\\ollama_translator.py"
    backup_file = f"d:\\XiangMu\\translateV4\\core\\ollama_translator_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py"
    
    shutil.copy2(original_file, backup_file)
    print(f"✅ 已备份原始文件到: {backup_file}")
    return backup_file

def create_optimized_translator():
    """创建优化的翻译器代码"""
    
    optimized_validation_method = '''    def _is_valid_translation(self, translated: str, original: str, target_language: str) -> bool:
        """验证翻译质量 - 优化版本"""
        if not translated:
            return False
        
        # 对于很短的文本（≤5字符），放宽验证要求
        if len(original) <= 5:
            # 短文本只要有内容就认为有效
            return len(translated.strip()) > 0
        
        # 对于感叹词、拟声词等，允许返回原文
        import re
        
        # 检查是否为感叹词或拟声词模式
        exclamation_patterns = [
            r'^[おあうえおっー]+$',  # 日文感叹词
            r'^[うわおえあー]+$',    # 日文拟声词
            r'^[wow|oh|ah|eh|um|hmm]+$',  # 英文感叹词
            r'^[哦啊呃嗯唔]+$',      # 中文感叹词
        ]
        
        is_exclamation = any(re.match(pattern, original.strip(), re.IGNORECASE) for pattern in exclamation_patterns)
        
        # 如果是感叹词且翻译结果与原文相同，认为有效
        if is_exclamation and translated == original:
            return True
        
        # 如果翻译结果与原文完全相同，只有在原文较长时才认为无效
        if translated == original and len(original) > 15:  # 从10改为15，更宽松
            return False
        
        # 放宽长度检查
        if len(translated) < len(original) * 0.1 or len(translated) > len(original) * 8:  # 更宽松的范围
            return False
        
        # 检查是否包含目标语言的字符（进一步放宽要求）
        if target_language == "zh":
            # 中文应该包含中文字符，但对短文本几乎不要求
            chinese_chars = len(re.findall(r'[\\u4e00-\\u9fff]', translated))
            if len(translated) > 10 and chinese_chars < len(translated) * 0.05:  # 从0.1降到0.05
                return False
        elif target_language == "ja":
            # 日文应该包含日文字符，但对短文本放宽
            if len(translated) > 15 and not re.search(r'[\\u3040-\\u309f\\u30a0-\\u30ff\\u4e00-\\u9fff]', translated):
                return False
        elif target_language == "en":
            # 英文应该主要是拉丁字符，但大幅降低要求
            english_chars = len(re.findall(r'[a-zA-Z]', translated))
            if len(translated) > 10 and english_chars < len(translated) * 0.2:  # 从0.3降到0.2
                return False
        
        # 检查是否包含明显的错误标记（减少误判）
        error_patterns = [
            r'翻译[：:]\\s*$',  # 只匹配行尾的翻译标记
            r'原文[：:]\\s*$',  # 只匹配行尾的原文标记
            r'结果[：:]\\s*$',  # 只匹配行尾的结果标记
            r'Translation[：:]\\s*$',
            r'Original[：:]\\s*$',
            r'<[^>]{30,}>',  # 只匹配很长的HTML标签（从20改为30）
        ]
        
        for pattern in error_patterns:
            if re.search(pattern, translated):
                return False
        
        return True'''
    
    return optimized_validation_method

def apply_fix():
    """应用修复"""
    print("🔧 开始修复翻译结果为空问题...")
    
    # 1. 备份原始文件
    backup_file = backup_original_file()
    
    # 2. 读取原始文件
    original_file = "d:\\XiangMu\\translateV4\\core\\ollama_translator.py"
    with open(original_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 3. 创建优化的验证方法
    optimized_method = create_optimized_translator()
    
    # 4. 替换验证方法
    import re
    
    # 找到原始的_is_valid_translation方法
    pattern = r'    def _is_valid_translation\(self, translated: str, original: str, target_language: str\) -> bool:.*?(?=\n    def|\nclass|\n$)'
    
    new_content = re.sub(pattern, optimized_method, content, flags=re.DOTALL)
    
    if new_content != content:
        # 5. 写入优化后的文件
        with open(original_file, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print("✅ 修复完成！")
        print("\n📋 修复内容:")
        print("1. 对短文本（≤5字符）放宽验证要求")
        print("2. 识别感叹词和拟声词，允许返回原文")
        print("3. 调整长度检查范围，更加宽松")
        print("4. 降低目标语言字符比例要求")
        print("5. 减少错误模式的误判")
        
        print(f"\n💾 原始文件已备份到: {backup_file}")
        print("\n🚀 建议重启应用程序以应用修复")
        
        return True
    else:
        print("❌ 未找到需要替换的方法，修复失败")
        return False

if __name__ == "__main__":
    success = apply_fix()
    if success:
        print("\n🎯 下一步操作:")
        print("1. 重启翻译应用程序")
        print("2. 测试短文本翻译")
        print("3. 观察是否还有重试问题")
    else:
        print("\n❌ 修复失败，请检查文件路径和权限")