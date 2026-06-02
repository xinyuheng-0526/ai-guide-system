"""路线推荐接口"""
from fastapi import APIRouter
from app.services.route_service import recommend_route, get_all_routes, get_spot_info
from app.models.schemas import RouteRequest

router = APIRouter()


@router.post("/recommend")
async def recommend(req: RouteRequest):
    """推荐游览路线"""
    route = recommend_route(
        interest=req.interest,
        duration=req.duration,
        age_group=req.age_group,
    )
    return route


@router.get("/all")
async def all_routes():
    """获取所有路线"""
    return {"routes": get_all_routes()}


@router.get("/spot/{name}")
async def spot_info(name: str):
    """获取景点信息"""
    info = get_spot_info(name)
    if not info:
        return {"message": "未找到该景点"}
    return info
