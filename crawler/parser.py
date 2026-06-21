"""
crawler.parser.py — 微博数据解析器
====================================
将微博 API（m.weibo.cn）返回的原始 JSON 数据解析为标准化 dict，
供后续存储和分析使用。

支持的解析字段：
  - 博文：发布日期时间、内容（去 HTML）、点赞/评论/转发数、是否原创
  - 用户：用户名、性别、所在地域、粉丝数、关注数

时间格式支持：
  - 相对时间："刚刚" / "X分钟前" / "X小时前" / "昨天 HH:MM"
  - 绝对时间："MM-DD" / "MM-DD HH:MM" / "Tue Jan 16 08:40:38 +0800 2024"
"""

import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Optional


# ================================================================
# 内部辅助函数
# ================================================================

def _infer_year(month: int, now: datetime) -> int:
    """
    根据月份推断合理年份（防止跨年 Bug）。

    问题场景：微博 API 有时只返回 "MM-DD" 不带年份。
    如果当前是 2024 年 1 月，解析到 "12-31" → 直接加 2024 年会得到
    2024-12-31（未来时间），实际上应该是 2023-12-31。

    判断规则：如果解析出的月份比当前月份超前超过 3 个月，
    则认为该微博来自"去年"。

    Args:
        month: 解析出的月份（1-12）
        now: 当前 datetime

    Returns:
        int: 推断出的年份

    Examples:
        >>> _infer_year(12, datetime(2024, 1, 15))  # 1月解析到12月
        2023
        >>> _infer_year(3, datetime(2024, 1, 15))   # 1月解析到3月
        2024
        >>> _infer_year(6, datetime(2026, 6, 21))   # 相同月份
        2026
    """
    current_month = now.month
    current_year = now.year
    if month - current_month > 3:
        return current_year - 1
    return current_year


# ================================================================
# 文本清理
# ================================================================

def clean_html(text: str) -> str:
    """
    去除 HTML 标签，保留纯文本内容。

    处理步骤：
    1. 将 <br/> 等换行标签替换为空格
    2. 移除所有 HTML 标签（保留标签内的文本）
    3. 规范化空白字符
    4. 移除微博特有的截断后缀（"收起全文"、"展开全文"）

    Args:
        text: 可能包含 HTML 标签的原始文本

    Returns:
        str: 纯文本字符串，HTML 标签已被移除
    """
    if not text:
        return ""
    # 换行标签 → 空格
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    # 移除所有 HTML 标签
    text = re.sub(r"<[^>]+>", "", text)
    # 合并多余空白
    text = re.sub(r"\s+", " ", text).strip()
    # 移除微博截断后缀
    text = re.sub(r"\s*收起全文$", "", text)
    text = re.sub(r"\s*展开全文$", "", text)
    return text


# ================================================================
# 字段标准化
# ================================================================

def parse_gender(gender_str: str) -> str:
    """
    将微博 API 返回的性别代号标准化为中文标签。

    Args:
        gender_str: 原始性别值（"m", "f", "男", "女", "male", "female" 等）

    Returns:
        str: "男" / "女" / "未知"
    """
    if not gender_str:
        return "未知"
    gender_str = str(gender_str).strip().lower()
    if gender_str in ("m", "男", "male"):
        return "男"
    if gender_str in ("f", "女", "female"):
        return "女"
    return "未知"


def parse_location(province: str = "", city: str = "") -> str:
    """
    标准化地域字段，合并省份和城市并去除冗余后缀。

    Args:
        province: 省份字符串（如 "四川省"、"北京"）
        city: 城市字符串（如 "成都市"、"朝阳"）

    Returns:
        str: 标准化后的地域描述（如 "四川 成都"），无信息时返回 "未知"
    """
    parts = []
    if province and province.strip():
        p = province.strip()
        # 去掉"省/市/自治区/特别行政区"等冗余后缀
        for suffix in ("省", "市", "自治区", "特别行政区"):
            if p.endswith(suffix) and len(p) > len(suffix):
                p = p[: -len(suffix)]
        parts.append(p)
    if city and city.strip():
        c = city.strip()
        if c.endswith("市") and len(c) > 1:
            c = c[:-1]
        parts.append(c)
    return " ".join(parts) if parts else "未知"


def parse_followers(value) -> int:
    """
    解析粉丝数/关注数，处理微博 API 中的中文单位。

    API 可能返回多种格式：
    - 纯数字: 2128
    - 字符串数字: "2128"
    - 带"万": "46.9万"
    - 带"亿": "1.2亿"

    Args:
        value: 原始值（int / float / str / None）

    Returns:
        int: 整数化的粉丝数，解析失败返回 0
    """
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return max(0, int(value))
    value = str(value).strip()
    if not value or value == "None":
        return 0
    try:
        if "亿" in value:
            return int(float(value.replace("亿", "")) * 100_000_000)
        if "万" in value:
            return int(float(value.replace("万", "")) * 10_000)
        return int(float(value))
    except (ValueError, TypeError):
        return 0


