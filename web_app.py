#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web版翻译应用
提供简单的Web界面进行翻译测试
"""

import sys
import os
import json
from flask import Flask, render_template_string, request, jsonify
import logging

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.enhanced_ollama_translator import EnhancedOllamaTranslator
from utils.config import config

app = Flask(__name__)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 全局翻译器实例
translator = None

def init_translator():
    """初始化翻译器"""
    global translator
    try:
        translator_config = config.translator_config.get('enhanced_ollama', {})
        translator = EnhancedOllamaTranslator(translator_config)
        return translator.is_available()
    except Exception as e:
        logger.error(f"翻译器初始化失败: {e}")
        return False

# HTML模板
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>字幕翻译工具 - Web版</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .status {
            padding: 10px;
            border-radius: 5px;
            margin-bottom: 20px;
            text-align: center;
        }
        .status.success {
            background-color: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        .status.error {
            background-color: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #555;
        }
        textarea, select, input {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
            font-size: 14px;
            box-sizing: border-box;
        }
        textarea {
            height: 120px;
            resize: vertical;
        }
        button {
            background-color: #007bff;
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            width: 100%;
        }
        button:hover {
            background-color: #0056b3;
        }
        button:disabled {
            background-color: #6c757d;
            cursor: not-allowed;
        }
        .result {
            margin-top: 20px;
            padding: 15px;
            background-color: #f8f9fa;
            border-radius: 5px;
            border-left: 4px solid #007bff;
        }
        .loading {
            text-align: center;
            color: #666;
            font-style: italic;
        }
        .test-buttons {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-bottom: 20px;
        }
        .test-buttons button {
            padding: 8px 16px;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🌐 字幕翻译工具 - Web版</h1>
        
        <div id="status" class="status">
            正在检查翻译器状态...
        </div>
        
        <div class="test-buttons">
            <button onclick="testQuick()">快速测试</button>
            <button onclick="testBatch()">批量测试</button>
        </div>
        
        <form id="translateForm">
            <div class="form-group">
                <label for="sourceText">原文:</label>
                <textarea id="sourceText" placeholder="请输入要翻译的文本..."></textarea>
            </div>
            
            <div class="form-group">
                <label for="targetLang">目标语言:</label>
                <select id="targetLang">
                    <option value="zh">中文</option>
                    <option value="en">英文</option>
                    <option value="ja">日文</option>
                    <option value="ko">韩文</option>
                </select>
            </div>
            
            <button type="submit" id="translateBtn">翻译</button>
        </form>
        
        <div id="result" class="result" style="display: none;">
            <h3>翻译结果:</h3>
            <div id="translatedText"></div>
        </div>
    </div>

    <script>
        // 检查翻译器状态
        async function checkStatus() {
            try {
                const response = await fetch('/status');
                const data = await response.json();
                const statusDiv = document.getElementById('status');
                
                if (data.available) {
                    statusDiv.className = 'status success';
                    statusDiv.textContent = '✅ 翻译器已就绪';
                } else {
                    statusDiv.className = 'status error';
                    statusDiv.textContent = '❌ 翻译器不可用: ' + (data.error || '未知错误');
                }
            } catch (error) {
                const statusDiv = document.getElementById('status');
                statusDiv.className = 'status error';
                statusDiv.textContent = '❌ 无法连接到服务器';
            }
        }
        
        // 翻译函数
        async function translate(text, targetLang) {
            const response = await fetch('/translate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    text: text,
                    target_language: targetLang
                })
            });
            
            if (!response.ok) {
                throw new Error('翻译请求失败');
            }
            
            return await response.json();
        }
        
        // 表单提交
        document.getElementById('translateForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const sourceText = document.getElementById('sourceText').value.trim();
            const targetLang = document.getElementById('targetLang').value;
            const resultDiv = document.getElementById('result');
            const translatedTextDiv = document.getElementById('translatedText');
            const translateBtn = document.getElementById('translateBtn');
            
            if (!sourceText) {
                alert('请输入要翻译的文本');
                return;
            }
            
            translateBtn.disabled = true;
            translateBtn.textContent = '翻译中...';
            resultDiv.style.display = 'block';
            translatedTextDiv.innerHTML = '<div class="loading">正在翻译，请稍候...</div>';
            
            try {
                const result = await translate(sourceText, targetLang);
                
                if (result.success) {
                    translatedTextDiv.textContent = result.translation;
                } else {
                    translatedTextDiv.innerHTML = '<div style="color: red;">翻译失败: ' + result.error + '</div>';
                }
            } catch (error) {
                translatedTextDiv.innerHTML = '<div style="color: red;">翻译失败: ' + error.message + '</div>';
            } finally {
                translateBtn.disabled = false;
                translateBtn.textContent = '翻译';
            }
        });
        
        // 快速测试
        async function testQuick() {
            document.getElementById('sourceText').value = 'こんにちは、世界！今日はいい天気ですね。';
            document.getElementById('targetLang').value = 'zh';
            document.getElementById('translateForm').dispatchEvent(new Event('submit'));
        }
        
        // 批量测试
        async function testBatch() {
            const testTexts = [
                'おはよう',
                'こんにちは', 
                'こんばんは',
                'ありがとう',
                'すみません'
            ];
            
            const resultDiv = document.getElementById('result');
            const translatedTextDiv = document.getElementById('translatedText');
            
            resultDiv.style.display = 'block';
            translatedTextDiv.innerHTML = '<div class="loading">正在进行批量测试...</div>';
            
            let results = [];
            
            for (let i = 0; i < testTexts.length; i++) {
                try {
                    const result = await translate(testTexts[i], 'zh');
                    results.push(`${i+1}. ${testTexts[i]} → ${result.success ? result.translation : '失败'}`);
                    translatedTextDiv.innerHTML = '<h4>批量测试进度:</h4>' + results.join('<br>');
                } catch (error) {
                    results.push(`${i+1}. ${testTexts[i]} → 错误: ${error.message}`);
                }
            }
            
            translatedTextDiv.innerHTML = '<h4>批量测试完成:</h4>' + results.join('<br>');
        }
        
        // 页面加载时检查状态
        checkStatus();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """主页"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/status')
def status():
    """检查翻译器状态"""
    try:
        if translator is None:
            available = init_translator()
        else:
            available = translator.is_available()
        
        return jsonify({
            'available': available,
            'error': None if available else '翻译器初始化失败或Ollama服务不可用'
        })
    except Exception as e:
        return jsonify({
            'available': False,
            'error': str(e)
        })

@app.route('/translate', methods=['POST'])
def translate_text():
    """翻译文本"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        target_language = data.get('target_language', 'zh')
        
        if not text:
            return jsonify({
                'success': False,
                'error': '文本不能为空'
            })
        
        if translator is None or not translator.is_available():
            return jsonify({
                'success': False,
                'error': '翻译器不可用'
            })
        
        # 执行翻译
        result = translator.translate(text, target_language)
        
        if result:
            return jsonify({
                'success': True,
                'translation': result
            })
        else:
            return jsonify({
                'success': False,
                'error': '翻译返回空结果'
            })
            
    except Exception as e:
        logger.error(f"翻译错误: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        })

if __name__ == '__main__':
    print("正在启动Web版翻译应用...")
    
    # 初始化翻译器
    if init_translator():
        print("✅ 翻译器初始化成功")
    else:
        print("⚠️ 翻译器初始化失败，但Web界面仍可访问")
    
    print("\n🌐 Web应用已启动!")
    print("📱 请在浏览器中访问: http://localhost:5000")
    print("🔄 按 Ctrl+C 停止服务")
    
    app.run(host='0.0.0.0', port=5000, debug=False)