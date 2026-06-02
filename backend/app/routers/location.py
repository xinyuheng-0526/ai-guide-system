"""GPS定位接口 - 最近景点匹配"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
import math
import logging

logger = logging.getLogger("chat")
router = APIRouter()


class LocationRequest(BaseModel):
    latitude: float
    longitude: float
    language: str = "zh"


# 灵山胜境主要景点坐标（近似值）
SCENIC_SPOTS = [
    {"name": "灵山大照壁", "lat": 31.4285, "lng": 120.0955, "id": "LS-001"},
    {"name": "五明桥", "lat": 31.4290, "lng": 120.0955, "id": "LS-002"},
    {"name": "佛足坛", "lat": 31.4295, "lng": 120.0955, "id": "LS-003"},
    {"name": "五智门", "lat": 31.4300, "lng": 120.0955, "id": "LS-004"},
    {"name": "菩提大道", "lat": 31.4305, "lng": 120.0955, "id": "LS-005"},
    {"name": "九龙灌浴", "lat": 31.4315, "lng": 120.0955, "id": "LS-006"},
    {"name": "降魔浮雕", "lat": 31.4320, "lng": 120.0955, "id": "LS-007"},
    {"name": "阿育王柱", "lat": 31.4325, "lng": 120.0955, "id": "LS-008"},
    {"name": "百子戏弥勒", "lat": 31.4330, "lng": 120.0955, "id": "LS-009"},
    {"name": "祥符禅寺", "lat": 31.4335, "lng": 120.0960, "id": "LS-010"},
    {"name": "灵山大佛", "lat": 31.4345, "lng": 120.0960, "id": "LS-011"},
    {"name": "灵山梵宫", "lat": 31.4310, "lng": 120.0930, "id": "LS-013"},
    {"name": "五印坛城", "lat": 31.4300, "lng": 120.0930, "id": "LS-014"},
    {"name": "拈花广场", "lat": 31.4270, "lng": 120.0940, "id": "NH-001"},
    {"name": "梵天花海", "lat": 31.4265, "lng": 120.0930, "id": "NH-002"},
    {"name": "香月花街", "lat": 31.4275, "lng": 120.0940, "id": "NH-003"},
    {"name": "拈花堂", "lat": 31.4275, "lng": 120.0945, "id": "NH-004"},
    {"name": "五灯湖", "lat": 31.4265, "lng": 120.0945, "id": "NH-005"},
]


def _haversine(lat1, lng1, lat2, lng2):
    """计算两点间距离（米）"""
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lng2 - lng1)
    a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


@router.post("/nearby")
async def find_nearby(req: LocationRequest):
    """根据GPS坐标返回最近的景点 + 自动讲解"""
    results = []
    for spot in SCENIC_SPOTS:
        dist = _haversine(req.latitude, req.longitude, spot["lat"], spot["lng"])
        results.append({**spot, "distance": round(dist)})

    results.sort(key=lambda x: x["distance"])
    nearest = results[:5]
    spot = nearest[0]

    lang = req.language

    # 生成附近景点列表
    spot_list = "\n".join([
        f"• {s['name']}（约{s['distance']}米）" for s in nearest
    ])

    # 自动生成讲解
    from app.services.rag_service import get_rag_service
    from app.services.llm_service import get_llm_service
    rag = get_rag_service()
    context_docs = rag.search(spot["name"], top_k=2)

    lang_hint = {"en": "Respond in English.", "ja": "日本語で回答してください。"}.get(lang, "")

    if context_docs:
        context = "\n".join([d["content"][:150] for d in context_docs])
        prompt = f"游客正在{spot['name']}附近。以下是景点信息：\n{context}\n\n请用2-3句话简要介绍这个景点，并告诉游客附近还有哪些景点可以参观。{lang_hint}"
    else:
        prompt = f"游客正在{spot['name']}附近，请简要介绍并推荐附近景点。{lang_hint}"

    llm = get_llm_service()
    intro = llm._call_api([
        {"role": "system", "content": "你是灵山胜境AI导游灵灵，用热情亲切的语气，简短介绍。"},
        {"role": "user", "content": prompt},
    ], max_tokens=256)

    if lang == "en":
        msg = f"You are near {spot['name']} ({spot['distance']}m away).\n\nNearby spots:\n{spot_list}"
    elif lang == "ja":
        msg = f"現在地は{spot['name']}付近（約{spot['distance']}メートル）。\n\n周辺スポット：\n{spot_list}"
    else:
        msg = f"您当前位置距离{spot['name']}约{spot['distance']}米。\n\n附近景点：\n{spot_list}"

    return {
        "success": True,
        "nearest": nearest,
        "message": msg,
        "intro": intro,
        "spot_name": spot["name"],
    }


@router.post("/simulate")
async def simulate_location(spot_name: str = "灵山大佛"):
    """模拟定位（用于终端设备无GPS时的演示）"""
    for spot in SCENIC_SPOTS:
        if spot["name"] in spot_name or spot_name in spot["name"]:
            return {
                "success": True,
                "spot": spot,
                "message": f"已定位到：{spot['name']}",
            }
    return {"success": False, "message": "未找到匹配的景点"}