def parse_created_at(created_at_str: str) -> Optional[str]:
    """
    解析微博发布时间，统一输出为 "YYYY-MM-DD HH:MM:SS" 格式。

    支持的时间格式（微博 API 返回）：
    - "刚刚"               → 当前时间
    - "X分钟前"             → 当前时间 - X 分钟
    - "X小时前"             → 当前时间 - X 小时
    - "昨天 HH:MM"          → 昨天对应时间
    - "MM-DD"               → 当年（或去年）对应日期
    - "MM-DD HH:MM"         → 同上，带时间
    - "Tue Jan 16 08:40:38 +0800 2024" → 标准 RFC 2822 格式

    Args:
        created_at_str: 微博 API 返回的原始时间字符串

    Returns:
        str | None: 标准化的时间字符串，解析失败返回 None
    """
    if not created_at_str:
        return None

    now = datetime.now()

    try:
        created_at_str = created_at_str.strip()

        # --- 相对时间 ---
        if "刚刚" in created_at_str:
            return now.strftime("%Y-%m-%d %H:%M:%S")

        if "分钟前" in created_at_str:
            minutes = int(re.search(r"(\d+)", created_at_str).group(1))
            dt = now - timedelta(minutes=minutes)
            return dt.strftime("%Y-%m-%d %H:%M:%S")

        if "小时前" in created_at_str:
            hours = int(re.search(r"(\d+)", created_at_str).group(1))
            dt = now - timedelta(hours=hours)
            return dt.strftime("%Y-%m-%d %H:%M:%S")

        if "昨天" in created_at_str:
            yesterday = now - timedelta(days=1)
            time_match = re.search(r"(\d{2}):(\d{2})", created_at_str)
            if time_match:
                return (
                    yesterday.strftime("%Y-%m-%d")
                    + f" {time_match.group(1)}:{time_match.group(2)}:00"
                )
            return yesterday.strftime("%Y-%m-%d") + " 00:00:00"

        # --- 不带年份的绝对时间 ---
        if re.match(r"^\d{2}-\d{2}$", created_at_str):
            # "MM-DD" 格式
            month, day = created_at_str.split("-")
            month, day = int(month), int(day)
            year = _infer_year(month, now)
            return f"{year}-{month:02d}-{day:02d} 00:00:00"

        if re.match(r"^\d{2}-\d{2}\s+\d{2}:\d{2}$", created_at_str):
            # "MM-DD HH:MM" 格式
            date_part, time_part = created_at_str.split()
            month, day = date_part.split("-")
            month, day = int(month), int(day)
            year = _infer_year(month, now)
            return f"{year}-{month:02d}-{day:02d} {time_part}:00"

        # --- 标准英文日期格式（RFC 2822） ---
        if re.match(
            r"^[A-Z][a-z]{2}\s+[A-Z][a-z]{2}\s+\d{1,2}\s+",
            created_at_str,
        ):
            # "Tue Jan 16 08:40:38 +0800 2024"
            try:
                dt = parsedate_to_datetime(created_at_str)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                return created_at_str

        # --- 无法识别的格式，原样返回 ---
        return created_at_str

    except Exception:
        return created_at_str


# ================================================================
# 微博卡片解析
# ================================================================

def parse_weibo_card(card: dict) -> Optional[dict]:
    """
    解析微博搜索结果中的一条卡片 JSON，提取所有标准化字段。

    对应 m.weibo.cn API 返回的 mblog 对象，提取以下信息：

    | 分类   | 字段          | API 来源路径              |
    |--------|---------------|---------------------------|
    | 博文   | post_id       | mblog.id                  |
    | 博文   | publish_time  | mblog.created_at          |
    | 博文   | content       | mblog.text（去HTML）       |
    | 博文   | likes         | mblog.attitudes_count     |
    | 博文   | comments_count| mblog.comments_count      |
    | 博文   | reposts       | mblog.reposts_count       |
    | 博文   | is_original   | mblog.retweeted_status    |
    | 用户   | username      | mblog.user.screen_name    |
    | 用户   | gender        | mblog.user.gender         |
    | 用户   | location      | mblog.user.province+city  |
    | 用户   | followers     | mblog.user.followers_count|
    | 用户   | following     | mblog.user.follow_count   |

    Args:
        card: API 返回的单张卡片 dict，必须包含 "mblog" 字段

    Returns:
        dict | None: 标准化后的微博数据 dict，解析失败返回 None
    """
    try:
        if "mblog" not in card:
            return None

        mblog = card["mblog"]

        # ------ 博文字段 ------
        post_id = mblog.get("id", "")
        created_at = mblog.get("created_at", "")
        publish_time = parse_created_at(created_at)
        content = clean_html(mblog.get("text", ""))
        likes = int(mblog.get("attitudes_count", 0))
        comments = int(mblog.get("comments_count", 0))
        reposts = int(mblog.get("reposts_count", 0))
        # 有 retweeted_status 字段说明是转发微博
        is_original = "否" if mblog.get("retweeted_status") else "是"

        # ------ 用户字段 ------
        user = mblog.get("user", {})
        if not user:
            return None

        username = user.get("screen_name", "未知")
        gender = parse_gender(user.get("gender", ""))
        location = parse_location(
            user.get("province", ""),
            user.get("city", ""),
        )
        followers = parse_followers(user.get("followers_count", 0))
        following = parse_followers(user.get("follow_count", 0))

        return {
            "post_id": str(post_id),
            "publish_time": publish_time or "",
            "content": content,
            "likes": likes,
            "comments_count": comments,
            "reposts": reposts,
            "is_original": is_original,
            "username": username,
            "gender": gender,
            "location": location,
            "followers": followers,
            "following": following,
        }

    except Exception:
        # 单条卡片解析失败不应中断整个爬取流程
        # 异常原因已在调用方（crawl_topic_posts）统计并记录
        return None
