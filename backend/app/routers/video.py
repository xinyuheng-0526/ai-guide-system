"""视频生成API - SadTalker音频驱动数字人"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.services.sadtalker_service import get_sadtalker_service

router = APIRouter()


class VideoGenerateRequest(BaseModel):
    audio_url: str  # 音频文件URL，如 /audio/xxx.mp3
    emotion: str = "neutral"


class VideoStatusResponse(BaseModel):
    status: str  # processing, done, error
    video_url: Optional[str] = None
    message: str = ""


@router.post("/generate")
async def generate_video(req: VideoGenerateRequest):
    """从音频URL生成SadTalker视频"""
    import os

    BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

    # 将URL路径转为本地文件路径
    audio_path = os.path.join(BASE_DIR, req.audio_url.lstrip("/"))
    audio_path = audio_path.replace("/", os.sep)

    if not os.path.exists(audio_path):
        raise HTTPException(status_code=404, detail=f"音频文件不存在: {req.audio_url}")

    sadtalker = get_sadtalker_service()
    if not sadtalker.is_available():
        return {"status": "unavailable", "video_url": None, "message": "SadTalker未安装"}

    video_url = await sadtalker.generate_video(audio_path, req.emotion)

    if video_url:
        return {"status": "done", "video_url": video_url}
    else:
        return {"status": "error", "video_url": None, "message": "视频生成失败"}


@router.get("/status")
async def video_status():
    """检查SadTalker服务状态"""
    sadtalker = get_sadtalker_service()
    return {
        "available": sadtalker.is_available(),
        "message": "SadTalker已就绪" if sadtalker.is_available() else "SadTalker未安装",
    }
