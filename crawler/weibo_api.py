"""
crawler.weibo_api.py — 微博 API 封装（HTTP 请求模式）
======================================================
基于 m.weibo.cn 移动端私有 API 的请求封装。

核心功能:
  - search_topic(): 按关键词搜索微博，返回 JSON
  - get_cards_from_response(): 从 API 响应中提取微博卡片
  - crawl_topic_posts(): 完整的"搜索→翻页→解析"爬取流程
  - enrich_posts_with_full_content(): 通过 extend API 补全截断的博文正文

注意:
  - 需要有效的微博 SUB Cookie 才能正常访问
  - 搜索 API 返回质量不稳定（大量垃圾/推广内容混入）
  - 生产环境建议使用 selenium_crawler.py（真实浏览器模式）
"""

import requests
from urllib.parse import quote

from config import COOKIE
from crawler.utils import get_random_ua, random_delay, retry_request, logger

# ---- 常量 ----

BASE_URL = "https://m.weibo.cn"
SEARCH_API = f"{BASE_URL}/api/container/getIndex"


# ================================================================
# 请求构造
# ================================================================

def _build_headers(referer: str = "") -> dict:
    """
    构建 API 请求头。

    自动处理 Cookie 格式：
    - 如果 COOKIE 不含 "=" → 视为 SUB 值，自动拼接 "SUB=xxx"
    - 如果已含 "=" → 直接使用（支持多 Cookie 场景）

    Args:
        referer: 可选的 Referer 头（微博 API 检查来源）

    Returns:
        dict: HTTP 请求头
    """
    if "=" not in COOKIE:
        cookie_str = f"SUB={COOKIE}"
    else:
        cookie_str = COOKIE

    headers = {
        "User-Agent": get_random_ua(),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Cookie": cookie_str,
        "X-Requested-With": "XMLHttpRequest",
    }
    if referer:
        headers["Referer"] = referer
    return headers


# ================================================================
# API 端点
# ================================================================

def search_topic(keyword: str, page: int = 1) -> dict | None:
    """
    搜索话题关键词，获取指定页的 JSON 响应。

    使用 m.weibo.cn 的 container/getIndex 接口，
    containerid 格式为 "100103type=1&q=关键词"。

    Args:
        keyword: 搜索关键词
        page: 页码（从 1 开始，每页约 10-15 条）

    Returns:
        dict | None: API 返回的完整 JSON，请求失败返回 None

    Note:
        返回的卡片中 card_type=9 为普通微博，card_type=11 可能包含
        card_group 子卡片（热门话题/推广等）。
    """
    containerid = f"100103type=1&q={quote(keyword)}"
    encoded_containerid = quote(containerid, safe="")

    params = {
        "containerid": encoded_containerid,
        "page_type": "searchall",
        "page": page,
    }

    def _do_request():
        return requests.get(
            SEARCH_API,
            params=params,
            headers=_build_headers(
                referer=f"https://m.weibo.cn/search?containerid={encoded_containerid}"
            ),
            timeout=30,
        )

    response = retry_request(_do_request)
    if response is None:
        return None

    try:
        data = response.json()
        if data.get("ok") != 1:
            logger.warning(
                "API 返回异常: ok=%s, msg=%s",
                data.get("ok"),
                data.get("msg", "未知错误"),
            )
        return data
    except Exception as e:
        logger.error("JSON 解析失败: %s", e)
        return None


def get_cards_from_response(data: dict) -> list[dict]:
    """
    从搜索 API 响应中提取所有微博卡片。

    处理两种卡片结构：
    1. card_type=9 → 直接包含 mblog 字段（普通微博）
    2. card_type=11 → 包含 card_group，遍历子卡片提取其中的 mblog

    Args:
        data: search_topic() 返回的完整 JSON dict

    Returns:
        list[dict]: 微博卡片列表，每项保证包含 "mblog" 字段
    """
    if not data or data.get("ok") != 1:
        return []

    try:
        cards = data.get("data", {}).get("cards", [])
        weibo_cards = []

        for card in cards:
            ct = card.get("card_type")

            # 类型 9：普通微博，直接取 mblog
            if ct == 9 and "mblog" in card:
                weibo_cards.append(card)

            # 类型 11：话题/推广卡片，嵌套在 card_group 中
            elif "card_group" in card:
                for sub_card in card["card_group"]:
                    if sub_card.get("card_type") == 9 and "mblog" in sub_card:
                        weibo_cards.append(sub_card)

        return weibo_cards

    except Exception as e:
        logger.error("解析卡片列表失败: %s", e)
        return []


