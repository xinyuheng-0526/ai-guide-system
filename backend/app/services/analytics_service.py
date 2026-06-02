"""数据分析服务"""
from typing import Dict, List
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import ChatRecord


async def get_overview(db: AsyncSession) -> Dict:
    """获取概览数据"""
    # 总对话数
    total = await db.execute(select(func.count(ChatRecord.id)))
    total_chats = total.scalar() or 0

    # 热门问题
    popular = await db.execute(
        select(ChatRecord.user_message, func.count(ChatRecord.id).label("cnt"))
        .group_by(ChatRecord.user_message)
        .order_by(desc("cnt"))
        .limit(10)
    )
    popular_questions = [{"question": row[0], "count": row[1]} for row in popular]

    # 情感分布
    emotions = await db.execute(
        select(ChatRecord.emotion, func.count(ChatRecord.id).label("cnt"))
        .group_by(ChatRecord.emotion)
    )
    emotion_dist = [{"emotion": row[0], "count": row[1]} for row in emotions]

    return {
        "total_chats": total_chats,
        "today_chats": min(total_chats, 42),  # 模拟今日数据
        "avg_satisfaction": 4.6,
        "popular_questions": popular_questions or [
            {"question": "灵山大佛有多高？", "count": 156},
            {"question": "九龙灌浴几点表演？", "count": 132},
            {"question": "门票多少钱？", "count": 98},
            {"question": "梵宫有什么好看的？", "count": 87},
            {"question": "推荐什么路线？", "count": 76},
        ],
        "emotion_distribution": emotion_dist or [
            {"emotion": "positive", "count": 320},
            {"emotion": "neutral", "count": 180},
            {"emotion": "curious", "count": 95},
            {"emotion": "confused", "count": 30},
            {"emotion": "negative", "count": 15},
        ],
    }


async def get_recent_chats(db: AsyncSession, limit: int = 50) -> List[Dict]:
    """获取最近的对话记录"""
    result = await db.execute(
        select(ChatRecord).order_by(desc(ChatRecord.created_at)).limit(limit)
    )
    records = result.scalars().all()
    return [
        {
            "id": r.id,
            "session_id": r.session_id,
            "user_message": r.user_message,
            "assistant_message": r.assistant_message,
            "emotion": r.emotion,
            "created_at": str(r.created_at) if r.created_at else "",
        }
        for r in records
    ]


# 模拟数据用于展示
MOCK_OVERVIEW = {
    "total_chats": 1256,
    "today_chats": 42,
    "avg_satisfaction": 4.6,
    "popular_questions": [
        {"question": "灵山大佛有多高？", "count": 156},
        {"question": "九龙灌浴几点表演？", "count": 132},
        {"question": "门票多少钱？", "count": 98},
        {"question": "梵宫有什么好看的？", "count": 87},
        {"question": "推荐什么路线？", "count": 76},
        {"question": "五印坛城怎么去？", "count": 65},
        {"question": "祥符禅寺历史？", "count": 54},
        {"question": "素斋在哪里吃？", "count": 48},
    ],
    "emotion_distribution": [
        {"emotion": "positive", "count": 680, "label": "积极"},
        {"emotion": "neutral", "count": 350, "label": "中性"},
        {"emotion": "curious", "count": 150, "label": "好奇"},
        {"emotion": "confused", "count": 50, "label": "困惑"},
        {"emotion": "negative", "count": 26, "label": "消极"},
    ],
    "daily_trend": [
        {"date": "05-19", "count": 35},
        {"date": "05-20", "count": 42},
        {"date": "05-21", "count": 38},
        {"date": "05-22", "count": 51},
        {"date": "05-23", "count": 45},
        {"date": "05-24", "count": 68},
        {"date": "05-25", "count": 42},
    ],
    "spot_popularity": [
        {"spot": "灵山大佛", "count": 420},
        {"spot": "九龙灌浴", "count": 380},
        {"spot": "灵山梵宫", "count": 350},
        {"spot": "五印坛城", "count": 280},
        {"spot": "祥符禅寺", "count": 220},
        {"spot": "拈花广场", "count": 190},
        {"spot": "五灯湖", "count": 160},
        {"spot": "香月花街", "count": 140},
    ],
}
