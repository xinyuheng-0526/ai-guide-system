"""对话接口 - 核心问答API（支持流式TTS + SadTalker视频）"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import get_db, ChatRecord
from app.models.schemas import ChatRequest, ChatResponse, VoiceChatResponse
from app.services.rag_service import get_rag_service
from app.services.llm_service import get_llm_service
from app.services.emotion_service import analyze_emotion_simple
from app.services.tts_service import synthesize_speech, synthesize_sentence
from app.config import get_settings

import os
import uuid
import json
import asyncio
import re
import hashlib
import time
import logging
import shutil

logger = logging.getLogger("chat")

router = APIRouter()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
VIDEO_DIR = os.path.join(BASE_DIR, "videos")

# 响应缓存：question_hash -> (answer, emotion, sources, timestamp)
_RESPONSE_CACHE: dict = {}
_CACHE_TTL = 3600  # 缓存1小时


def _is_sentence_end(text: str) -> bool:
    """检测是否到达句子结尾"""
    text = text.strip()
    if not text:
        return False
    # 中英文句子结束标点
    return bool(re.search(r'[。！？.!?]$', text))


def _is_clause_end(text: str) -> bool:
    """检测是否到达短句/从句结尾（逗号、分号等），用于提前启动TTS"""
    text = text.strip()
    if not text:
        return False
    # 中文逗号、顿号、分号等
    return bool(re.search(r'[，、；：,;:]$', text))


@router.post("/message", response_model=ChatResponse)
async def chat_message(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    """文本对话"""
    rag = get_rag_service()
    llm = get_llm_service()
    settings = get_settings()

    start_time = time.time()

    # 1. 并行执行RAG检索和情感分析
    rag_task = asyncio.to_thread(rag.search, req.message, top_k=settings.TOP_K)
    emotion_task = asyncio.to_thread(analyze_emotion_simple, req.message)
    context_docs, emotion = await asyncio.gather(rag_task, emotion_task)

    logger.info(f"[Chat] RAG+Emotion took {time.time() - start_time:.2f}s")

    # 2. 大模型生成回答（带共情）
    answer = llm.chat(req.message, context_docs, user_interest=req.user_interest, language=req.language or "zh", emotion=emotion)
    logger.info(f"[Chat] LLM took {time.time() - start_time:.2f}s")

    # 3. 提取来源
    sources = list(set(doc.get("source", "") for doc in context_docs if doc.get("source")))

    # 4. 语音合成（可选）- 在后台执行
    audio_url = None
    if req.voice_output:
        os.makedirs(AUDIO_DIR, exist_ok=True)
        audio_file = os.path.join(AUDIO_DIR, f"{uuid.uuid4().hex}.mp3")
        logger.info(f"[TTS] Generating audio for: {answer[:50]}...")
        result = await synthesize_speech(answer, output_path=audio_file, language=req.language or "zh")
        if result:
            audio_url = f"/audio/{os.path.basename(result)}"
            logger.info(f"[TTS] Audio generated: {audio_url}")
        else:
            logger.warning("[TTS] Failed to generate audio")

    # 5. 保存对话记录（后台执行，不阻塞响应）
    asyncio.create_task(_save_chat_record(req.session_id, req.message, answer, emotion))

    logger.info(f"[Chat] Total took {time.time() - start_time:.2f}s")

    return ChatResponse(
        answer=answer,
        emotion=emotion,
        sources=sources,
        audio_url=audio_url,
    )


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    """流式文本对话（SSE）- 支持句子级TTS"""
    rag = get_rag_service()
    llm = get_llm_service()
    settings = get_settings()

    # 检查缓存（包含兴趣偏好）
    interest_part = req.user_interest or "none"
    cache_key = hashlib.md5(f"{req.message.strip()}:{interest_part}".encode('utf-8')).hexdigest()
    cached = _RESPONSE_CACHE.get(cache_key)
    if cached and (time.time() - cached[3]) < _CACHE_TTL:
        logger.info(f"[SSE] 命中缓存: {cache_key[:8]}")
        answer, emotion, sources, _ = cached
        async def cached_generator():
            yield f"data: {json.dumps({'type': 'meta', 'emotion': emotion, 'sources': sources}, ensure_ascii=False)}\n\n"

            # 如果需要语音输出，立即开始生成音频
            audio_event_sent = False
            if req.voice_output:
                # 检查音频缓存
                audio_cache_key = hashlib.md5(f"audio:{answer}".encode()).hexdigest()
                audio_cache_dir = os.path.join(AUDIO_DIR, "cache")
                os.makedirs(audio_cache_dir, exist_ok=True)
                audio_cache_path = os.path.join(audio_cache_dir, f"{audio_cache_key}.mp3")

                if os.path.exists(audio_cache_path):
                    # 音频缓存命中，直接使用
                    filename = f"{uuid.uuid4().hex}.mp3"
                    filepath = os.path.join(AUDIO_DIR, filename)
                    shutil.copy2(audio_cache_path, filepath)
                    audio_event = {
                        "type": "audio",
                        "index": 0,
                        "audio_url": f"/audio/{filename}",
                        "text": answer,
                    }
                    yield f"data: {json.dumps(audio_event, ensure_ascii=False)}\n\n"
                    audio_event_sent = True
                else:
                    # 启动音频生成任务
                    async def _generate_audio():
                        result = await synthesize_speech(answer, output_path=audio_cache_path, language=req.language or "zh")
                        if result:
                            # 复制到目标路径
                            filename = f"{uuid.uuid4().hex}.mp3"
                            filepath = os.path.join(AUDIO_DIR, filename)
                            shutil.copy2(audio_cache_path, filepath)
                            return f"/audio/{filename}"
                        return None

                    audio_task = asyncio.create_task(_generate_audio())

            # 模拟流式输出
            for i in range(0, len(answer), 10):
                chunk = answer[i:i+10]
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.02)

            # 如果音频还没发送，等待并发送
            if req.voice_output and not audio_event_sent:
                audio_url = await audio_task
                if audio_url:
                    audio_event = {
                        "type": "audio",
                        "index": 0,
                        "audio_url": audio_url,
                        "text": answer,
                    }
                    yield f"data: {json.dumps(audio_event, ensure_ascii=False)}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return StreamingResponse(cached_generator(), media_type="text/event-stream")

    logger.info(f"[SSE] 收到请求: {req.message[:50]}... voice_output={req.voice_output}")

    # 并行执行RAG检索和情感分析
    rag_task = asyncio.to_thread(rag.search, req.message, top_k=settings.TOP_K)
    emotion_task = asyncio.to_thread(analyze_emotion_simple, req.message)
    context_docs, emotion = await asyncio.gather(rag_task, emotion_task)
    sources = list(set(doc.get("source", "") for doc in context_docs if doc.get("source")))

    # 音频事件队列（TTS任务写入，SSE生成器读取）
    audio_queue: asyncio.Queue = asyncio.Queue()
    _audio_ready = asyncio.Event()  # 音频就绪通知
    tts_tasks: list = []

    async def _tts_sentence(sentence: str, index: int):
        """TTS单个句子，完成后放入音频事件队列"""
        try:
            os.makedirs(AUDIO_DIR, exist_ok=True)
            filename = f"{uuid.uuid4().hex}.mp3"
            filepath = os.path.join(AUDIO_DIR, filename)
            result = await synthesize_sentence(sentence, emotion=emotion, output_path=filepath, language=req.language or "zh")
            if result:
                event = {
                    "type": "audio",
                    "index": index,
                    "audio_url": f"/audio/{filename}",
                    "text": sentence,
                }
                await audio_queue.put(event)
                _audio_ready.set()
        except Exception as e:
            logger.error(f"TTS sentence error: {e}")

    async def event_generator():
        start_time = time.time()
        try:
            # 先发送元数据（立即响应，降低TTFB）
            meta = json.dumps({"type": "meta", "emotion": emotion, "sources": sources}, ensure_ascii=False)
            yield f"data: {meta}\n\n"
            logger.info(f"[SSE] 元数据已发送，耗时: {time.time() - start_time:.2f}s")

            # 流式输出回答 - 使用线程池运行同步生成器，不阻塞事件循环
            full_answer = ""
            sentence_buffer = ""
            sentence_index = 0
            chunk_count = 0

            # 在单独线程中运行同步的chat_stream生成器，通过队列传递chunk
            chunk_queue = asyncio.Queue()
            loop = asyncio.get_running_loop()

            def _run_llm_stream():
                try:
                    for chunk in llm.chat_stream(req.message, context_docs, req.user_interest, req.language or "zh", emotion):
                        loop.call_soon_threadsafe(chunk_queue.put_nowait, chunk)
                except Exception as e:
                    logger.error(f"LLM stream thread error: {e}")
                finally:
                    loop.call_soon_threadsafe(chunk_queue.put_nowait, None)

            asyncio.create_task(asyncio.to_thread(_run_llm_stream))

            # 从队列读取chunk
            while True:
                chunk = await chunk_queue.get()
                if chunk is None:
                    break
                chunk_count += 1
                full_answer += chunk
                sentence_buffer += chunk

                # 立即发送chunk
                data = json.dumps({"type": "chunk", "content": chunk}, ensure_ascii=False)
                yield f"data: {data}\n\n"

                # 检测句子结束，启动TTS（不阻塞）
                if _is_sentence_end(sentence_buffer):
                    sentence = sentence_buffer.strip()
                    sentence_buffer = ""
                    if sentence and req.voice_output:
                        logger.info(f"[SSE] 检测到句子结束，创建TTS任务 #{sentence_index}: {sentence[:30]}...")
                        task = asyncio.create_task(_tts_sentence(sentence, sentence_index))
                        tts_tasks.append(task)
                        sentence_index += 1
                # 从句结束（逗号等）且文本足够长 → 提前启动TTS
                elif req.voice_output and _is_clause_end(sentence_buffer) and len(sentence_buffer) >= 10:
                    clause = sentence_buffer.strip()
                    sentence_buffer = ""
                    if clause:
                        logger.info(f"[SSE] 从句结束，提前TTS #{sentence_index}: {clause[:30]}...")
                        task = asyncio.create_task(_tts_sentence(clause, sentence_index))
                        tts_tasks.append(task)
                        sentence_index += 1

                # 立即发送已完成的音频事件
                while not audio_queue.empty():
                    audio_event = await audio_queue.get()
                    yield f"data: {json.dumps(audio_event, ensure_ascii=False)}\n\n"

            logger.info(f"[SSE] LLM返回 {chunk_count} 个chunk，耗时: {time.time() - start_time:.2f}s")

            # 处理剩余文本
            if sentence_buffer.strip() and req.voice_output:
                task = asyncio.create_task(_tts_sentence(sentence_buffer.strip(), sentence_index))
                tts_tasks.append(task)

            # 发送剩余音频事件 - 用事件通知实时接收
            if tts_tasks:
                # 等待所有TTS完成（有超时保护）
                done_tts, pending = await asyncio.wait(tts_tasks, timeout=5.0)
                # 发送所有已完成的音频
                while not audio_queue.empty():
                    audio_event = await audio_queue.get()
                    yield f"data: {json.dumps(audio_event, ensure_ascii=False)}\n\n"

            # 缓存结果
            _RESPONSE_CACHE[cache_key] = (full_answer, emotion, sources, time.time())

            # 保存对话记录（后台执行，不阻塞响应）
            asyncio.create_task(_save_chat_record(req.session_id, req.message, full_answer, emotion))

            # 发送结束标记
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            logger.info(f"[SSE] done已发送，总耗时: {time.time() - start_time:.2f}s")

        except Exception as e:
            logger.error(f"Event generator error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


async def _save_chat_record(session_id, user_message, assistant_message, emotion):
    """后台保存对话记录（自建session，避免依赖注入的session被关闭）"""
    try:
        from app.models.database import async_session
        async with async_session() as db:
            record = ChatRecord(
                session_id=session_id,
                user_message=user_message,
                assistant_message=assistant_message,
                emotion=emotion,
            )
            db.add(record)
            await db.commit()
    except Exception as e:
        logger.error(f"Save record error: {e}")


@router.post("/voice", response_model=VoiceChatResponse)
async def voice_chat(
    audio: UploadFile = File(...),
    session_id: str = "default",
    user_interest: str = None,
    language: str = "zh",
    db: AsyncSession = Depends(get_db),
):
    """语音对话 - 优化版本"""
    from app.services.asr_service import transcribe_audio

    start_time = time.time()

    # 1. 语音识别
    text = await transcribe_audio(audio)
    if not text:
        raise HTTPException(status_code=400, detail="语音识别失败")

    logger.info(f"[Voice] ASR completed in {time.time() - start_time:.2f}s: {text}")

    # 2. 并行执行RAG检索和情感分析
    rag = get_rag_service()
    llm = get_llm_service()
    settings = get_settings()

    rag_task = asyncio.to_thread(rag.search, text, top_k=settings.TOP_K)
    emotion_task = asyncio.to_thread(analyze_emotion_simple, text)
    context_docs, emotion = await asyncio.gather(rag_task, emotion_task)

    logger.info(f"[Voice] RAG+Emotion took {time.time() - start_time:.2f}s")

    # 3. 大模型生成回答（带共情）
    answer = llm.chat(text, context_docs, user_interest=user_interest, language=language, emotion=emotion)
    logger.info(f"[Voice] LLM took {time.time() - start_time:.2f}s")

    # 4. 提取来源
    sources = list(set(doc.get("source", "") for doc in context_docs if doc.get("source")))

    # 5. 语音合成（并行执行）
    audio_url = None
    os.makedirs(AUDIO_DIR, exist_ok=True)
    audio_file = os.path.join(AUDIO_DIR, f"{uuid.uuid4().hex}.mp3")
    tts_result = await synthesize_speech(answer, output_path=audio_file, language=language)
    if tts_result:
        audio_url = f"/audio/{os.path.basename(tts_result)}"
    logger.info(f"[Voice] TTS took {time.time() - start_time:.2f}s")

    # 6. 保存对话记录（后台执行，不阻塞响应）
    asyncio.create_task(_save_chat_record(session_id, text, answer, emotion))

    logger.info(f"[Voice] Total took {time.time() - start_time:.2f}s")

    # 7. 返回语音识别结果和回答
    return VoiceChatResponse(
        recognized_text=text,
        answer=answer,
        emotion=emotion,
        sources=sources,
        audio_url=audio_url,
    )


@router.post("/voice-stream")
async def voice_chat_stream(
    audio: UploadFile = File(...),
    session_id: str = "default",
    user_interest: str = None,
    language: str = "zh",
):
    """语音对话 - 流式版本（更快）"""
    from app.services.asr_service import transcribe_audio

    start_time = time.time()

    # 1. 语音识别
    text = await transcribe_audio(audio)
    if not text:
        raise HTTPException(status_code=400, detail="语音识别失败")

    logger.info(f"[VoiceStream] ASR completed in {time.time() - start_time:.2f}s: {text}")

    # 2. 并行执行RAG检索和情感分析
    rag = get_rag_service()
    llm = get_llm_service()
    settings = get_settings()

    rag_task = asyncio.to_thread(rag.search, text, top_k=settings.TOP_K)
    emotion_task = asyncio.to_thread(analyze_emotion_simple, text)
    context_docs, emotion = await asyncio.gather(rag_task, emotion_task)
    sources = list(set(doc.get("source", "") for doc in context_docs if doc.get("source")))

    logger.info(f"[VoiceStream] RAG+Emotion took {time.time() - start_time:.2f}s")

    # 音频事件队列
    audio_queue: asyncio.Queue = asyncio.Queue()
    _audio_ready_vs = asyncio.Event()  # voice-stream 专用
    tts_tasks: list = []

    async def _tts_sentence(sentence: str, index: int):
        """TTS单个句子"""
        try:
            os.makedirs(AUDIO_DIR, exist_ok=True)
            filename = f"{uuid.uuid4().hex}.mp3"
            filepath = os.path.join(AUDIO_DIR, filename)
            result = await synthesize_sentence(sentence, emotion=emotion, output_path=filepath, language=language)
            if result:
                event = {
                    "type": "audio",
                    "index": index,
                    "audio_url": f"/audio/{filename}",
                    "text": sentence,
                }
                await audio_queue.put(event)
                _audio_ready_vs.set()
        except Exception as e:
            logger.error(f"[VoiceStream] TTS error: {e}")

    async def event_generator():
        try:
            # 立即发送识别结果和元数据
            meta = json.dumps({
                "type": "meta",
                "recognized_text": text,
                "emotion": emotion,
                "sources": sources
            }, ensure_ascii=False)
            yield f"data: {meta}\n\n"

            # 流式输出回答 - 使用线程池不阻塞事件循环
            full_answer = ""
            sentence_buffer = ""
            sentence_index = 0

            chunk_queue = asyncio.Queue()
            loop = asyncio.get_running_loop()

            def _run_llm():
                try:
                    for chunk in llm.chat_stream(text, context_docs, user_interest, language, emotion):
                        loop.call_soon_threadsafe(chunk_queue.put_nowait, chunk)
                except Exception as e:
                    logger.error(f"[VoiceStream] LLM thread error: {e}")
                finally:
                    loop.call_soon_threadsafe(chunk_queue.put_nowait, None)

            asyncio.create_task(asyncio.to_thread(_run_llm))

            while True:
                chunk = await chunk_queue.get()
                if chunk is None:
                    break
                full_answer += chunk
                sentence_buffer += chunk

                # 发送文字chunk
                data = json.dumps({"type": "chunk", "content": chunk}, ensure_ascii=False)
                yield f"data: {data}\n\n"

                # 检测句子结束，启动TTS
                if _is_sentence_end(sentence_buffer):
                    sentence = sentence_buffer.strip()
                    sentence_buffer = ""
                    if sentence:
                        task = asyncio.create_task(_tts_sentence(sentence, sentence_index))
                        tts_tasks.append(task)
                        sentence_index += 1
                # 从句结束（逗号等）且文本足够长 → 提前启动TTS
                elif _is_clause_end(sentence_buffer) and len(sentence_buffer) >= 10:
                    clause = sentence_buffer.strip()
                    sentence_buffer = ""
                    if clause:
                        task = asyncio.create_task(_tts_sentence(clause, sentence_index))
                        tts_tasks.append(task)
                        sentence_index += 1

                # 发送已完成的音频
                while not audio_queue.empty():
                    audio_event = await audio_queue.get()
                    yield f"data: {json.dumps(audio_event, ensure_ascii=False)}\n\n"

            # 处理剩余文本
            if sentence_buffer.strip():
                task = asyncio.create_task(_tts_sentence(sentence_buffer.strip(), sentence_index))
                tts_tasks.append(task)

            # 等待TTS完成
            if tts_tasks:
                done, pending = await asyncio.wait(tts_tasks, timeout=5.0)
                while not audio_queue.empty():
                    audio_event = await audio_queue.get()
                    yield f"data: {json.dumps(audio_event, ensure_ascii=False)}\n\n"

            # 保存对话记录
            asyncio.create_task(_save_chat_record(session_id, text, full_answer, emotion))

            # 发送结束标记
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            logger.info(f"[VoiceStream] Total took {time.time() - start_time:.2f}s")

        except Exception as e:
            logger.error(f"[VoiceStream] Generator error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
