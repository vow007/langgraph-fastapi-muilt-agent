"""
FastAPI 应用主入口
创建 FastAPI 应用实例，配置中间件和路由
"""
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.models import ErrorResponse, HealthCheckResponse
from app.api.routes import router
from app.api.stream_engine import stream_engine
from app.scenarios.registry import SCENARIO_TEMPLATES
from app.mcp_tools.registry import TOOL_REGISTRY
from app.utils.logger import log_info, close_logger, init_logger

# 创建 FastAPI 应用
app = FastAPI(
    title="LangGraph Multi-Agent 脚手架",
    description="基于 LangGraph + FastAPI 的多智能体系统脚手架，支持流式响应",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    init_logger()
    log_info("🚀 LangGraph Multi-Agent 脚手架启动中...")
    log_info(f"📋 已注册场景: {list(SCENARIO_TEMPLATES.keys())}")
    log_info(f"🔧 已注册工具: {list(TOOL_REGISTRY.keys())}")
    log_info("🎉 应用启动完成")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    log_info("🛑 应用关闭中...")
    await stream_engine.cleanup()
    close_logger()
    log_info("✅ 资源清理完成")


@app.get("/")
async def root():
    """根路径，返回服务状态"""
    return {
        "status": "running",
        "service": "LangGraph Multi-Agent 脚手架",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "chat": "/agent-api/chat",
        },
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return HealthCheckResponse(
        status="healthy",
        version="1.0.0",
        scenarios_count=len(SCENARIO_TEMPLATES),
        tools_count=len(TOOL_REGISTRY),
        timestamp=datetime.now(),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器"""
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="internal_server_error",
            message="服务器内部错误",
            details={"error": str(exc)},
            timestamp=datetime.now(),
        ).model_dump(mode="json"),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
