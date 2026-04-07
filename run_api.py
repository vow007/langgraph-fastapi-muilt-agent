"""
服务启动脚本
支持开发模式（热重载）和生产模式

用法：
    python run_api.py              # 开发模式（默认）
    python run_api.py --prod       # 生产模式
    python run_api.py --port 9090  # 自定义端口
"""
import argparse
import uvicorn


def main():
    parser = argparse.ArgumentParser(description="LangGraph Multi-Agent 服务启动")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址（默认: 0.0.0.0）")
    parser.add_argument("--port", type=int, default=8080, help="监听端口（默认: 8080）")
    parser.add_argument("--prod", action="store_true", help="生产模式（关闭热重载）")
    parser.add_argument("--workers", type=int, default=1, help="工作进程数（默认: 1）")
    args = parser.parse_args()

    print(f"\n🚀 启动 LangGraph Multi-Agent 服务")
    print(f"   地址: http://{args.host}:{args.port}")
    print(f"   文档: http://localhost:{args.port}/docs")
    print(f"   模式: {'生产' if args.prod else '开发（热重载）'}")
    print()

    uvicorn.run(
        "app.api.main:app",
        host=args.host,
        port=args.port,
        reload=not args.prod,
        workers=args.workers if args.prod else 1,
        log_level="info",
    )


if __name__ == "__main__":
    main()
