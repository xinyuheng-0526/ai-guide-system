"""语音识别服务 - Whisper ASR（优化版）"""
import os
import tempfile
import time
import asyncio
from typing import Optional

_whisper_model = None


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            # 确保 ffmpeg 可用
            try:
                import imageio_ffmpeg
                os.environ["PATH"] = os.path.dirname(imageio_ffmpeg.get_ffmpeg_exe()) + os.pathsep + os.environ.get("PATH", "")
            except ImportError:
                pass

            import whisper
            print("[ASR] Loading Whisper model (small)...")
            start_time = time.time()
            # 使用 small 模型，更好的准确率和可接受的速度
            _whisper_model = whisper.load_model("small")
            print(f"[ASR] Whisper model loaded in {time.time() - start_time:.2f}s")
        except Exception as e:
            print(f"[ASR] Whisper load error: {e}")
    return _whisper_model


def _transcribe_sync(audio_path: str) -> str:
    """同步转写（在单独线程中运行）"""
    model = _get_whisper_model()
    if model is None:
        return ""

    try:
        result = model.transcribe(
            audio_path,
            language="zh",
            fp16=False,
            condition_on_previous_text=False,
            initial_prompt="以下是普通话的句子。",  # 中文提示，提高准确率
            no_speech_threshold=0.5,
            logprob_threshold=-0.5,
            compression_ratio_threshold=2.4,
        )
        text = result["text"].strip()

        # 过滤常见的识别错误
        if text in ["谢谢观看", "感谢观看", "字幕", "请看"]:
            return ""

        return text
    except Exception as e:
        print(f"[ASR] Transcription error: {e}")
        return ""


async def transcribe_audio(audio_file) -> str:
    """将音频文件转为文字（异步版本）"""
    start_time = time.time()

    # 读取音频内容
    content = await audio_file.read()
    if not content:
        print("[ASR] Empty audio file")
        return ""

    print(f"[ASR] Audio file size: {len(content)} bytes")

    # 根据上传文件名判断格式
    filename = audio_file.filename or "recording.webm"
    ext = os.path.splitext(filename)[1] or ".webm"

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # 在单独线程中运行同步转写，避免阻塞
        text = await asyncio.to_thread(_transcribe_sync, tmp_path)

        # 过滤掉过短或无意义的识别结果
        if len(text) < 2:
            print(f"[ASR] Text too short: '{text}'")
            return ""

        elapsed = time.time() - start_time
        print(f"[ASR] 识别结果 ({elapsed:.2f}s): {text}")
        return text
    except Exception as e:
        print(f"[ASR] Error: {e}")
        return ""
    finally:
        try:
            os.unlink(tmp_path)
        except:
            pass


def warmup_model():
    """预热模型（在应用启动时调用）"""
    print("[ASR] Warming up model...")
    _get_whisper_model()
    print("[ASR] Model ready")