def get_total_count(data: dict) -> int:
    """
    从搜索 API 响应中获取总结果数。

    Args:
        data: search_topic() 返回的完整 JSON dict

    Returns:
        int: 搜索结果总数，无法获取时返回 0
    """
    try:
        return data.get("data", {}).get("cardlistInfo", {}).get("total", 0)
    except Exception:
        return 0


def get_post_full_content(post_id: str) -> str:
    """
    获取单条微博的完整（非截断）正文。

    搜索 API 返回的 text 通常被截断（以"...全文"结尾），
    通过 statuses/extend 接口获取 longTextContent 字段得到完整文本。

    Args:
        post_id: 微博 ID

    Returns:
        str: 完整博文文本（HTML 格式），失败返回空字符串
    """
    url = f"{BASE_URL}/statuses/extend?id={post_id}"
    headers = _build_headers(referer=f"https://m.weibo.cn/detail/{post_id}")

    def _do_request():
        return requests.get(url, headers=headers, timeout=30)

    response = retry_request(_do_request)
    if response is None:
        return ""

    try:
        data = response.json()
        if data.get("ok") == 1:
            return data.get("data", {}).get("longTextContent", "")
    except Exception:
        pass
    return ""


# ================================================================
# 完整爬取流程
# ================================================================

def crawl_topic_posts(keyword: str, target_count: int = 300) -> list[dict]:
    """
    爬取指定话题的微博数据（完整的搜索→翻页→解析流程）。

    流程说明：
    1. 逐页调用 search_topic() 获取原始 JSON
    2. 用 get_cards_from_response() 提取微博卡片
    3. 用 parser.parse_weibo_card() 解析为标准 dict
    4. 去重后追加到结果列表
    5. 可选：通过 enrich_posts_with_full_content() 补全截断内容

    容错策略：
    - 第 1 页失败 → 硬错误，直接返回空列表
    - 连续 3 页失败 → 止损，保存已有数据
    - cards 为空 → 正常结束（无更多数据）
    - 单条解析失败 → 统计但跳过，不影响其他卡片

    Args:
        keyword: 话题关键词
        target_count: 目标爬取数量（默认 300）

    Returns:
        list[dict]: 标准化微博数据列表，每项含 12 个字段
    """
    from crawler.parser import parse_weibo_card

    all_posts = []
    page = 1
    seen_ids = set()
    consecutive_failures = 0
    MAX_CONSECUTIVE_FAILURES = 3

    logger.info(
        "开始爬取话题「%s」，目标数量: %d 条", keyword, target_count
    )
    print(f"\n{'='*60}")
    print(f"🔍 爬取话题: {keyword}")
    print(f"📊 目标数量: {target_count} 条")
    print(f"{'='*60}\n")

    while len(all_posts) < target_count:
        logger.info("正在请求第 %d 页...", page)

        data = search_topic(keyword, page)

        # ---- 请求失败处理 ----
        if data is None or data.get("ok") != 1:
            consecutive_failures += 1
            reason = (
                "网络请求失败（重试已耗尽）"
                if data is None
                else f"API 返回 ok={data.get('ok')}"
            )
            logger.warning(
                "第 %d 页 %s，连续失败 %d/%d",
                page, reason, consecutive_failures, MAX_CONSECUTIVE_FAILURES,
            )

            # 第 1 页失败 → 硬错误
            if page == 1 and not all_posts:
                logger.error(
                    "❌ 第 1 页就请求失败，无法继续！\n"
                    "   可能原因：\n"
                    "   1. Cookie 已过期 → 请重新从浏览器获取 SUB Cookie\n"
                    "   2. 网络连接问题 → 检查代理 / VPN\n"
                    "   3. 话题关键词无效 → 尝试换一个话题"
                )
                return []

            # 连续失败 → 止损
            if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                logger.warning(
                    "连续 %d 页请求失败，停止爬取。已获取 %d 条数据，将继续后续处理。",
                    MAX_CONSECUTIVE_FAILURES,
                    len(all_posts),
                )
                break

            page += 1
            random_delay()
            continue

        # ---- 成功获取数据 ----
        consecutive_failures = 0

        cards = get_cards_from_response(data)
        if not cards:
            logger.info("无更多数据（API 返回空卡片列表），爬取结束")
            break

        # 解析每条微博
        new_count = 0
        parse_errors = 0
        for card in cards:
            parsed = parse_weibo_card(card)
            if parsed and parsed["post_id"] not in seen_ids:
                seen_ids.add(parsed["post_id"])
                all_posts.append(parsed)
                new_count += 1
            elif parsed is None:
                parse_errors += 1

        msg = f"第 {page} 页: {len(cards)} 张卡片 → 新增 {new_count} 条"
        if parse_errors > 0:
            msg += f"（{parse_errors} 条解析失败）"
        msg += f"，累计 {len(all_posts)} 条"
        logger.info(msg)

        if new_count == 0 and page >= 3:
            logger.info("连续无新数据，爬取结束")
            break

        page += 1
        random_delay()

    # ---- 收尾 ----
    _print_crawl_summary(all_posts, page, keyword)

    # 补全截断的博文正文（可选，通过 extend API）
    if all_posts:
        print("\n📝 正在获取微博完整内容（去截断）...")
        enriched = enrich_posts_with_full_content(all_posts)
        if enriched > 0:
            print(f"   已补充 {enriched} 条完整内容")

    return all_posts


