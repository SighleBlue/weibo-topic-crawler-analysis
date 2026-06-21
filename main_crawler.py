"""
main_crawler.py — 微博爬虫入口
===============================
控制爬取 → 清洗 → 保存的完整流程。

运行方式：
    python main_crawler.py              # Selenium 浏览器模式（推荐）
    python main_crawler.py --headless   # Selenium 无头模式（后台运行）
    python main_crawler.py --api        # 纯 API 模式（可能被反爬）

数据流向：
    微博页面 / API → raw_weibo_data.csv → 清洗 → cleaned_weibo_data.csv

清洗步骤：
    1. 按 post_id 去重
    2. 清理 HTML 标签残留
    3. 统一时间格式（支持相对时间 → 绝对时间转换）
    4. 过滤异常值（负数互动数据等）
    5. 填充缺失值
"""

import re
import sys
import os

# 确保项目根目录在 import 路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

from config import (
    TOPIC_KEYWORD,
    TARGET_COUNT,
    RAW_DATA_FILE,
    CLEANED_DATA_FILE,
    COMPLIANCE_NOTICE,
    COOKIE,
)
from crawler.utils import logger
from crawler.parser import parse_created_at


# ================================================================
# 配置校验
# ================================================================

def check_config() -> bool:
    """
    检查 config.py 中的必要配置是否已填写。

    Returns:
        bool: 配置有效返回 True，否则返回 False
    """
    print(COMPLIANCE_NOTICE)
    print()

    if COOKIE == "YOUR_SUB_COOKIE_HERE":
        logger.error(
            "❌ 请先在 config.py 中设置你的微博 Cookie (SUB 字段)！"
        )
        logger.error(
            "   获取方式：登录 weibo.com → F12 → Application → Cookies → SUB"
        )
        return False

    if not TOPIC_KEYWORD or TOPIC_KEYWORD.strip() == "":
        logger.error(
            "❌ 请先在 config.py 中设置 TOPIC_KEYWORD（话题关键词）！"
        )
        return False

    logger.info("✅ 话题关键词: %s", TOPIC_KEYWORD)
    logger.info("✅ 目标数量: %d 条", TARGET_COUNT)
    logger.info("✅ Cookie 已设置")
    return True


# ================================================================
# 数据保存
# ================================================================

def save_raw_data(posts: list[dict]) -> pd.DataFrame:
    """
    将爬取的原始微博数据保存为 CSV。

    Args:
        posts: 爬虫返回的标准化 dict 列表

    Returns:
        pd.DataFrame: 保存后的 DataFrame（用于后续清洗）
    """
    if not posts:
        logger.error("无数据可保存！")
        return pd.DataFrame()

    df = pd.DataFrame(posts)
    df.to_csv(RAW_DATA_FILE, index=False, encoding="utf-8-sig")
    logger.info("✅ 原始数据已保存: %s (%d 条)", RAW_DATA_FILE, len(df))
    return df


def save_cleaned_data(df: pd.DataFrame):
    """
    将清洗后的数据保存为 CSV。

    Args:
        df: 清洗后的 DataFrame
    """
    if df.empty:
        logger.error("清洗后数据为空，无法保存")
        return

    df.to_csv(CLEANED_DATA_FILE, index=False, encoding="utf-8-sig")
    logger.info(
        "✅ 清洗数据已保存: %s (%d 条)", CLEANED_DATA_FILE, len(df)
    )


# ================================================================
# 数据清洗
# ================================================================

