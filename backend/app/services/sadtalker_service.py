"""SadTalker音频驱动数字人视频生成服务"""
import os
import sys
import uuid
import asyncio
import subprocess
from typing import Optional
from app.config import get_settings

# SadTalker安装在D盘（避免占用C盘空间）
SADTALKER_DIR = os.environ.get("SADTALKER_DIR", "D:/SadTalker")
CHECKPOINTS_DIR = os.path.join(SADTALKER_DIR, "checkpoints")
BASE_FACE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets")
VIDEO_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "videos")

# 将ffmpeg加入PATH（pydub/librosa需要）
_FFMPEG_DIR = os.path.expandvars(
    r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin"
)
if os.path.isdir(_FFMPEG_DIR) and _FFMPEG_DIR not in os.environ.get("PATH", ""):
    os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + _FFMPEG_DIR

os.makedirs(VIDEO_OUTPUT_DIR, exist_ok=True)
os.makedirs(BASE_FACE_DIR, exist_ok=True)

# 情感到基础人像的映射
EMOTION_FACE_MAP = {
    "neutral": "base_face.png",
    "positive": "base_face.png",
    "negative": "base_face.png",
    "curious": "base_face.png",
    "confused": "base_face.png",
}


class SadTalkerService:
    def __init__(self):
        # 检查旧版checkpoint必需文件
        required_checkpoints = [
            "auido2pose_00140-model.pth",
            "auido2exp_00300-model.pth",
            "epoch_20.pth",
        ]
        has_checkpoints = os.path.isdir(CHECKPOINTS_DIR) and all(
            os.path.exists(os.path.join(CHECKPOINTS_DIR, f)) for f in required_checkpoints
        )
        self.available = os.path.isdir(SADTALKER_DIR) and has_checkpoints
        self._executor = None  # 使用asyncio.to_thread代替
        if not self.available:
            print(f"WARNING: SadTalker not ready at {SADTALKER_DIR}. Video generation disabled.")

    def warm_up(self):
        """预热（在后台进程加载模型）"""
        if not self.available:
            return
        print("SadTalker service ready.")

    async def generate_video(self, audio_path: str, emotion: str = "neutral") -> Optional[str]:
        """生成SadTalker视频

        Args:
            audio_path: 音频文件路径
            emotion: 情感类型

        Returns:
            视频URL路径，如 /videos/xxx.mp4，失败返回None
        """
        if not self.available:
            print("SadTalker not available, skipping video generation")
            return None

        if not os.path.exists(audio_path):
            print(f"Audio file not found: {audio_path}")
            return None

        # 优先使用用户上传的人像，其次用默认人像
        face_path = os.path.join(BASE_FACE_DIR, "sadtalker_face.png")
        if not os.path.exists(face_path):
            face_path = os.path.join(BASE_FACE_DIR, "base_face.png")
        if not os.path.exists(face_path):
            print(f"No face image found in {BASE_FACE_DIR}. Please upload a portrait.")
            return None

        # 生成输出文件名
        video_filename = f"{uuid.uuid4().hex}.mp4"
        video_path = os.path.join(VIDEO_OUTPUT_DIR, video_filename)

        try:
            # 在线程中运行SadTalker推理（同进程，继承PATH）
            result = await asyncio.to_thread(
                _run_sadtalker_inference,
                face_path,
                audio_path,
                video_path,
                SADTALKER_DIR,
            )

            if result and os.path.exists(result):
                return f"/videos/{video_filename}"
            else:
                print("SadTalker inference returned no output")
                return None
        except Exception as e:
            print(f"SadTalker video generation error: {e}")
            return None

    def is_available(self) -> bool:
        return self.available


def _run_sadtalker_inference(face_path: str, audio_path: str, output_path: str, sadtalker_dir: str) -> Optional[str]:
    """在子进程中运行SadTalker推理（避免PyTorch GIL问题）"""
    try:
        # 使用SadTalker的命令行推理脚本
        result_dir = os.path.dirname(output_path)
        result_name = os.path.splitext(os.path.basename(output_path))[0]

        cmd = [
            sys.executable, "inference.py",
            "--driven_audio", audio_path,
            "--source_image", face_path,
            "--result_dir", result_dir,
            "--old_version",  # 使用旧版多文件checkpoint格式
            "--still",  # 静止模式，更稳定
            "--preprocess", "crop",
            "--size", "256",
            "--checkpoint_dir", os.path.join(sadtalker_dir, "checkpoints"),
        ]

        import time as _time
        env = os.environ.copy()
        env["PYTHONPATH"] = sadtalker_dir
        # 确保ffmpeg/ffprobe在PATH中（pydub需要）
        ffmpeg_dir = os.path.expandvars(
            r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin"
        )
        if os.path.isdir(ffmpeg_dir):
            env["PATH"] = env.get("PATH", "") + os.pathsep + ffmpeg_dir

        start_time = _time.time()
        proc = subprocess.run(
            cmd,
            cwd=sadtalker_dir,
            capture_output=True,
            text=True,
            timeout=600,  # 最多10分钟（首次加载模型需要时间）
            env=env,
        )

        if proc.returncode != 0:
            print(f"SadTalker stderr: {proc.stderr[:500]}")
            return None

        # SadTalker输出文件名可能是 base_face##audio.mp4 或 时间戳.mp4
        # 只查找推理开始后新生成的mp4文件
        mp4_files = []
        for f in os.listdir(result_dir):
            if f.endswith('.mp4') and not os.path.isdir(os.path.join(result_dir, f)):
                full_path = os.path.join(result_dir, f)
                mtime = os.path.getmtime(full_path)
                if mtime >= start_time:
                    mp4_files.append((full_path, mtime))

        if mp4_files:
            # 返回最新的文件
            latest = max(mp4_files, key=lambda x: x[1])
            # 重命名为期望的输出文件名
            if latest[0] != output_path:
                os.rename(latest[0], output_path)
            return output_path

        return None
    except subprocess.TimeoutExpired:
        print("SadTalker inference timed out")
        return None
    except Exception as e:
        print(f"SadTalker subprocess error: {e}")
        return None


# 全局单例
_sadtalker_service = SadTalkerService()


def get_sadtalker_service() -> SadTalkerService:
    return _sadtalker_service