def enrich_posts_with_full_content(
    posts: list[dict],
    max_enrich: int = None,
) -> int:
    """
    为列表中的每条微博获取完整正文（通过 extend API），
    替换原 content 字段中截断的部分。

    优化：仅对以"...全文"结尾或内容明显偏短（<50 字）的帖子请求完整内容。

    Args:
        posts: 已解析的微博数据列表（原地修改）
        max_enrich: 最多补充多少条（None = 全部），避免请求过多

    Returns:
        int: 实际成功补充的条数
    """
    from crawler.parser import clean_html

    count = min(len(posts), max_enrich) if max_enrich else len(posts)
    enriched = 0
    logger.info("开始补充完整博文内容（共 %d 条）...", count)

    for i in range(count):
        post_id = posts[i].get("post_id", "")
        if not post_id:
            continue

        # 判断是否需要补充：原文以 "...全文" 结尾 或 内容偏短
        current_content = posts[i].get("content", "")
        needs_enrich = (
            "全文" in current_content or len(current_content) < 50
        )
        if not needs_enrich:
            continue

        full_text = get_post_full_content(post_id)
        if full_text:
            posts[i]["content"] = clean_html(full_text)
            enriched += 1

        if (i + 1) % 10 == 0:
            logger.info("  补充进度: %d/%d", i + 1, count)

        random_delay()

    logger.info("完整内容补充完成: %d/%d 条", enriched, count)
    return enriched


def _print_crawl_summary(posts: list, page: int, keyword: str):
    """
    打印爬取结果总结（根据数据量给出不同级别的提示）。

    Args:
        posts: 已爬取的微博数据列表
        page: 总共尝试的页数
        keyword: 话题关键词
    """
    count = len(posts)
    print(f"\n{'='*60}")
    if count == 0:
        print(f"❌ 爬取失败：未获取到「{keyword}」的任何微博数据")
        print(f"   建议：1) 刷新 Cookie   2) 更换话题关键词   3) 检查网络")
    elif count < 10:
        print(f"⚠️  爬取结果偏少：仅获取 {count} 条「{keyword}」相关微博")
        print(f"   建议：换一个更热门的话题关键词")
    elif count < 100:
        print(
            f"✅ 爬取完成：获取 {count} 条「{keyword}」相关微博"
            f"（共尝试 {page} 页）"
        )
        print("   数据量可进行基础统计分析")
    else:
        print(
            f"✅ 爬取完成：获取 {count} 条「{keyword}」相关微博"
            f"（共尝试 {page} 页）"
        )
    print(f"{'='*60}")
