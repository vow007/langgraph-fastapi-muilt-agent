"""
Web Demo 启动脚本
使用 Python 内置 HTTP 服务器托管前端测试页面

用法：
    python start-web-demo.py              # 默认 8081 端口
    python start-web-demo.py --port 9090  # 自定义端口
"""
import argparse
import http.server
import os
import functools


def main():
    parser = argparse.ArgumentParser(description="Web Demo 启动")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=8081, help="监听端口（默认: 8081）")
    args = parser.parse_args()

    # 切换到 web-demo 目录
    web_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web-demo")
    if not os.path.exists(web_dir):
        print(f"❌ 目录不存在: {web_dir}")
        return

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=web_dir)

    print(f"\n🌐 Web Demo 启动")
    print(f"   地址: http://localhost:{args.port}")
    print(f"   目录: {web_dir}")
    print(f"\n   ⚠️  请确保后端 API 服务已启动（默认 http://localhost:8080）")
    print()

    with http.server.HTTPServer((args.host, args.port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 Web Demo 已停止")


if __name__ == "__main__":
    main()
