#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json
import time

def test_ollama_direct():
    """直接测试Ollama API，绕过翻译器逻辑"""
    
    print("=" * 50)
    print("直接测试Ollama API")
    print("=" * 50)
    
    # 测试配置
    base_url = "http://localhost:11434"
    model = "gemma3:12b"
    
    # 简单的翻译提示
    simple_prompt = "翻译成中文：おぉー"
    
    # 测试数据
    test_data = {
        "model": model,
        "prompt": simple_prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "top_p": 0.9,
            "num_predict": 20
        }
    }
    
    print(f"🔗 测试URL: {base_url}/api/generate")
    print(f"🤖 模型: {model}")
    print(f"📝 提示: {simple_prompt}")
    print("-" * 50)
    
    try:
        start_time = time.time()
        
        # 发送请求
        response = requests.post(
            f"{base_url}/api/generate",
            json=test_data,
            timeout=30
        )
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"⏱️ 请求耗时: {duration:.2f}秒")
        print(f"📊 状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 响应成功")
            print(f"📄 原始响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
            
            if 'response' in result:
                response_text = result['response'].strip()
                print(f"🎯 提取的回复: '{response_text}'")
                
                if response_text:
                    print("✅ 翻译成功！")
                else:
                    print("❌ 回复为空")
            else:
                print("❌ 响应中没有'response'字段")
                
        else:
            print(f"❌ 请求失败: {response.status_code}")
            print(f"📄 错误内容: {response.text}")
            
    except requests.exceptions.Timeout:
        print("❌ 请求超时")
    except requests.exceptions.ConnectionError:
        print("❌ 连接错误 - Ollama服务可能未运行")
    except Exception as e:
        print(f"❌ 其他错误: {e}")

def test_ollama_models():
    """测试可用模型"""
    print("\n" + "=" * 50)
    print("测试可用模型")
    print("=" * 50)
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        if response.status_code == 200:
            models = response.json()
            print("📋 可用模型:")
            for model in models.get('models', []):
                print(f"  - {model['name']} ({model.get('size', 'unknown size')})")
        else:
            print(f"❌ 获取模型列表失败: {response.status_code}")
    except Exception as e:
        print(f"❌ 获取模型列表错误: {e}")

if __name__ == "__main__":
    test_ollama_models()
    test_ollama_direct()