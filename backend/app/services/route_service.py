"""个性化路线推荐服务"""
from typing import List, Dict


# 灵山胜境游览路线
ROUTES = {
    "history_lover": {
        "name": "历史文化爱好者路线（6小时深度游）",
        "interest": "历史",
        "duration": "6小时",
        "spots": [
            {"name": "灵山大照壁", "desc": "赵朴初先生题写的'华夏第一壁'，全长39.8米", "time": "20min"},
            {"name": "五明桥", "desc": "五座汉白玉石桥，象征佛教五种智慧", "time": "15min"},
            {"name": "佛足坛", "desc": "复刻佛祖真身脚印，足心刻有32种吉祥图案", "time": "15min"},
            {"name": "五智门", "desc": "五门六柱石牌坊，象征五方五佛", "time": "10min"},
            {"name": "祥符禅寺", "desc": "唐代千年古刹，始建于贞观年间", "time": "40min"},
            {"name": "灵山大佛", "desc": "88米高露天青铜释迦牟尼立像", "time": "60min"},
            {"name": "灵山梵宫", "desc": "佛教艺术殿堂，世界佛教论坛会址", "time": "90min"},
            {"name": "五印坛城", "desc": "藏传佛教文化瑰宝", "time": "60min"},
        ],
        "tips": [
            "祥符禅寺的千年银杏秋季金黄绝美",
            "梵宫《吉祥颂》演出时间：10:35/11:30/14:00/16:00",
            "建议上午9点前入园避开人流高峰",
        ]
    },
    "nature_lover": {
        "name": "自然风光爱好者路线（5小时全景游）",
        "interest": "自然",
        "duration": "5小时",
        "spots": [
            {"name": "佛足坛", "desc": "祈福朝圣起点", "time": "15min"},
            {"name": "九龙灌浴", "desc": "动态音乐喷泉，花开见佛", "time": "30min"},
            {"name": "菩提大道", "desc": "印度正宗菩提树，禅意林荫步道", "time": "30min"},
            {"name": "灵山大佛", "desc": "登顶俯瞰太湖全景", "time": "60min"},
            {"name": "曼飞龙塔", "desc": "南传佛教园林景观", "time": "20min"},
            {"name": "灵山精舍", "desc": "禅意园林，天人合一", "time": "30min"},
        ],
        "tips": [
            "菩提大道春季菩提花开时景致绝美",
            "大佛平台是拍摄太湖日落的绝佳位置",
            "灵山精舍素斋需提前预约",
        ]
    },
    "family": {
        "name": "亲子家庭路线（4小时轻松游）",
        "interest": "亲子",
        "duration": "4小时",
        "spots": [
            {"name": "九龙灌浴", "desc": "动态表演，孩子最爱", "time": "30min"},
            {"name": "佛手广场", "desc": "摸'天下第一掌'沾福气", "time": "20min"},
            {"name": "百子戏弥勒", "desc": "百名孩童嬉戏弥勒，童趣满满", "time": "20min"},
            {"name": "灵山梵宫", "desc": "星空穹顶，琉璃艺术", "time": "60min"},
            {"name": "五印坛城", "desc": "转经筒体验藏式文化", "time": "40min"},
        ],
        "tips": [
            "九龙灌浴表演前10分钟到场占位",
            "百子戏弥勒是亲子拍照的热门点位",
            "梵宫圣坛的《吉祥颂》适合全家观看",
        ]
    },
    "nianhuawan": {
        "name": "拈花湾禅意体验路线（5小时）",
        "interest": "禅意",
        "duration": "5小时",
        "spots": [
            {"name": "拈花广场", "desc": "拈花微笑雕塑，小镇门户", "time": "20min"},
            {"name": "香月花街", "desc": "禅意商业街，文创美食", "time": "60min"},
            {"name": "拈花堂", "desc": "禅坐抄经，静心体验", "time": "60min"},
            {"name": "梵天花海", "desc": "四季花海，自然之美", "time": "40min"},
            {"name": "五灯湖", "desc": "夜间灯光秀《禅行》", "time": "60min"},
        ],
        "tips": [
            "拈花堂禅意讲座每日10:30、15:30",
            "五灯湖夜间灯光秀19:00/20:00各一场",
            "香月花街夜间灯笼亮起后氛围绝佳",
        ]
    },
}


def recommend_route(interest: str = "历史", duration: str = "半天",
                    age_group: str = "成人") -> Dict:
    """根据兴趣推荐路线"""
    # 匹配最合适的路线
    if "自然" in interest or "风光" in interest:
        key = "nature_lover"
    elif "亲子" in interest or "孩子" in interest or "儿童" in interest or "家庭" in interest:
        key = "family"
    elif "拈花" in interest or "禅" in interest or "小镇" in interest:
        key = "nianhuawan"
    else:
        key = "history_lover"

    route = ROUTES[key].copy()

    # 根据时长过滤
    if "半" in duration or "3" in duration or "短" in duration:
        route["spots"] = route["spots"][:5]
        route["name"] = route["name"].replace("深度游", "精华游").replace("全景", "精华")

    return route


def get_all_routes() -> List[Dict]:
    """获取所有路线"""
    return list(ROUTES.values())


def get_spot_info(spot_name: str) -> Dict:
    """获取景点信息"""
    for route in ROUTES.values():
        for spot in route["spots"]:
            if spot_name in spot["name"]:
                return spot
    return {}
