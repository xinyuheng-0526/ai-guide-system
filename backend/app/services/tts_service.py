"""语音合成服务 - Edge-TTS（支持多语言 + 情感映射 + 音频缓存）"""
import os
import hashlib
import tempfile
import asyncio
from typing import Optional

# 中文语音
VOICE_MAP_ZH = {
    "default": "zh-CN-XiaoxiaoNeural",      # 温柔女声
    "cheerful": "zh-CN-XiaoyiNeural",        # 活泼女声
    "calm": "zh-CN-YunxiNeural",             # 沉稳男声
    "caring": "zh-CN-XiaohanNeural",         # 关心语气
}

# 英文语音
VOICE_MAP_EN = {
    "default": "en-US-JennyNeural",          # 自然女声
    "cheerful": "en-US-AriaNeural",          # 活泼女声
    "calm": "en-US-GuyNeural",              # 沉稳男声
    "caring": "en-US-SaraNeural",           # 温柔女声
}

# 日文语音
VOICE_MAP_JA = {
    "default": "ja-JP-NanamiNeural",         # 温柔女声
    "cheerful": "ja-JP-MayuNeural",          # 活泼女声
    "calm": "ja-JP-KeitaNeural",             # 沉稳男声
    "caring": "ja-JP-ShioriNeural",          # 关心语气
}

# 语言 → 语音映射表
LANG_VOICE_MAPS = {
    "zh": VOICE_MAP_ZH,
    "en": VOICE_MAP_EN,
    "ja": VOICE_MAP_JA,
}

# 兼容旧代码
VOICE_MAP = VOICE_MAP_ZH

# 情感到语音风格的映射
EMOTION_VOICE_MAP = {
    "positive": "cheerful",
    "negative": "caring",
    "curious": "default",
    "confused": "caring",
    "neutral": "default",
}

# 音频缓存目录
_cache_dir = None


def _get_cache_dir():
    global _cache_dir
    if _cache_dir is None:
        _cache_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "audio", "cache")
        os.makedirs(_cache_dir, exist_ok=True)
    return _cache_dir


async def synthesize_speech(text: str, voice_style: str = "default",
                            output_path: Optional[str] = None, language: str = "zh") -> str:
    """将文字转为语音（支持多语言）"""
    try:
        import edge_tts
    except ImportError:
        print("edge-tts not installed")
        return ""

    voice_maps = LANG_VOICE_MAPS.get(language, VOICE_MAP_ZH)
    voice = voice_maps.get(voice_style, voice_maps["default"])

    if output_path is None:
        fd, output_path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)

    try:
        communicate = edge_tts.Communicate(text, voice, rate="+20%")
        await communicate.save(output_path)
        return output_path
    except Exception as e:
        print(f"TTS error: {e}")
        return ""


async def synthesize_sentence(sentence: str, emotion: str = "neutral",
                              output_path: Optional[str] = None, language: str = "zh") -> str:
    """根据情感合成单个句子（支持多语言），带缓存"""
    voice_style = EMOTION_VOICE_MAP.get(emotion, "default")
    voice_maps = LANG_VOICE_MAPS.get(language, VOICE_MAP_ZH)
    voice = voice_maps.get(voice_style, voice_maps["default"])

    # 检查缓存
    cache_key = hashlib.md5(f"{voice}:{sentence}".encode()).hexdigest()
    cache_dir = _get_cache_dir()
    cache_path = os.path.join(cache_dir, f"{cache_key}.mp3")

    if os.path.exists(cache_path):
        # 缓存命中，复制到目标路径
        if output_path and output_path != cache_path:
            import shutil
            shutil.copy2(cache_path, output_path)
            return output_path
        return cache_path

    # 生成新音频
    if output_path is None:
        output_path = cache_path

    try:
        import edge_tts
        communicate = edge_tts.Communicate(sentence, voice, rate="+20%")
        await communicate.save(output_path)

        # 同时保存到缓存
        if output_path != cache_path:
            import shutil
            shutil.copy2(output_path, cache_path)

        return output_path
    except Exception as e:
        print(f"TTS sentence error: {e}")
        return ""


def get_available_voices() -> list:
    """获取可用的语音列表（含多语言）"""
    voices = []
    lang_names = {"zh": "中文", "en": "English", "ja": "日本語"}
    for lang_code, voice_map in LANG_VOICE_MAPS.items():
        for style, voice_id in voice_map.items():
            voices.append({
                "id": f"{lang_code}_{style}",
                "name": f"{lang_names[lang_code]}-{style}",
                "voice": voice_id,
                "language": lang_code,
            })
    return voices
