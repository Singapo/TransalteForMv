#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的Web服务器
使用Python内置的http.server
"""

import sys
import os
import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 全局翻译器实例
translator = None
translator_available = False

def init_translator():
    """初始化翻译器"""
    global translator, translator_available
    try:
        from core.enhanced_ollama_translator import EnhancedOllamaTranslator
        from utils.config import config
        
        translator_config = config.translator_config.get('enhanced_ollama', {})
        translator = EnhancedOllamaTranslator(translator_config)
        translator_available = translator.is_available()
        
        print(f"翻译器初始化: {'✅ 成功' if translator_available else '❌ 失败'}")
        return translator_available
        
    except Exception as e:
        print(f"翻译器初始化失败: {e}")
        translator_available = False
        return False

class TranslatorHandler(BaseHTTPRequestHandler):
    """HTTP请求处理器"""
    
    def do_GET(self):
        """处理GET请求"""
        if self.path == '/':
            self.send_html()
        elif self.path == '/status':
            self.send_status()
        else:
            self.send_error(404)
    
    def do_POST(self):
        """处理POST请求"""
        if self.path == '/translate':
            self.handle_translate()
        else:
            self.send_error(404)
    
    def send_html(self):
        """发送HTML页面"""
        html = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>字幕翻译工具</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        .container { background: #f9f9f9; padding: 20px; border-radius: 10px; }
        h1 { color: #333; text-align: center; }
        .status { padding: 10px; margin: 10px 0; border-radius: 5px; text-align: center; }
        .success { background: #d4edda; color: #155724; }
        .error { background: #f8d7da; color: #721c24; }
        textarea, select { width: 100%; padding: 10px; margin: 5px 0; border: 1px solid #ddd; border-radius: 5px; }
        button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; width: 100%; }
        button:hover { background: #0056b3; }
        .result { margin-top: 20px; padding: 15px; background: #e9ecef; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🌐 字幕翻译工具</h1>
        
        <div id="status" class="status">检查中...</div>
        
        <div>
            <label>原文:</label>
            <textarea id="sourceText" rows="4" placeholder="请输入要翻译的文本..."></textarea>
        </div>
        
        <div>
            <label>目标语言:</label>
            <select id="targetLang">
                <option value="zh">中文</option>
                <option value="en">英文</option>
                <option value="ja">日文</option>
            </select>
        </div>
        
        <button onclick="translate()">翻译</button>
        <button onclick="testQuick()" style="margin-top: 10px; background: #28a745;">快速测试</button>
        
        <div id="result" class="result" style="display: none;">
            <h3>翻译结果:</h3>
            <div id="translatedText"></div>
        </div>
    </div>

    <script>
        // 检查状态
        function checkStatus() {
            fetch('/status')
                .then(response => response.json())
                .then(data => {
                    const statusDiv = document.getElementById('status');
                    if (data.available) {
                        statusDiv.className = 'status success';
                        statusDiv.textContent = '✅ 翻译器已就绪';
                    } else {
                        statusDiv.className = 'status error';
                        statusDiv.textContent = '❌ 翻译器不可用';
                    }
                })
                .catch(error => {
                    const statusDiv = document.getElementById('status');
                    statusDiv.className = 'status error';
                    statusDiv.textContent = '❌ 连接失败';
                });
        }
        
        // 翻译函数
        function translate() {
            const sourceText = document.getElementById('sourceText').value.trim();
            const targetLang = document.getElementById('targetLang').value;
            
            if (!sourceText) {
                alert('请输入要翻译的文本');
                return;
            }
            
            const resultDiv = document.getElementById('result');
            const translatedTextDiv = document.getElementById('translatedText');
            
            resultDiv.style.display = 'block';
            translatedTextDiv.textContent = '翻译中...';
            
            fetch('/translate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    text: sourceText,
                    target_language: targetLang
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    translatedTextDiv.textContent = data.translation;
                } else {
                    translatedTextDiv.textContent = '翻译失败: ' + data.error;
                }
            })
            .catch(error => {
                translatedTextDiv.textContent = '请求失败: ' + error.message;
            });
        }
        
        // 快速测试
        function testQuick() {
            document.getElementById('sourceText').value = 'こんにちは、世界！';
            document.getElementById('targetLang').value = 'zh';
            translate();
        }
        
        // 页面加载时检查状态
        checkStatus();
    </script>
</body>
</html>
        """
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def send_status(self):
        """发送状态信息"""
        global translator_available
        
        response = {
            'available': translator_available,
            'error': None if translator_available else '翻译器不可用'
        }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
    
    def handle_translate(self):
        """处理翻译请求"""
        global translator, translator_available
        
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            text = data.get('text', '').strip()
            target_language = data.get('target_language', 'zh')
            
            if not text:
                response = {'success': False, 'error': '文本不能为空'}
            elif not translator_available:
                response = {'success': False, 'error': '翻译器不可用'}
            else:
                # 执行翻译
                result = translator.translate(text, target_language)
                if result:
                    response = {'success': True, 'translation': result}
                else:
                    response = {'success': False, 'error': '翻译返回空结果'}
            
        except Exception as e:
            response = {'success': False, 'error': str(e)}
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
    
    def log_message(self, format, *args):
        """重写日志方法，减少输出"""
        pass

def run_server():
    """运行服务器"""
    print("正在启动Web服务器...")
    
    # 初始化翻译器
    init_translator()
    
    # 启动HTTP服务器
    server_address = ('', 8000)
    httpd = HTTPServer(server_address, TranslatorHandler)
    
    print("\n🌐 Web应用已启动!")
    print("📱 请在浏览器中访问: http://localhost:8000")
    print("🔄 按 Ctrl+C 停止服务\n")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
        httpd.server_close()

if __name__ == '__main__':
    run_server()