#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试HTTP服务器
"""

import sys
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler
import socketserver

class MyHTTPRequestHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            html = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>字幕翻译工具测试</title>
</head>
<body>
    <h1>🎉 字幕翻译工具已启动！</h1>
    <p>✅ Web服务器运行正常</p>
    <p>📱 访问地址: http://localhost:8080</p>
    <p>🔧 如需完整功能，请运行: python simple_web.py</p>
</body>
</html>
            """
            
            self.wfile.write(html.encode('utf-8'))
        else:
            super().do_GET()

def main():
    port = 8080
    
    print(f"启动测试服务器...")
    print(f"访问地址: http://localhost:{port}")
    print("按 Ctrl+C 停止服务")
    
    try:
        with socketserver.TCPServer(("", port), MyHTTPRequestHandler) as httpd:
            print(f"✅ 服务器已启动在端口 {port}")
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        print(f"启动失败: {e}")

if __name__ == '__main__':
    main()