"""
crawler.selenium_crawler.py — Selenium 浏览器爬虫
===================================================
使用真实 Chrome 浏览器加载微博移动端页面，
绕过 API 反爬机制直接解析渲染后的 DOM，获取真实帖子数据。

工作流程：
  1. 启动 Chrome → 注入登录 Cookie → 导航到话题搜索页
  2. 等待 JavaScript 渲染微博卡片
  3. 提取帖子正文、用户名、时间、互动数据
  4. 滚动页面触发懒加载 → 重复提取
  5. 去重 → 垃圾过滤 → 返回标准化数据

与 weibo_api.py 的关系：
  - 输出格式完全一致（相同的 12 字段 dict）
  - 数据质量远高于 API 模式（真实浏览器绕过反爬）
  - 速度较慢（~15 分钟爬 300 条），但可靠

依赖：
  - selenium, webdriver-manager（首次运行会自动下载 ChromeDriver）
  - Chrome 浏览器
"""

import time
import re
import sys
import os
import hashlib
from datetime import datetime
from urllib.parse import quote

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

# 确保项目根目录在 import 路径中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import COOKIE, TOPIC_KEYWORD, TARGET_COUNT
from crawler.utils import logger, print_progress


# ================================================================
# Chrome 配置
# ================================================================

def _build_chrome_options(headless: bool = False) -> Options:
    """
    构建 Chrome 启动选项。

    伪装成 iPhone 移动浏览器以匹配 m.weibo.cn 的移动端页面，
    同时禁用自动化检测标志避免被识别为爬虫。

    Args:
        headless: True=无窗口后台运行，False=可见窗口（调试用）

    Returns:
        Options: Chrome 启动配置对象
    """
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--disable-gpu")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    # 伪装成 iPhone Safari
    opts.add_argument(
        "user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 "
        "Safari/604.1"
    )
    return opts


# ================================================================
# Cookie 注入
# ================================================================

def _inject_cookie(driver: webdriver.Chrome):
    """
    将 config.py 中的微博 SUB Cookie 注入浏览器会话。

    必须先访问 m.weibo.cn 建立域，再注入 Cookie，
    然后重新导航才能使 Cookie 生效。

    Args:
        driver: Chrome WebDriver 实例
    """
    cookie_str = COOKIE if "=" in COOKIE else f"SUB={COOKIE}"

    # 先访问目标域以建立 Cookie 域上下文
    driver.get("https://m.weibo.cn")
    time.sleep(2)

    for item in cookie_str.split(";"):
        item = item.strip()
        if "=" in item:
            name, value = item.split("=", 1)
            driver.add_cookie({
                "name": name.strip(),
                "value": value.strip(),
                "domain": ".weibo.cn",
                "path": "/",
            })

    logger.info("Cookie 已注入")


# ================================================================
# DOM 解析
# ================================================================

