#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试Ollama API响应的详细脚本
"""

import requests
import json
from utils.config import config

def debug_ollama_api():
    """调试Ollama API响应"""
    print("=" * 60)
    print("Ollama API 响应调试")
    print("=" * 60)
    
    # 获取配置
    translator_config = config.translator_config
    ollama_config = translator_config.get('ollama', {})
    
    base_url = ollama_config.get('base_url', 'http://localhost:11434')
    model = ollama_config.get('model', 'gemma3:12b')
    custom_prompt = ollama_config.get('custom_prompt', '')
    
    print(f"Base URL: {base_url}")
    print(f"Model: {model}")
    print(f"Custom Prompt: {custom_prompt[:100]}...")
    
    # 测试文本
    test_text = "おぉー"
    target_language = "中文"
    
    # 创建提示词
    if custom_prompt:
        prompt = custom_prompt.format(target_language=target_language, text=test_text)
    else:
        prompt = f"请将以下文本翻译成{target_language}：{test_text}"
    
    print(f"\n测试文本: '{test_text}'")
    print(f"目标语言: {target_language}")
    print(f"完整提示词:\n{prompt}")
    print("-" * 60)
    
    # 调用API
    try:
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "top_p": 0.9,
                "max_tokens": 100,
                "stop": ["<think>", "</think>", "思考：", "分析：", "翻译：", "原文："]
            }
        }
        
        print("发送的请求:")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        print("-" * 60)
        
        response = requests.post(
            f"{base_url}/api/generate",
            json=payload,
            timeout=30
        )
        
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("完整响应:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
            raw_response = result.get('response', '')
            print(f"\n原始响应文本: '{raw_response}'")
            print(f"响应长度: {len(raw_response)}")
            print(f"响应是否为空: {not raw_response.strip()}")
            
            # 模拟清理过程
            import re
            cleaned = raw_response.strip()
            
            # 移除 <think>...</think> 标签及其内容
            cleaned = re.sub(r'<think>.*?</think>', '', cleaned, flags=re.DOTALL)
            
            # 移除中文思考过程
            cleaned = re.sub(r'思考[：:].+?(?=\n|$)', '', cleaned, flags=re.MULTILINE)
            cleaned = re.sub(r'分析[：:].+?(?=\n|$)', '', cleaned, flags=re.MULTILINE)
            
            # 移除引号
            if cleaned.startswith('"') and cleaned.endswith('"'):
                cleaned = cleaned[1:-1]
            if cleaned.startswith("'") and cleaned.endswith("'"):
                cleaned = cleaned[1:-1]
            
            # 移除多余的换行和空格
            cleaned = re.sub(r'\n+', '\n', cleaned)
            cleaned = cleaned.strip()
            
            print(f"\n清理后文本: '{cleaned}'")
            print(f"清理后长度: {len(cleaned)}")
            print(f"清理后是否为空: {not cleaned.strip()}")
            
        else:
            print(f"API错误: {response.status_code}")
            print(f"错误内容: {response.text}")
            
    except Exception as e:
        print(f"请求失败: {e}")

if __name__ == "__main__":
    debug_ollama_api()