import requests
import json

def test_ollama_connection():
    """测试Ollama连接和API调用"""
    base_url = "http://localhost:11434"
    
    print("测试Ollama连接...")
    print("=" * 50)
    
    # 测试1: 检查基本连接
    try:
        print("1. 测试 GET /")
        r = requests.get(f"{base_url}/", timeout=5)
        print(f"   状态码: {r.status_code}")
        print(f"   响应: {r.text}")
    except Exception as e:
        print(f"   错误: {e}")
    
    print()
    
    # 测试2: 获取模型列表
    try:
        print("2. 测试 GET /api/tags")
        r = requests.get(f"{base_url}/api/tags", timeout=5)
        print(f"   状态码: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            models = [m['name'] for m in data.get('models', [])]
            print(f"   可用模型: {models}")
        else:
            print(f"   响应: {r.text}")
    except Exception as e:
        print(f"   错误: {e}")
    
    print()
    
    # 测试3: 简单生成请求
    try:
        print("3. 测试 POST /api/generate (简单)")
        payload = {
            "model": "gemma3:12b",
            "prompt": "hi",
            "stream": False
        }
        r = requests.post(f"{base_url}/api/generate", json=payload, timeout=30)
        print(f"   状态码: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"   响应: {data.get('response', '')[:100]}...")
        else:
            print(f"   错误响应: {r.text}")
    except Exception as e:
        print(f"   错误: {e}")
    
    print()
    
    # 测试4: 带选项的生成请求
    try:
        print("4. 测试 POST /api/generate (带选项)")
        payload = {
            "model": "gemma3:12b",
            "prompt": "Translate to Chinese: hello",
            "stream": False,
            "options": {
                "temperature": 0.3,
                "top_p": 0.9,
                "max_tokens": 100
            }
        }
        r = requests.post(f"{base_url}/api/generate", json=payload, timeout=30)
        print(f"   状态码: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"   响应: {data.get('response', '')[:100]}...")
        else:
            print(f"   错误响应: {r.text}")
    except Exception as e:
        print(f"   错误: {e}")

if __name__ == "__main__":
    test_ollama_connection()