def _extract_posts_from_page(driver: webdriver.Chrome) -> list[dict]:
    """
    从当前渲染完成的页面中提取所有微博帖子数据。

    解析 m.weibo.cn 搜索页面的 DOM 结构：

      div.card.m-panel          ← 微博卡片容器
      ├── header.weibo-top
      │   ├── h3.m-text-cut     ← 用户名
      │   ├── span.time         ← 发布时间（相对格式）
      │   └── span.from         ← 用户简介 / 发布位置
      ├── article.weibo-main    ← 微博正文
      └── footer                ← 互动统计（赞/评论/转发）

    Args:
        driver: 已导航到目标页面的 Chrome WebDriver

    Returns:
        list[dict]: 标准化微博数据列表
    """
    posts = []

    try:
        cards = driver.find_elements(By.CSS_SELECTOR, ".card.m-panel")

        for card in cards:
            try:
                # -- 正文 --
                content = ""
                try:
                    article = card.find_element(
                        By.CSS_SELECTOR, "article.weibo-main"
                    )
                    content = article.text.strip()
                except NoSuchElementException:
                    # 备选：不带标签限定的 weibo-main
                    try:
                        article = card.find_element(
                            By.CSS_SELECTOR, ".weibo-main"
                        )
                        content = article.text.strip()
                    except NoSuchElementException:
                        pass

                if not content or len(content) < 10:
                    continue

                # 过滤已知的垃圾推广帖
                if _is_garbage(content):
                    continue

                # -- 微博 ID（从链接中提取） --
                post_id = ""
                try:
                    links = card.find_elements(
                        By.CSS_SELECTOR, "a[href*='/detail/']"
                    )
                    if links:
                        href = links[0].get_attribute("href")
                        match = re.search(r"/detail/(\d+)", href)
                        if match:
                            post_id = match.group(1)
                except Exception:
                    pass

                # 无 ID 时用内容 MD5 生成确定性 ID（比 hash() 稳定）
                if not post_id:
                    post_id = hashlib.md5(
                        content.encode("utf-8")
                    ).hexdigest()[:16]

                # -- 用户名 --
                username = "未知用户"
                try:
                    h3 = card.find_element(By.CSS_SELECTOR, "h3.m-text-cut")
                    username = h3.text.strip()
                except NoSuchElementException:
                    try:
                        header = card.find_element(
                            By.CSS_SELECTOR, "header .m-text-box"
                        )
                        text = header.text.strip()
                        username = text.split("\n")[0] if text else "未知用户"
                    except NoSuchElementException:
                        pass

                # -- 发布时间 --
                publish_time = ""
                try:
                    time_el = card.find_element(
                        By.CSS_SELECTOR, "span.time"
                    )
                    publish_time = time_el.text.strip()
                except NoSuchElementException:
                    pass

                if not publish_time:
                    publish_time = datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )

                # -- 互动数据（从卡片全文正则提取） --
                likes, comments, reposts = 0, 0, 0
                try:
                    stats_text = card.text
                    # 赞数格式：数字 + 赞（可能含"万"）
                    m = re.search(r"([\d.]+)\s*赞", stats_text)
                    if m:
                        likes = _parse_count(m.group(1))
                    # 评论数
                    m = re.search(r"([\d.]+)\s*评论", stats_text)
                    if m:
                        comments = _parse_count(m.group(1))
                    # 转发数
                    m = re.search(r"([\d.]+)\s*转发", stats_text)
                    if m:
                        reposts = _parse_count(m.group(1))
                except Exception:
                    pass

                # -- 地域（从 span.from 中提取） --
                location = "未知"
                try:
                    from_el = card.find_element(
                        By.CSS_SELECTOR, "span.from"
                    )
                    from_text = from_el.text.strip()
                    loc_match = re.search(r"发布于\s*(\S+)", from_text)
                    if loc_match:
                        location = loc_match.group(1)
                except NoSuchElementException:
                    pass

                posts.append({
                    "post_id": str(post_id),
                    "publish_time": publish_time,
                    "content": content,
                    "likes": likes,
                    "comments_count": comments,
                    "reposts": reposts,
                    "is_original": "是",
                    "username": username,
                    "gender": "未知",
                    "location": location,
                    "followers": 0,
                    "following": 0,
                })

            except Exception:
                # 单条卡片解析失败 → 跳过，解析下一条
                continue

    except Exception as e:
        logger.error("页面解析异常: %s", e)

    return posts


def _parse_count(text: str) -> int:
    """
    解析微博计数文本，支持中文单位。

    Args:
        text: 数字字符串，如 "123"、"1.2万"、"3.5亿"

    Returns:
        int: 整数化后的数值，解析失败返回 0

    Examples:
        >>> _parse_count("123")
        123
        >>> _parse_count("1.2万")
        12000
    """
    text = text.strip().replace(",", "")
    try:
        if "万" in text:
            return int(float(text.replace("万", "")) * 10_000)
        if "亿" in text:
            return int(float(text.replace("亿", "")) * 100_000_000)
        return int(float(text))
    except ValueError:
        return 0


def _is_garbage(content: str) -> bool:
    """
    判断微博内容是否为垃圾/推广帖。

    特征：内容极短（<20 字）且匹配已知的垃圾模板短语。

    Args:
        content: 微博正文

    Returns:
        bool: True=垃圾帖，应丢弃
    """
    garbage_phrases = [
        "快来搜索看看",
        "分享到微博",
        "随时随地分享身边的新鲜事儿",
    ]
    if len(content) < 20:
        return any(p in content for p in garbage_phrases)
    return False


# ================================================================
# 页面滚动
# ================================================================

def _scroll_to_load_more(driver: webdriver.Chrome, times: int = 3):
    """
    滚动页面到底部以触发微博的无限加载（懒加载）机制。

    Args:
        driver: Chrome WebDriver
        times: 滚动次数
    """
    for _ in range(times):
        driver.execute_script(
            "window.scrollTo(0, document.body.scrollHeight);"
        )
        time.sleep(2)


