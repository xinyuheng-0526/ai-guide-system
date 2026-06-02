from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    voice_output: bool = False
    video_output: bool = False
    user_interest: Optional[str] = None  # 用户兴趣偏好：history, nature, religion, photography
    language: Optional[str] = None  # 回复语言：zh, en, ja, ko


class ChatResponse(BaseModel):
    answer: str
    emotion: str = "neutral"
    sources: List[str] = []
    audio_url: Optional[str] = None


class VoiceChatResponse(BaseModel):
    recognized_text: str
    answer: str
    emotion: str = "neutral"
    sources: List[str] = []
    audio_url: Optional[str] = None


class KnowledgeItem(BaseModel):
    id: Optional[int] = None
    title: str
    content: str
    category: str = "general"
    source: str = ""
    created_at: Optional[datetime] = None


class KnowledgeUpload(BaseModel):
    title: str
    content: str
    category: str = "general"


class RouteRequest(BaseModel):
    interest: str = "历史"
    duration: str = "半天"
    age_group: str = "成人"


class RouteResponse(BaseModel):
    route_name: str
    spots: List[dict]
    description: str
    tips: List[str]


class AnalyticsOverview(BaseModel):
    total_chats: int
    today_chats: int
    avg_satisfaction: float
    popular_questions: List[dict]
    emotion_distribution: List[dict]


class AvatarUpdate(BaseModel):
    name: Optional[str] = None
    avatar_style: Optional[str] = None
    voice_style: Optional[str] = None
    description: Optional[str] = None
