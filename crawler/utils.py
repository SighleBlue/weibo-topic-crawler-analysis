"""
crawler.utils.py — 通用工具函数
=================================
提供 HTTP 请求所需的基础设施：

- 随机 User-Agent 选取（UA 池轮换）
- 带指数退避的请求重试机制
- 请求间隔延时控制（反反爬）
- 终端进度条输出
- 统一的日志配置
"""

import time
import random
import logging

from config import USER_AGENTS, MIN_DELAY, MAX_DELAY, MAX_RETRIES, RETRY_BASE_WAIT

# 统一日志格式：[时间] [级别] 消息
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def get_random_ua() -> str:
    """
    从 UA 池中随机选取一个 User-Agent 字符串。

    每次请求切换 UA，使爬虫流量看起来像来自不同设备/浏览器，
    降低被微博反爬系统识别的风险。

    Returns:
        str: 随机选取的 User-Agent 字符串
    """
    return random.choice(USER_AGENTS)


def random_delay():
    """
    随机延时等待。

    在 MIN_DELAY ~ MAX_DELAY 秒范围内随机 sleep，
    模拟人类浏览间隔，避免触发频率限制。
    """
    delay = random.uniform(MIN_DELAY, MAX_DELAY)
    time.sleep(delay)


def retry_request(request_func, *args, **kwargs):
    """
    带指数退避重试机制的 HTTP 请求包装器。

    重试策略（按 HTTP 状态码分层处理）：

    - 200: 成功，立即返回
    - 418: 反爬拦截 — 连续 2 次后放弃，提示更换 Cookie
    - 429: 频率限制 — 延长等待时间后重试
    - 其他错误: 指数退避重试，最多 MAX_RETRIES 次

    Args:
        request_func: 请求函数（callable），应返回 requests.Response
        *args: 传递给 request_func 的位置参数
        **kwargs: 传递给 request_func 的关键字参数

    Returns:
        requests.Response | None: 成功返回响应对象，失败返回 None
    """
    consecutive_418 = 0

    for attempt in range(MAX_RETRIES):
        try:
            response = request_func(*args, **kwargs)

            if response.status_code == 200:
                consecutive_418 = 0
                return response

            if response.status_code == 418:
                consecutive_418 += 1
                logger.warning(
                    "被反爬机制拦截 (418)，第 %d 次", consecutive_418
                )

                if consecutive_418 >= 2:
                    logger.error(
                        "❌ 连续触发 2 次 418 反爬拦截！\n"
                        "   可能原因：\n"
                        "   1. Cookie 已失效 → 请重新从浏览器获取 SUB Cookie\n"
                        "   2. IP 被暂时封禁 → 等待 30 分钟后再试\n"
                        "   3. 请求频率过高 → 增大 config.py 中的 MIN_DELAY / MAX_DELAY\n"
                        "   建议：更换 Cookie 后重试"
                    )
                    return None

                wait_time = RETRY_BASE_WAIT * (2 ** attempt) * 3
                logger.warning("等待 %.0f 秒后重试...", wait_time)
                time.sleep(wait_time)

            elif response.status_code == 429:
                consecutive_418 = 0
                logger.warning("请求过于频繁 (429)，延长等待...")
                time.sleep(RETRY_BASE_WAIT * (2 ** attempt) * 3)

            else:
                consecutive_418 = 0
                logger.warning(
                    "HTTP %d，尝试 %d/%d",
                    response.status_code,
                    attempt + 1,
                    MAX_RETRIES,
                )
                time.sleep(RETRY_BASE_WAIT * (2 ** attempt))

        except Exception as e:
            consecutive_418 = 0
            logger.error(
                "请求异常: %s，尝试 %d/%d",
                e,
                attempt + 1,
                MAX_RETRIES,
            )
            time.sleep(RETRY_BASE_WAIT * (2 ** attempt))

    logger.error("请求失败，已达最大重试次数（%d）", MAX_RETRIES)
    return None


def print_progress(current: int, total: int, label: str = "爬取进度"):
    """
    在终端打印进度条。

    格式示例：
        爬取进度: |████████░░░░░░| 150/300 (50.0%)

    Args:
        current: 当前已完成数量
        total: 目标总量
        label: 进度条前缀标签
    """
    pct = current / total * 100 if total > 0 else 0
    bar_len = 30
    filled = int(bar_len * current / total) if total > 0 else 0
    bar = "█" * filled + "░" * (bar_len - filled)
    print(
        f"\r{label}: |{bar}| {current}/{total} ({pct:.1f}%)",
        end="",
        flush=True,
    )
    if current >= total:
        print()  # 达到目标，换行