# ================================================================
# 主爬取函数
# ================================================================

def crawl_topic_with_selenium(
    keyword: str = None,
    target_count: int = None,
    headless: bool = False,
) -> list[dict]:
    """
    使用 Selenium + Chrome 爬取微博话题数据。

    对比 API 模式（weibo_api.py）的优势：
    - 绕过 m.weibo.cn 的反爬 / Visitor System
    - 获取真实用户帖子（非垃圾推广）
    - 自动处理 JavaScript 渲染和 Cookie

    缺点：速度较慢，需要 Chrome 浏览器。

    Args:
        keyword: 话题关键词（None=使用 config.py 中的 TOPIC_KEYWORD）
        target_count: 目标爬取数量（None=使用 config.py 中的 TARGET_COUNT）
        headless: True=无头模式（不显示窗口）

    Returns:
        list[dict]: 标准化微博数据列表，格式与 weibo_api.crawl_topic_posts 一致
    """
    if keyword is None:
        keyword = TOPIC_KEYWORD
    if target_count is None:
        target_count = TARGET_COUNT

    logger.info(
        "启动 Selenium 浏览器爬虫: 话题「%s」, 目标 %d 条",
        keyword, target_count,
    )

    print(f"\n{'='*60}")
    print("🌐 Selenium 浏览器爬虫")
    print(f"🔍 话题: {keyword}")
    print(f"📊 目标: {target_count} 条")
    print("⚠️  浏览器窗口将自动打开，请勿手动操作")
    print(f"{'='*60}\n")

    driver = None
    all_posts = []
    seen_ids = set()

    try:
        # ---- 1. 启动浏览器 ----
        opts = _build_chrome_options(headless=headless)
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)
        driver.set_page_load_timeout(30)
        logger.info("Chrome 浏览器已启动")

        # ---- 2. 登录 ----
        _inject_cookie(driver)

        # ---- 3. 导航到话题搜索页 ----
        containerid = f"100103type=1&t=10&q={quote(keyword)}"
        encoded = quote(containerid, safe="")
        search_url = (
            f"https://m.weibo.cn/search?containerid={encoded}"
        )

        logger.info("导航到搜索页: %s...", search_url[:80])
        driver.get(search_url)
        time.sleep(3)

        # ---- 4. 循环滚动 + 提取 ----
        page = 1
        no_new_data_count = 0
        MAX_CONSECUTIVE_EMPTY = 3   # 连续空轮数阈值
        MAX_PAGES = 50              # 翻页硬上限

        while len(all_posts) < target_count and page <= MAX_PAGES:
            logger.info("第 %d 轮提取...", page)

            # 等待微博卡片渲染
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, ".card.m-panel")
                    )
                )
            except TimeoutException:
                logger.warning("等待帖子超时，尝试滚动...")

            time.sleep(1)

            # 提取
            new_posts = _extract_posts_from_page(driver)
            new_count = 0
            for post in new_posts:
                pid = post["post_id"]
                if pid not in seen_ids:
                    seen_ids.add(pid)
                    all_posts.append(post)
                    new_count += 1

            logger.info(
                "  第 %d 轮: 新增 %d 条，累计 %d 条",
                page, new_count, len(all_posts),
            )

            if new_count == 0:
                no_new_data_count += 1
                if no_new_data_count >= MAX_CONSECUTIVE_EMPTY:
                    logger.info("连续 %d 轮无新数据，停止", MAX_CONSECUTIVE_EMPTY)
                    break
            else:
                no_new_data_count = 0

            print_progress(len(all_posts), target_count, "爬取进度")

            # 滚动加载更多
            _scroll_to_load_more(driver, times=2)
            page += 1
            time.sleep(2)

    except Exception as e:
        logger.error("Selenium 爬虫异常: %s", e)
    finally:
        if driver:
            driver.quit()
            logger.info("浏览器已关闭")

    # ---- 结果总结 ----
    count = len(all_posts)
    print()
    if count == 0:
        print("❌ 未爬取到数据。请检查 Cookie 是否有效。")
    elif count < 30:
        print(f"⚠️  仅获取 {count} 条数据（偏少）")
    else:
        print(f"✅ 成功获取 {count} 条微博数据")
    print()

    return all_posts
