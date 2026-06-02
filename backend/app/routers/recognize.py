"""拍照识景接口 - 多模态识别"""
from fastapi import APIRouter, UploadFile, File, Form
from fastapi.responses import JSONResponse
from app.services.rag_service import get_rag_service
from app.services.llm_service import get_llm_service
from app.services.tts_service import synthesize_speech
from app.config import get_settings
import base64
import uuid
import os
import json
import logging

logger = logging.getLogger("chat")
router = APIRouter()
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")


@router.post("/tts")
async def text_to_speech(text: str = Form(...), language: str = Form("zh")):
    """纯文本转语音接口"""
    try:
        os.makedirs(AUDIO_DIR, exist_ok=True)
        filename = f"{uuid.uuid4().hex}.mp3"
        filepath = os.path.join(AUDIO_DIR, filename)
        result = await synthesize_speech(text, output_path=filepath, language=language)
        if result:
            return {"success": True, "audio_url": f"/audio/{filename}"}
        return {"success": False, "message": "TTS 生成失败"}
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return {"success": False, "message": str(e)}


@router.post("/photo")
async def recognize_photo(
    image: UploadFile = File(...),
    language: str = Form("zh"),
):
    """拍照识景：图片 → 识别景点 → 返回讲解"""
    try:
        # 读取图片并转 base64
        image_bytes = await image.read()
        logger.info(f"[Recognize] Received image: {len(image_bytes)} bytes, content_type: {image.content_type}")
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")

        # 调用 Qwen-VL 多模态模型识别景点
        spot_name = await _identify_spot(image_b64)

        if not spot_name:
            return {"success": False, "message": "未能识别出具体景点，请尝试对准景点拍摄"}

        # 用识别结果查询知识库
        rag = get_rag_service()
        context_docs = rag.search(spot_name, top_k=3)

        # 生成讲解
        llm = get_llm_service()
        lang_instruction = {
            "zh": "",
            "en": "\n\nRespond entirely in English.",
            "ja": "\n\n必ず日本語で回答してください。",
        }.get(language, "")

        if context_docs:
            context_text = "\n\n".join([
                f"【{d.get('source', '')}】{d['content'][:200]}" for d in context_docs
            ])
            prompt = f"""游客拍了一张照片，经识别是：{spot_name}

以下是该景点的知识库信息：
{context_text}

请为游客提供一段生动的景点讲解，5-8句话，适合语音播报。{lang_instruction}"""
        else:
            prompt = f"游客拍了一张照片，经识别是：{spot_name}。请为游客简要介绍一下这个景点。{lang_instruction}"

        llm = get_llm_service()
        answer = llm._call_api([
            {"role": "system", "content": "你是灵山胜境景区AI导游灵灵，用热情亲切的语气讲解景点。"},
            {"role": "user", "content": prompt},
        ])

        sources = list(set(d.get("source", "") for d in context_docs if d.get("source")))

        return {
            "success": True,
            "spot_name": spot_name,
            "answer": answer,
            "sources": sources,
        }

    except Exception as e:
        logger.error(f"Recognize error: {e}")
        return {"success": False, "message": f"识别失败：{str(e)}"}


async def _identify_spot(image_b64: str) -> str:
    """调用 Qwen-VL 识别图片中的景点"""
    try:
        from dashscope import MultiModalConversation
        import dashscope
        settings = get_settings()
        dashscope.api_key = settings.DASHSCOPE_API_KEY

        # 构造多模态消息（DashScope 要求直接传 base64 或 URL）
        messages = [
            {
                "role": "user",
                "content": [
                    {"image": f"data:image/jpeg;base64,{image_b64}"},
                    {"text": "这是灵山胜境景区吗？如果是，请告诉我这是哪个景点（如灵山大佛、九龙灌浴、梵宫等）。如果不是或无法识别，请说'未知'。只回答景点名称。"},
                ],
            }
        ]

        resp = MultiModalConversation.call(
            model="qwen-vl-plus",
            messages=messages,
        )

        logger.info(f"[Recognize] Qwen-VL status: {resp.status_code}")

        if resp.status_code == 200:
            # content 可能是字符串或列表
            content = resp.output.choices[0].message.content
            logger.info(f"[Recognize] Qwen-VL raw content: {content}")

            if isinstance(content, list):
                text_parts = [item.get("text", "") for item in content if isinstance(item, dict) and "text" in item]
                result = "".join(text_parts)
            else:
                result = str(content)

            spot = result.strip().replace("。", "").replace(".", "").replace("\n", "")
            logger.info(f"[Recognize] Qwen-VL parsed result: '{spot}'")

            if "未知" in spot or len(spot) > 20 or len(spot) < 2:
                return ""
            return spot
        else:
            logger.error(f"[Recognize] Qwen-VL error: {resp.code} - {resp.message}")
            return ""

    except Exception as e:
        logger.error(f"[Recognize] Qwen-VL call error: {e}")
        return ""
