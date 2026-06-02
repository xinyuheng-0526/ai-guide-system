"""情感分析服务"""
import re
from typing import Dict, List


EMOTION_KEYWORDS = {
    "positive": [
        # 中文
        "开心", "高兴", "喜欢", "棒", "好", "漂亮", "美丽", "不错", "满意",
        "感谢", "谢谢", "厉害", "太好了", "很棒", "赞", "优秀", "精彩",
        "好玩", "有趣", "幸福", "快乐", "兴奋", "太美了", "好美", "震撼",
        "壮观", "舒服", "惬意", "享受", "完美", "推荐", "值得",
        # 英文
        "happy", "great", "love", "beautiful", "amazing", "wonderful", "awesome",
        "nice", "good", "thank", "thanks", "exciting", "excited", "enjoy",
        "perfect", "fantastic", "impressive", "cool",
    ],
    "negative": [
        # 中文
        "差", "失望", "不好", "无聊", "贵", "投诉", "生气", "不满意", "糟糕", "坑",
        "累", "疲惫", "难受", "疼", "痛", "热", "冷", "饿", "渴", "烦",
        "害怕", "担心", "焦虑", "着急", "赶时间", "排队", "人多", "拥挤",
        "走不动", "脚疼", "中暑", "不舒服", "难过", "伤心", "后悔",
        # 英文
        "tired", "exhausted", "pain", "hurt", "sore", "hot", "cold", "hungry",
        "thirsty", "boring", "bad", "angry", "worried", "scared", "afraid",
        "crowded", "queue", "wait", "disappointed", "sick", "uncomfortable",
        "feet hurt", "can't walk", "too far", "too hot", "too cold",
    ],
    "curious": [
        # 中文
        "为什么", "怎么", "什么", "哪", "谁", "什么时候", "如何", "多少", "几个",
        "介绍一下", "讲讲", "说说", "告诉", "想知道", "好奇", "有什么",
        # 英文
        "why", "how", "what", "where", "when", "who", "which", "tell me",
        "explain", "describe", "interested", "curious",
    ],
    "confused": [
        # 中文
        "不明白", "不懂", "什么意思", "不清楚", "不知道在哪", "迷路",
        "找不到", "怎么走", "在哪", "哪里", "方向", "路", "出口",
        # 英文
        "lost", "confused", "don't understand", "where is", "how to get",
        "can't find", "direction", "way", "exit", "lost",
    ],
}

EMOTION_EMOJI = {
    "positive": "\U0001f60a",    # 😊
    "negative": "\U0001f614",    # 😔
    "neutral": "\U0001f60c",     # 😌
    "curious": "\U0001f914",     # 🤔
    "confused": "\U0001f635",    # 😵
}


def analyze_emotion_simple(text: str) -> str:
    """基于关键词的简单情感分析（不依赖LLM）"""
    scores = {k: 0 for k in ["positive", "negative", "curious", "confused"]}

    for emotion, keywords in EMOTION_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                scores[emotion] += 1

    # 问号表示好奇
    if "？" in text or "?" in text:
        scores["curious"] += 1

    max_score = max(scores.values())

    if max_score == 0:
        return "neutral"

    return max(scores, key=scores.get)


def get_emotion_emoji(emotion: str) -> str:
    """获取情感对应的emoji"""
    return EMOTION_EMOJI.get(emotion, EMOTION_EMOJI["neutral"])


def analyze_batch_emotions(records: List[Dict]) -> Dict:
    """批量分析情感分布"""
    distribution = {}
    for record in records:
        emotion = record.get("emotion", "neutral")
        distribution[emotion] = distribution.get(emotion, 0) + 1
    return distribution
