from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from contextlib import asynccontextmanager
from app.models.database import init_db
from app.config import get_settings
from app.routers import chat, knowledge, avatar, analytics, route, video, recognize, location
import os
import logging

# 配置日志输出到文件 + 强制UTF-8控制台编码
import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

_log_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "server.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(_log_file, encoding="utf-8"),
    ],
)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # backend目录
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
VIDEO_DIR = os.path.join(BASE_DIR, "videos")
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # 延迟预热，避免启动时连接网络服务
    import asyncio as _asyncio

    async def _delayed_warmup():
        # 延迟3秒后再预热，让服务先启动
        await _asyncio.sleep(3)
        try:
            # 预加载 jieba 词典
            import jieba
            jieba.initialize()
            print("[Startup] jieba initialized")

            # 预热 ASR 模型
            from app.services.asr_service import warmup_model
            warmup_model()

            # 预加载 RAG 文档并预分词
            from app.services.rag_service import get_rag_service
            rag = get_rag_service()
            rag.search("预热")  # 触发加载和预分词
            print(f"[Startup] RAG ready with {len(rag.documents)} documents")
        except Exception as e:
            print(f"Warmup failed: {e}")

    # 非阻塞预热
    _asyncio.create_task(_delayed_warmup())
    yield


app = FastAPI(
    title="AI数字人智慧导览系统",
    description="基于多模态大模型的景区智能导览服务",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api/chat", tags=["对话"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["知识库"])
app.include_router(avatar.router, prefix="/api/avatar", tags=["数字人"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["数据分析"])
app.include_router(route.router, prefix="/api/route", tags=["路线推荐"])
app.include_router(video.router, prefix="/api/video", tags=["视频生成"])
app.include_router(recognize.router, prefix="/api/recognize", tags=["拍照识景"])
app.include_router(location.router, prefix="/api/location", tags=["GPS定位"])

# 静态文件服务（音频 + 视频 + 前端）
app.mount("/audio", StaticFiles(directory=AUDIO_DIR), name="audio")
app.mount("/videos", StaticFiles(directory=VIDEO_DIR), name="videos")

# 前端静态文件
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
if os.path.exists(FRONTEND_DIR):
    from fastapi.responses import FileResponse

    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = os.path.join(FRONTEND_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
else:
    @app.get("/")
    async def root():
        return {"message": "AI数字人智慧导览系统 API", "version": "1.0.0"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}


class LoginRequest(BaseModel):
    password: str


@app.post("/api/admin/login")
async def admin_login(req: LoginRequest):
    settings = get_settings()
    if req.password == settings.ADMIN_PASSWORD:
        return {"success": True, "token": "admin_" + settings.ADMIN_PASSWORD}
    raise HTTPException(status_code=401, detail="密码错误")
