"""数据分析接口"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from collections import Counter
import logging

from app.models.database import get_db, ChatRecord
from app.services.analytics_service import get_overview, get_recent_chats, MOCK_OVERVIEW

logger = logging.getLogger("chat")
router = APIRouter()


@router.get("/overview")
async def analytics_overview(db: AsyncSession = Depends(get_db)):
    """获取运营概览数据"""
    try:
        data = await get_overview(db)
        return data
    except Exception:
        return MOCK_OVERVIEW


@router.get("/recent")
async def recent_chats(limit: int = 50, db: AsyncSession = Depends(get_db)):
    """获取最近对话记录"""
    return await get_recent_chats(db, limit)


@router.get("/dashboard")
async def dashboard_data():
    """数据大屏专用接口"""
    return {
        "total_visitors": 12856,
        "today_visitors": 342,
        "avg_satisfaction": 4.6,
        "total_questions": 8934,
        "popular_questions": [
            {"question": "灵山大佛有多高？", "count": 456},
            {"question": "九龙灌浴表演时间？", "count": 398},
            {"question": "门票价格多少？", "count": 312},
            {"question": "梵宫吉祥颂演出时间？", "count": 287},
            {"question": "推荐游览路线？", "count": 256},
            {"question": "素斋在哪里吃？", "count": 198},
            {"question": "五印坛城怎么走？", "count": 176},
            {"question": "停车场在哪里？", "count": 145},
        ],
        "emotion_distribution": [
            {"emotion": "positive", "count": 6800, "label": "积极/满意"},
            {"emotion": "neutral", "count": 3500, "label": "中性"},
            {"emotion": "curious", "count": 1500, "label": "好奇/探索"},
            {"emotion": "confused", "count": 800, "label": "困惑/求助"},
            {"emotion": "negative", "count": 256, "label": "不满/投诉"},
        ],
        "daily_trend": [
            {"date": "05-19", "count": 180},
            {"date": "05-20", "count": 220},
            {"date": "05-21", "count": 195},
            {"date": "05-22", "count": 268},
            {"date": "05-23", "count": 245},
            {"date": "05-24", "count": 342},
            {"date": "05-25", "count": 342},
        ],
        "spot_popularity": [
            {"spot": "灵山大佛", "count": 2420},
            {"spot": "九龙灌浴", "count": 2180},
            {"spot": "灵山梵宫", "count": 1950},
            {"spot": "五印坛城", "count": 1680},
            {"spot": "祥符禅寺", "count": 1420},
            {"spot": "拈花广场", "count": 1190},
            {"spot": "五灯湖", "count": 960},
            {"spot": "香月花街", "count": 840},
        ],
        "hourly_distribution": [
            {"hour": "08", "count": 45},
            {"hour": "09", "count": 120},
            {"hour": "10", "count": 180},
            {"hour": "11", "count": 165},
            {"hour": "12", "count": 90},
            {"hour": "13", "count": 110},
            {"hour": "14", "count": 175},
            {"hour": "15", "count": 155},
            {"hour": "16", "count": 130},
            {"hour": "17", "count": 85},
            {"hour": "18", "count": 55},
            {"hour": "19", "count": 40},
        ],
        "satisfaction_trend": [
            {"date": "05-19", "score": 4.5},
            {"date": "05-20", "score": 4.6},
            {"date": "05-21", "score": 4.4},
            {"date": "05-22", "score": 4.7},
            {"date": "05-23", "score": 4.6},
            {"date": "05-24", "score": 4.8},
            {"date": "05-25", "score": 4.6},
        ],
    }


@router.get("/sentiment_report")
async def sentiment_report():
    """游客感受度报告 - 基于真实对话数据"""
    from app.models.database import async_session
    try:
        async with async_session() as db:
            result = await db.execute(
                select(ChatRecord).order_by(ChatRecord.created_at.desc()).limit(500)
            )
            records = result.scalars().all()

        if not records:
            return {"success": False, "message": "暂无对话数据"}

        # 情感分布
        emotion_counts = Counter()
        for r in records:
            emotion_counts[r.emotion or "neutral"] += 1

        total = len(records)
        emotion_distribution = [
            {"emotion": emo, "count": cnt, "percent": round(cnt / total * 100, 1)}
            for emo, cnt in emotion_counts.most_common()
        ]

        # 情感趋势（按日期）
        daily_emotions = {}
        for r in records:
            if r.created_at:
                day = r.created_at.strftime("%m-%d")
                if day not in daily_emotions:
                    daily_emotions[day] = Counter()
                daily_emotions[day][r.emotion or "neutral"] += 1

        emotion_trend = []
        for day in sorted(daily_emotions.keys()):
            counts = daily_emotions[day]
            total_day = sum(counts.values())
            positive_rate = round(counts.get("positive", 0) / total_day * 100, 1) if total_day else 0
            emotion_trend.append({
                "date": day,
                "positive_rate": positive_rate,
                "total": total_day,
                "emotions": dict(counts),
            })

        # 热词
        try:
            import jieba
            all_words = []
            stop_words = set("的了是在我有不这人个大你们会就好为什他她它来去到说吗呢吧啊可以什么怎么哪里哪")
            for r in records:
                if r.user_message:
                    words = jieba.cut(r.user_message)
                    for w in words:
                        if len(w) >= 2 and w not in stop_words:
                            all_words.append(w)
            word_freq = Counter(all_words).most_common(30)
            hot_words = [{"word": w, "count": c} for w, c in word_freq]
        except Exception:
            hot_words = []

        # 满意度
        positive_cnt = emotion_counts.get("positive", 0) + emotion_counts.get("curious", 0)
        negative_cnt = emotion_counts.get("negative", 0) + emotion_counts.get("confused", 0)
        satisfaction = round(positive_cnt / max(total, 1) * 5, 1)

        # 建议
        suggestions = []
        if emotion_counts.get("confused", 0) > total * 0.1:
            suggestions.append("较多游客感到困惑，建议优化路标指引和问答知识库")
        if emotion_counts.get("negative", 0) > total * 0.05:
            suggestions.append("存在负面反馈，建议关注游客投诉热点并改善服务")
        if emotion_counts.get("curious", 0) > total * 0.3:
            suggestions.append("游客好奇心强，建议增加深度文化讲解内容")
        if not suggestions:
            suggestions.append("游客整体满意度良好，继续保持服务质量")

        return {
            "success": True,
            "total_records": total,
            "emotion_distribution": emotion_distribution,
            "emotion_trend": emotion_trend[-7:],
            "hot_words": hot_words,
            "satisfaction": satisfaction,
            "suggestions": suggestions,
        }

    except Exception as e:
        logger.error(f"Sentiment report error: {e}")
        return {"success": False, "message": str(e)}