def _safe_clean_html(text) -> str:
    """
    单条文本的安全 HTML 清理（用于 DataFrame.apply）。

    Args:
        text: 可能包含 HTML 标签的文本

    Returns:
        str: 清理后的纯文本
    """
    if pd.isna(text) or not isinstance(text, str):
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _parse_datetime_val(val):
    """
    单条时间值的解析（用于 DataFrame.apply）。

    优先使用微博解析器处理相对时间，
    然后尝试 pandas 自动推断标准格式。

    Args:
        val: 原始时间值

    Returns:
        pd.Timestamp | pd.NaT: 解析后的时间戳
    """
    if pd.isna(val) or not val:
        return pd.NaT
    # 第一步：用微博解析器（支持 "X分钟前" 等相对时间）
    parsed = parse_created_at(str(val))
    if parsed:
        try:
            return pd.to_datetime(parsed)
        except Exception:
            pass
    # 第二步：pandas 自动推断
    try:
        return pd.to_datetime(val, errors="coerce")
    except Exception:
        return pd.NaT


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    对爬取的原始数据执行完整的标准化清洗。

    处理步骤：
    1. 按 post_id 去重
    2. 二次清理 HTML 标签残留
    3. 统一时间格式（相对时间 → 绝对时间）
    4. 过滤异常值（负数的互动数据、异常粉丝数）
    5. 填充缺失值

    Args:
        df: 原始数据 DataFrame

    Returns:
        pd.DataFrame: 清洗后的数据
    """
    logger.info("开始数据清洗...")

    if df.empty:
        logger.error("数据为空，无法清洗")
        return df

    # ---- 1. 去重 ----
    before = len(df)
    df = df.drop_duplicates(subset=["post_id"], keep="first")
    logger.info(
        "  去重: %d → %d (移除 %d 条重复)",
        before, len(df), before - len(df),
    )

    # ---- 2. 清理 HTML 残留 ----
    df["content"] = df["content"].apply(_safe_clean_html)

    # ---- 3. 时间解析 ----
    df["publish_time"] = df["publish_time"].apply(_parse_datetime_val)
    before_t = len(df)
    df = df.dropna(subset=["publish_time"])
    logger.info(
        "  时间解析: %d → %d (移除 %d 条无效时间)",
        before_t, len(df), before_t - len(df),
    )

    # ---- 4. 过滤异常值 ----
    for col in ["likes", "comments_count", "reposts"]:
        before_v = len(df)
        df = df[df[col] >= 0]
        if len(df) < before_v:
            logger.info(
                "  过滤 %s 异常值: %d → %d", col, before_v, len(df)
            )
    df = df[df["followers"] >= 0]

    # ---- 5. 填充缺失值 ----
    # 文本列
    df["content"] = df["content"].fillna("")
    df.loc[
        df["content"].str.strip() == "", "content"
    ] = "（无内容）"
    df["location"] = df["location"].fillna("未知")
    df["gender"] = df["gender"].fillna("未知")
    df["username"] = df["username"].fillna("未知用户")
    # 数值列
    for col in [
        "likes", "comments_count", "reposts",
        "followers", "following",
    ]:
        df[col] = df[col].fillna(0).astype(int)

    logger.info("✅ 数据清洗完成，最终 %d 条有效数据", len(df))
    return df


# ================================================================
# 终端输出
# ================================================================

def print_summary(df: pd.DataFrame):
    """
    在终端打印数据的简要概览。

    Args:
        df: 数据 DataFrame
    """
    if df.empty:
        return

    print(f"\n{'='*60}")
    print("📊 数据概览")
    print(f"{'='*60}")
    print(f"  总记录数: {len(df)}")
    print(f"  列数: {len(df.columns)}")
    print(f"  列名: {', '.join(df.columns)}")

    if "publish_time" in df.columns:
        valid_times = df["publish_time"].dropna()
        if len(valid_times) > 0:
            print(
                "  时间跨度: %s ~ %s",
                valid_times.min(),
                valid_times.max(),
            )

    print("  缺失值统计:")
    for col in df.columns:
        n_missing = df[col].isna().sum()
        if n_missing > 0:
            print(f"    {col}: {n_missing} 缺失")
    print()


# ================================================================
# 主入口
# ================================================================

def main():
    """
    爬虫主流程：校验配置 → 爬取 → 保存原始 → 清洗 → 保存清洗。

    支持命令行参数：
    --api       使用纯 API 模式（不推荐）
    --headless  无头模式（不显示浏览器窗口）
    """
    print(f"\n{'='*60}")
    print("🐦 微博话题爬虫 — Python 期末项目")
    print(f"{'='*60}\n")

    # 1. 校验配置
    if not check_config():
        sys.exit(1)

    # 2. 选择爬虫模式并执行爬取
    args = sys.argv[1:]
    use_api = "--api" in args
    headless = "--headless" in args

    if use_api:
        print("📡 使用 API 模式...")
        from crawler.weibo_api import crawl_topic_posts
        posts = crawl_topic_posts(TOPIC_KEYWORD, TARGET_COUNT)
    else:
        print("🌐 使用 Selenium 浏览器模式...")
        from crawler.selenium_crawler import crawl_topic_with_selenium
        posts = crawl_topic_with_selenium(
            keyword=TOPIC_KEYWORD,
            target_count=TARGET_COUNT,
            headless=headless,
        )

    if not posts:
        # 爬虫模块内部已打印详细诊断信息
        sys.exit(1)

    # 3. 保存原始数据
    df = save_raw_data(posts)
    print_summary(df)

    # 4. 清洗
    df_clean = clean_data(df)

    # 5. 保存清洗数据
    save_cleaned_data(df_clean)
    print_summary(df_clean)

    print(f"{'='*60}")
    print("✅ 爬取阶段完成！接下来运行 main_analysis.py 进行数据分析")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
