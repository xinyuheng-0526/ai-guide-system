"""数字人管理接口"""
import os
from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.database import get_db, AvatarConfig
from app.models.schemas import AvatarUpdate
from app.services.tts_service import get_available_voices

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
AVATAR_PHOTO = os.path.join(ASSETS_DIR, "avatar.png")

router = APIRouter()


@router.get("/config")
async def get_avatar_config(db: AsyncSession = Depends(get_db)):
    """获取数字人配置"""
    result = await db.execute(select(AvatarConfig).limit(1))
    config = result.scalar_one_or_none()

    if not config:
        # 创建默认配置
        config = AvatarConfig()
        db.add(config)
        await db.commit()
        await db.refresh(config)

    return {
        "name": config.name,
        "avatar_style": config.avatar_style,
        "voice_style": config.voice_style,
        "description": config.description,
    }


@router.put("/config")
async def update_avatar_config(
    update: AvatarUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新数字人配置"""
    result = await db.execute(select(AvatarConfig).limit(1))
    config = result.scalar_one_or_none()

    if not config:
        config = AvatarConfig()
        db.add(config)

    if update.name is not None:
        config.name = update.name
    if update.avatar_style is not None:
        config.avatar_style = update.avatar_style
    if update.voice_style is not None:
        config.voice_style = update.voice_style
    if update.description is not None:
        config.description = update.description

    await db.commit()
    return {"message": "更新成功"}


@router.get("/voices")
async def list_voices():
    """获取可用语音列表"""
    return {"voices": get_available_voices()}


@router.get("/styles")
async def list_styles():
    """获取可用形象风格"""
    return {
        "styles": [
            {"id": "default", "name": "经典导游", "desc": "亲切自然的导游形象"},
            {"id": "temple", "name": "禅意法师", "desc": "庄重典雅的禅修风格"},
            {"id": "modern", "name": "现代顾问", "desc": "时尚简约的科技风格"},
        ]
    }


@router.get("/photo")
async def get_avatar_photo():
    """获取数字人照片"""
    if os.path.exists(AVATAR_PHOTO):
        return FileResponse(AVATAR_PHOTO, media_type="image/png")
    # 返回默认占位图
    return FileResponse(
        os.path.join(ASSETS_DIR, "base_face.png"),
        media_type="image/png"
    )


@router.post("/photo/upload")
async def upload_avatar_photo(file: UploadFile = File(...)):
    """上传数字人照片"""
    os.makedirs(ASSETS_DIR, exist_ok=True)
    content = await file.read()
    from PIL import Image
    import io
    img = Image.open(io.BytesIO(content))
    # 裁剪为正方形并居中
    w, h = img.size
    size = min(w, h)
    left = (w - size) // 2
    top = (h - size) // 2
    img = img.crop((left, top, left + size, top + size))

    # 保存显示用头像 (400x520)
    display = img.resize((400, 520), Image.LANCZOS)
    display.save(AVATAR_PHOTO, "PNG")

    # 保存SadTalker用头像 (512x512，需要清晰正面照)
    sadtalker_face = img.resize((512, 512), Image.LANCZOS)
    sadtalker_path = os.path.join(ASSETS_DIR, "sadtalker_face.png")
    sadtalker_face.save(sadtalker_path, "PNG")

    return {"message": "头像上传成功", "url": "/api/avatar/photo"}
